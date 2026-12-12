# 檔案路徑: app/llm_service/llm_dispatcher.py
# 產生時間: 2026-07-04 19:10 +08:00
# 版本: v0.11（Fix 7 r3d M2：沒綁模型時回 LLM_NOT_CONFIGURED_MESSAGE，代碼只進 log 與 error_code；v0.10 use_cache=False 讓實驗量測不被回應快取吃掉；v0.9 逐次 attempt 記帳、單層重試）
# 更新時間: 2026-12-11 +08:00
# 模組定位:
#   LLM task dispatcher：Task ID -> binding -> bus -> provider。
# 主要責任:
#   1. 保留既有 tuple/dict 回傳格式。
#   2. 新增結構化 error_code，避免只靠中文訊息判斷 fatal。
#   3. 以 opt-in file cache 保守快取成功 response。
#   4. 將 Manuscript cancel_event 傳到 bus，取消時禁止 cache 與 retry；若 provider
#      已回傳，usage 仍照實記錄已消耗的 token（outcome=cancelled）。
#   5. (v0.8) 每一次 provider attempt 都落帳（success/provider_error/timeout/cancelled），
#      不只成功那次；attempt 由 adapter 回報、bus 補位、本層統一寫入。
#   6. (v0.8) 只有一層重試：暫時性 provider 錯誤只在 adapter 內重試
#      （GOOGLE/OPENAI/OPENROUTER_*_MAX_RETRIES）。dispatch_task 的 max_retries 只
#      重試「還沒碰到 provider」的失敗（bus 載入、系統錯誤），所以同一個請求實際打到
#      provider 的次數 ≤ adapter max_retries+1，與呼叫端傳多少 max_retries 無關。
# 上下游:
#   matching task -> dispatch_task -> LlmDispatcher -> LlmBus -> provider adapter。
# 維護提醒:
#   - cache 預設關閉；不可保存 API key 或 connection raw row。
#   - cancellation 是終止狀態，不得包成一般 provider error 後重試。
#   - grounding=True 一律略過 cache，且 provider 不支援時是 fatal（不重試、不降級）。
#   - (v0.10) use_cache=False：呼叫端要求不讀也不寫回應快取（PTSC 實驗：快取命中不會送出、
#     不會落帳，會讓反事實分支的成本變 0、輸出被強制相同；第二輪審查 L2）。
#   - 不要在 dispatch_task 重新加 provider-level 重試：adapter 已經重試過，兩層相乘
#     會讓 2×3=6 次以上的實際呼叫（與計費）藏在一次「失敗」後面。
# 驗證方式:
#   python -m pytest test/unit/test_llm_cancellation.py test/unit/test_llm_usage_and_pricing.py \
#     test/unit/test_llm_attempt_ledger.py -q
# -----------------------------------------------------------------------------
from app.llm_service.llm_model import LLMModel
from app.llm_service.llm_bus import LlmBus
from app.errors import AppError, ErrorCode, ErrorSeverity, LLM_NOT_CONFIGURED_MESSAGE
from app.services.llm_response_cache import (
    build_llm_cache_key,
    is_llm_cache_enabled,
    load_cached_response,
    save_cached_response,
)
import time
import logging
from app.llm_service.llm_cancellation import LLMRequestCancelled, is_cancelled
from app.llm_service import llm_usage

_LOGGER = logging.getLogger("LLMDispatcher")

class LlmDispatcher:
    """
    任務分派器 (Dispatcher)
    職責：解耦「業務邏輯(Task)」與「執行單元(Bus)」。
    流程：Task ID -> 查表(Bindings) -> 取得 Connection ID -> 初始化 Bus -> 執行
    """
    
    def execute(
        self, task_id: str, text: str, images: list = None, max_retries: int = 1,
        cancel_event=None, grounding: bool = False, use_cache: bool = True,
    ):
        """
        執行指定的 AI 任務
        :param task_id: 例如 'task_1paqswot'
        :param text: Prompt 文本
        :param images: 圖片路徑列表 (可選)
        :param max_retries: 重試次數
        :param grounding: 要求 provider 開 Google Search grounding（只有 Google adapter 支援）
        :return: (Success: bool, Result: dict, Message: str)
        """
        sent_to_bus = False
        try:
            if is_cancelled(cancel_event):
                return False, {"cancelled": True}, "LLM request cancelled"
            # 1. 查詢綁定表 (Task Bindings)
            # 從資料庫獲取該任務 ID 綁定的 Connection ID
            binding = LLMModel.execute_query(
                "SELECT connection_id FROM task_bindings WHERE task_id = ?", 
                (task_id,), 
                fetch_one=True
            )
            
            # 防呆：檢查是否已綁定
            if not binding or not binding.get('connection_id'):
                err = AppError(
                    ErrorCode.LLM_NOT_BOUND,
                    f"Task '{task_id}' has no LLM binding.",
                    ErrorSeverity.USER_ACTION_REQUIRED,
                )
                # Fix 7（r3d M2）：內部代碼與任務 id 只進 log；回傳給畫面的是看得懂、不叫人重試的說明。
                _LOGGER.warning("[LlmDispatcher] %s", err)
                return False, {"error_code": err.code.value, "task_id": task_id}, LLM_NOT_CONFIGURED_MESSAGE
            
            conn_id = binding['connection_id']

            # 2. 初始化 Service Bus
            # 根據 Connection ID 載入對應的 Adapter (如 GoogleClient)
            bus = LlmBus()
            success, msg = bus.load_from_db(conn_id)
            
            if not success:
                err = AppError(ErrorCode.LLM_PROVIDER_ERROR, f"Bus Load Error: {msg}")
                return False, {"error_code": err.code.value}, str(err)

            cache_key = ""
            # NOTE(NOTE-039): grounded 請求刻意不進 cache——它的價值就是「現在上網查到的」，
            # 命中舊 cache 等於拿一份沒搜尋過的舊答案冒充搜尋結果，而且從回應看不出來。
            if use_cache and is_llm_cache_enabled() and not images and not grounding:
                cache_key = build_llm_cache_key(
                    task_type=task_id,
                    prompt=text,
                    provider=getattr(bus, "_provider_name", "") or "",
                    model=getattr(bus, "_model_name", "") or "",
                    params={"max_retries": max_retries},
                )
                cached = load_cached_response(cache_key)
                if cached:
                    if is_cancelled(cancel_event):
                        return False, {"cancelled": True}, "LLM request cancelled"
                    response = dict(cached.get("response") or {})
                    response["cache_hit"] = True
                    response["cache_key"] = cache_key
                    return True, response, "Success"
            
            # 3. 執行生成
            # 調用 Bus 的統一介面發送請求。adapter（或 bus 補位）逐次回報 attempt，
            # 這裡收齊後在 finally 落帳——例外（含取消）也不會漏記。
            vendor = getattr(bus, "_provider_name", "") or ""
            model_name = getattr(bus, "_model_name", "") or ""
            ok, res, err = False, {}, ""
            post_return_cancel = False
            with llm_usage.collect_provider_attempts() as attempts:
                try:
                    sent_to_bus = True
                    ok, res, err = bus.send_message(
                        text, images, cancel_event=cancel_event, grounding=grounding
                    )
                    # provider 已回傳、但使用者在這之後才取消：token 已計費，
                    # 結果卻不會被使用。照實記成 cancelled（billed），不寫 cache。
                    post_return_cancel = bool(ok) and is_cancelled(cancel_event)
                finally:
                    _record_attempts(
                        task_id, vendor, model_name, attempts,
                        fallback_usage=(res or {}).get("usage") if ok else None,
                        fallback_ok=bool(ok),
                        post_return_cancel=post_return_cancel,
                    )
            provider_attempts = len(attempts)

            if post_return_cancel:
                return False, {"cancelled": True, "provider_called": True}, "LLM request cancelled"

            if ok:
                if cache_key:
                    save_cached_response(cache_key, {"ok": True, "text": res.get("text", "")})
                return True, res, "Success"
            else:
                app_err = AppError(ErrorCode.LLM_PROVIDER_ERROR, f"Provider Error: {err}")
                return False, {
                    "error_code": app_err.code.value,
                    # dispatch_task 靠這個欄位判斷能不能重試：已經打到 adapter 的請求，
                    # adapter 自己重試過了，外層再重試就是重試相乘。
                    "provider_called": True,
                    "provider_attempts": provider_attempts,
                }, str(app_err)

        except LLMRequestCancelled:
            return False, {"cancelled": True}, "LLM request cancelled"
        except Exception as e:
            app_err = AppError(ErrorCode.LLM_PROVIDER_ERROR, "Dispatcher system error", ErrorSeverity.RECOVERABLE, e)
            # 例外若發生在 adapter 內，請求已經送出過；標成 provider_called 讓外層不再重試。
            return False, {"error_code": app_err.code.value, "provider_called": sent_to_bus}, str(app_err)

def _record_attempts(task_id, vendor, model_name, attempts, *, fallback_usage=None,
                     fallback_ok=False, post_return_cancel=False):
    """把收集到的 attempt 逐筆寫進 llm_usage_log。記帳失敗只寫 log，不影響回傳。

    - attempts 為空但 bus 回了成功（例如被整個替換掉的 bus）：補一筆 success，
      維持 v0.7「成功一定記帳」的行為。
    - attempts 為空且失敗：沒有證據顯示 provider 被呼叫（quota gate 擋下、
      grounding 不支援），不捏造 attempt。
    - post_return_cancel：最後一筆 success 改記 cancelled（token 照算，屬於
      cancelled_billed_tokens）。
    """
    try:
        rows = [dict(a) for a in attempts]
        if not rows and fallback_ok:
            rows = [{"outcome": llm_usage.OUTCOME_SUCCESS, "latency_ms": None,
                     "usage": fallback_usage}]
        if post_return_cancel and rows:
            for row in reversed(rows):
                if row.get("outcome") == llm_usage.OUTCOME_SUCCESS:
                    row["outcome"] = llm_usage.OUTCOME_CANCELLED
                    break
        for idx, row in enumerate(rows, start=1):
            # [usage] 記在這裡而不是各個 task 類別裡：這是唯一同時知道
            # task_id、vendor、model 與 usage 的地方，改一處就全流程涵蓋。
            llm_usage.record(
                task_id=task_id,
                vendor=vendor,
                model_name=model_name,
                usage=row.get("usage"),
                outcome=row.get("outcome") or llm_usage.OUTCOME_PROVIDER_ERROR,
                latency_ms=row.get("latency_ms"),
                attempt=idx,
            )
    except Exception:
        _LOGGER.warning("[dispatcher] usage 記錄失敗（已忽略）", exc_info=True)


# [Critical Fix] 實例化全域物件，供 Task 腳本 Import 使用
dispatcher = LlmDispatcher()


def dispatch_task(
    task_id, prompt, priority=5, images=None, max_retries=None, cancel_event=None,
    grounding=False, use_cache=True,
):
    """
    向後相容函式：回傳舊版 dict 結構，供 task_3~task_7直接使用。

    max_retries 只適用於「provider 還沒被呼叫」的失敗；provider 暫時性錯誤的重試
    由 adapter 負責（見檔頭 v0.8 第 6 點）。取消後不重試、不寫 cache。

    grounding=True 時額外回 `grounding` 欄位（webSearchQueries / 命中網域 / chunk 數），
    呼叫端要靠 chunk_count 判斷這次是不是真的有搜尋。
    """
    retry_cnt = 0
    try:
        retry_cnt = int(max_retries) if max_retries is not None else 0
    except Exception:
        retry_cnt = 0
    retry_cnt = max(0, retry_cnt)

    attempts = retry_cnt + 1
    last_msg = ""
    provider_called = False
    for i in range(attempts):
        # NOTE(NOTE-002): 每次 provider call 與 retry 前都要先看同一個 event。
        if is_cancelled(cancel_event):
            return {"ok": False, "cancelled": True, "msg": "LLM request cancelled"}
        ok, res, msg = dispatcher.execute(
            task_id, prompt, images, cancel_event=cancel_event, grounding=grounding,
            use_cache=use_cache,
        )
        if ok:
            out = {"ok": True, "text": res.get("text", "")}
            if res.get("cache_hit"):
                out["cache_hit"] = True
                out["cache_key"] = res.get("cache_key")
            if res.get("grounding") is not None:
                out["grounding"] = res.get("grounding")
            return out

        if (res or {}).get("cancelled") or is_cancelled(cancel_event):
            return {"ok": False, "cancelled": True, "msg": "LLM request cancelled"}

        last_msg = msg
        provider_called = provider_called or bool((res or {}).get("provider_called"))
        # NOTE(R1-3): 單層重試。請求一旦送進 adapter（provider_called），adapter 已經依
        # *_MAX_RETRIES 重試過暫時性錯誤；這裡再重試就是兩層相乘。只有「還沒碰到
        # provider」的失敗（bus 載入、DB 暫時性錯誤）才用呼叫端的 max_retries。
        if (res or {}).get("provider_called"):
            break
        # 避免在安全阻擋或設定錯誤時做無效重試
        fatal_error_codes = {ErrorCode.LLM_NOT_BOUND.value, ErrorCode.SECRET_CONFIG_ERROR.value}
        fatal_keywords = [
            "Unknown vendor",
            "API Key missing",
            "Blocked by safety filters",
            # 綁錯 provider 不是暫時性故障，重試只是把同一個錯誤再撞三次。
            "does not support Google Search grounding",
        ]
        if (res or {}).get("error_code") in fatal_error_codes or any(k in (msg or "") for k in fatal_keywords):
            break

        if i < attempts - 1:
            delay = 0.6 * (i + 1)
            if cancel_event is not None:
                if cancel_event.wait(delay):
                    return {"ok": False, "cancelled": True, "msg": "LLM request cancelled"}
            else:
                time.sleep(delay)

    # provider_called 讓呼叫端（例如翻譯器）知道 provider 已被呼叫、adapter 已重試過，
    # 不要再換 task 重打一次（R2-2/F4）。
    return {"ok": False, "msg": last_msg, "provider_called": provider_called}
