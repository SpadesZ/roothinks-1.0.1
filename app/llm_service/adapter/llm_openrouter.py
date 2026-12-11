# 檔案路徑: app/llm_service/adapter/llm_openrouter.py
# 版本: v0.6；更新時間: 2026-12-11 +08:00
# 模組定位: OpenRouter provider adapter，供 LlmBus 統一呼叫文字／多模態模型。
# 主要責任: 建立模型 payload、編碼本地圖片、解析 usage，並支援模型清單／計價資料。
# 上下游: LlmBus 傳入 prompt/filepaths/cancel_event；回傳 (ok, result, error)。
# 安全邊界: API key 只放 Authorization header，不得出現在 log、錯誤截斷或快取。
# 取消契約: 有 cancel_event 時走 httpx async request，取消會關閉 coroutine；沒有時保留
#   既有 requests 同步路徑，避免改變其他 task 的 transport 行為。
# 重試／記帳契約（v0.5）: dispatcher 不再做 provider-level 重試，所以本 adapter 自己對
#   暫時性錯誤（逾時、連線、429、5xx）重試 OPENROUTER_MAX_RETRIES 次（預設 2，與
#   Google/OpenAI 相同）；4xx 與回應格式錯誤不重試。每次實際送出的 request 都回報 attempt。
#   (v0.6) generate_content() 不經 dispatcher，改用 llm_usage.ledger_direct_call 自行落帳。
# 驗證: python -m pytest test/unit/test_llm_cancellation.py test/unit/test_llm_attempt_ledger.py -q
import base64
import mimetypes
import os
import time
import requests
import httpx
from typing import Dict, List, Tuple

from app.llm_service.llm_cancellation import (
    LLMRequestCancelled,
    run_cancellable_async,
)
from app.llm_service.llm_usage import (
    ledger_direct_call,
    report_attempt_failure,
    report_attempt_result,
)

# 值得重試的 HTTP 狀態：節流與伺服器端暫時性錯誤。其餘 4xx（含 402 credits）重試也沒用。
_TRANSIENT_STATUS = frozenset({408, 409, 425, 429, 500, 502, 503, 504})


class OpenRouterClient:
    # 逐次回報 provider attempt（見檔頭重試／記帳契約）。
    REPORTS_ATTEMPTS = True

    def __init__(self, api_key: str, model: str = None):
        if not api_key:
            raise ValueError("OpenRouter API Key is required.")

        self.api_key = api_key
        self.model = model or "openrouter/auto"
        self.base_url = (os.environ.get("OPENROUTER_BASE_URL") or "https://openrouter.ai/api/v1").rstrip("/")
        self.chat_endpoint = f"{self.base_url}/chat/completions"
        self.timeout_sec = self._read_int_env("OPENROUTER_TIMEOUT_SEC", 60)
        # 若不限制 max_tokens，部分帳戶會因預設上限過高直接觸發 402 credits error。
        self.max_tokens = self._read_int_env("OPENROUTER_MAX_TOKENS", 4096)
        self.headers = self._build_headers(self.api_key)
        self.max_retries = self._read_int_env("OPENROUTER_MAX_RETRIES", 2)
        self.retry_backoff_sec = 1.5

    @staticmethod
    def _read_int_env(key: str, default_val: int) -> int:
        try:
            value = int((os.environ.get(key) or str(default_val)).strip())
            return value if value > 0 else default_val
        except Exception:
            return default_val

    @classmethod
    def _build_headers(cls, api_key: str) -> Dict[str, str]:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        # 依 OpenRouter 規範建議提供 Referer 與 Title
        http_referer = (os.environ.get("OPENROUTER_HTTP_REFERER") or "https://humatrix.ai").strip()
        x_title = (os.environ.get("OPENROUTER_X_TITLE") or "HUMATRIX Agentic OS").strip()
        if http_referer:
            headers["HTTP-Referer"] = http_referer
        if x_title:
            headers["X-Title"] = x_title
        return headers

    @staticmethod
    def _encode_image_as_data_url(path: str) -> str:
        with open(path, "rb") as f:
            raw = f.read()
        b64 = base64.b64encode(raw).decode("utf-8")
        mime = mimetypes.guess_type(path)[0] or "image/jpeg"
        return f"data:{mime};base64,{b64}"

    @staticmethod
    def _extract_text(message_content) -> str:
        if isinstance(message_content, str):
            return message_content
        if isinstance(message_content, list):
            parts = []
            for item in message_content:
                if isinstance(item, dict):
                    text_value = item.get("text")
                    if text_value:
                        parts.append(str(text_value))
            return "\n".join(parts).strip()
        return str(message_content or "").strip()

    @classmethod
    def get_available_models_detail(cls, api_key: str) -> List[Dict]:
        """全量獲取 OpenRouter 上可用的模型清單及計費資訊"""
        if not api_key:
            return []
        base_url = (os.environ.get("OPENROUTER_BASE_URL") or "https://openrouter.ai/api/v1").rstrip("/")
        timeout_sec = cls._read_int_env("OPENROUTER_TIMEOUT_SEC", 60)
        try:
            resp = requests.get(
                f"{base_url}/models",
                headers=cls._build_headers(api_key),
                timeout=timeout_sec,
            )
            if resp.status_code != 200:
                return []

            data = resp.json()
            models = []
            for item in data.get("data", []):
                model_id = (item or {}).get("id")
                if model_id:
                    models.append(
                        {
                            "id": str(model_id),
                            "pricing": (item or {}).get("pricing") or {},
                            "name": (item or {}).get("name") or "",
                        }
                    )
            return models
        except Exception as e:
            print(f"[OpenRouter] 獲取模型清單失敗: {e}")
            return []

    @classmethod
    def get_available_models(cls, api_key: str) -> List[str]:
        details = cls.get_available_models_detail(api_key)
        model_ids = [str((item or {}).get("id") or "").strip() for item in details]
        if not model_ids:
            # 相容斷線時的預設 fallback
            return ["anthropic/claude-3-opus", "meta-llama/llama-3-70b-instruct", "google/gemini-1.5-pro"]
        return sorted({m for m in model_ids if m})

    def generate_content(self, system_prompt: str, prompt: str, history=None) -> Dict:
        """供 Semantic Router 與 Supervisor 使用的高速/系統指令專用介面"""
        messages = [{"role": "system", "content": system_prompt}]
        
        if history:
            for msg in history:
                role = "assistant" if msg.get("type") == "bot" else "user"
                messages.append({"role": role, "content": msg.get("text", "")})
                
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.1,  # 路由與裁判需要高確定性
            "max_tokens": self.max_tokens,
        }

        # R2-2：這條路徑不經 dispatcher，自己用 ledger_direct_call 落帳（單次送出、不重試）。
        with ledger_direct_call("openrouter_generate_content", "openrouter", self.model):
            started = time.monotonic()
            try:
                res = requests.post(self.chat_endpoint, headers=self.headers, json=payload, timeout=30)
            except Exception as e:
                report_attempt_failure(e, started)
                raise RuntimeError(f"OpenRouter API 執行失敗: {str(e)}")
            try:
                res.raise_for_status()
                data = res.json()
                u = data.get("usage", {}) or {}
                usage = {
                    "input_tokens": u.get("prompt_tokens", 0) or 0,
                    "output_tokens": u.get("completion_tokens", 0) or 0,
                    "total_tokens": u.get("total_tokens", 0) or 0,
                }
                text = data["choices"][0]["message"]["content"]
                tokens = usage["total_tokens"]
            except Exception as e:
                report_attempt_result(False, started)
                raise RuntimeError(f"OpenRouter API 執行失敗: {str(e)}")
            report_attempt_result(True, started, usage=usage)
            return {"text": text, "token_usage": tokens}

    def send_text_and_optional_images(
        self, text: str, filepaths: List[str] = None, history=None, cancel_event=None
    ) -> Tuple[bool, Dict, str]:
        """供常規 Chatbot 節點使用的對話介面 (支援多模態)"""
        messages = []
        if history:
            for msg in history:
                role = "assistant" if msg.get("type") == "bot" else "user"
                messages.append({"role": role, "content": msg.get("text", "")})

        content = []
        if text:
            content.append({"type": "text", "text": text})
            
        for path in filepaths or []:
            if not path or not os.path.exists(path):
                continue
            try:
                data_url = self._encode_image_as_data_url(path)
                content.append(
                    {
                        "type": "image_url",
                        "image_url": {"url": data_url},
                    }
                )
            except Exception:
                continue

        # 若只有純文字，降級為 string 格式以相容更多純文字模型
        if len(content) == 1 and content[0].get("type") == "text":
            final_content = content[0]["text"]
        elif not content:
            final_content = ""
        else:
            final_content = content
            
        messages.append({"role": "user", "content": final_content})

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.3,
            "max_tokens": self.max_tokens,
        }

        # 測試會用 __new__ 建 client 而不跑 __init__，所以這兩個屬性用 getattr 取預設。
        attempts = max(1, int(getattr(self, "max_retries", 0) or 0) + 1)
        backoff = float(getattr(self, "retry_backoff_sec", 1.5) or 0.0)
        last_err = ""
        for attempt in range(1, attempts + 1):
            transient = False
            started = time.monotonic()
            try:
                if cancel_event is None:
                    resp = requests.post(
                        self.chat_endpoint,
                        headers=self.headers,
                        json=payload,
                        timeout=self.timeout_sec,
                    )
                else:
                    # NOTE(NOTE-002): async transport 讓取消能關閉 socket，而非等回應後丟棄。
                    async def _post():
                        async with httpx.AsyncClient(timeout=self.timeout_sec) as client:
                            return await client.post(
                                self.chat_endpoint,
                                headers=self.headers,
                                json=payload,
                            )

                    resp = run_cancellable_async(
                        _post, cancel_event, timeout_sec=self.timeout_sec
                    )
            except LLMRequestCancelled as exc:
                report_attempt_failure(exc, started)
                raise
            except (requests.Timeout, requests.ConnectionError, httpx.TimeoutException,
                    httpx.TransportError, TimeoutError) as exc:
                report_attempt_failure(exc, started)
                last_err = str(exc)
                transient = True
            except Exception as exc:
                report_attempt_failure(exc, started)
                return False, {}, str(exc)
            else:
                try:
                    if resp.status_code != 200:
                        report_attempt_result(False, started)
                        last_err = f"OpenRouter Error {resp.status_code}: {resp.text[:400]}"
                        if resp.status_code not in _TRANSIENT_STATUS:
                            return False, {}, last_err
                        transient = True
                    else:
                        return self._parse_success(resp, started)
                except LLMRequestCancelled:
                    raise
                except Exception as exc:
                    return False, {}, str(exc)

            if transient and attempt < attempts:
                sleep_sec = backoff * attempt
                if cancel_event is not None:
                    if cancel_event.wait(sleep_sec):
                        raise LLMRequestCancelled("LLM request cancelled")
                elif sleep_sec > 0:
                    time.sleep(sleep_sec)

        return False, {}, last_err

    def _parse_success(self, resp, started) -> Tuple[bool, Dict, str]:
        """解析 200 回應並回報該次 attempt（provider 有回應，usage 照實帶上）。"""
        try:
            data = resp.json()
        except Exception as exc:
            report_attempt_result(False, started)
            return False, {}, str(exc)
        u = data.get("usage", {}) or {}
        tokens = u.get("total_tokens", 0)
        usage = {
            "input_tokens": u.get("prompt_tokens", 0) or 0,
            "output_tokens": u.get("completion_tokens", 0) or 0,
            "total_tokens": tokens or 0,
        }
        choices = data.get("choices") or []
        if not choices:
            report_attempt_result(False, started, usage=usage)
            return False, {}, "OpenRouter response missing choices"

        message = (choices[0] or {}).get("message") or {}
        answer = self._extract_text(message.get("content"))
        if not answer:
            report_attempt_result(False, started, usage=usage)
            return False, {}, "OpenRouter response content is empty"

        report_attempt_result(True, started, usage=usage)
        # token_usage 保留給既有呼叫端；usage 是統一格式（含輸入/輸出拆分，
        # OpenRouter 有給就帶上，沒給則由 normalize_usage 用總數處理）。
        return True, {
            "text": answer,
            "token_usage": tokens,
            "usage": usage,
        }, ""
