# Roothinks source maintenance contract
# 上下游: main/create_app 啟動本層，再註冊 Blueprint、DB、Socket、runtime service 供 HTTP/worker 使用。
# 驗證: python -m pytest test/unit tests -q
# 檔案路徑: app/errors.py
# 產生時間: 2026-07-04 18:50 +08:00
# 版本: v0.2（Fix 7 r3d M2：沒設定模型時給使用者看的訊息 LLM_NOT_CONFIGURED_MESSAGE 與判斷函式）
# 模組定位:
#   Roothinks 中央錯誤分類模組，提供可被 API、背景任務、LLM dispatcher 與
#   Context Chain 共用的結構化錯誤碼。
# 主要責任: 定義穩定錯誤碼、嚴重度與 AppError payload，讓 route、worker 與 UI 使用一致失敗語意。
#   1. 定義 ErrorSeverity 與 ErrorCode。
#   2. 定義 AppError，避免核心路徑只靠自由文字判斷錯誤。
# 維護提醒:
#   - 不要在 AppError.message 放入 secret、完整 prompt 或大量原始 OCR/LLM 內容。
# -----------------------------------------------------------------------------

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class ErrorSeverity(str, Enum):
    RECOVERABLE = "recoverable"
    USER_ACTION_REQUIRED = "user_action_required"
    FATAL = "fatal"


class ErrorCode(str, Enum):
    UNKNOWN = "UNKNOWN"
    INVALID_JSON = "INVALID_JSON"
    DB_SCHEMA_MISMATCH = "DB_SCHEMA_MISMATCH"
    LLM_NOT_BOUND = "LLM_NOT_BOUND"
    LLM_PROVIDER_ERROR = "LLM_PROVIDER_ERROR"
    CONTEXT_CHAIN_INVALID = "CONTEXT_CHAIN_INVALID"
    CONTEXT_INJECTION_FAILED = "CONTEXT_INJECTION_FAILED"
    OCR_DEPENDENCY_MISSING = "OCR_DEPENDENCY_MISSING"
    OCR_TIMEOUT = "OCR_TIMEOUT"
    TRANSLATION_TIMEOUT = "TRANSLATION_TIMEOUT"
    SECRET_CONFIG_ERROR = "SECRET_CONFIG_ERROR"


@dataclass
class AppError(Exception):
    code: ErrorCode
    message: str
    severity: ErrorSeverity = ErrorSeverity.RECOVERABLE
    original_error: Optional[Exception] = None

    def __str__(self) -> str:
        return f"{self.code.value}: {self.message}"

    def to_dict(self) -> dict:
        return {
            "code": self.code.value,
            "message": self.message,
            "severity": self.severity.value,
        }


# Fix 7（審查 r3d M2）：剛裝好、還沒替功能設定模型時，畫面曾直接顯示
# 「LLM_NOT_BOUND: Task 'task_1paqswot' has no LLM binding.」還建議「稍後再試」。
# 這是設定問題，重試不會成功；給使用者看的一律用下面這句（前端 rt_ui.js 用同一句，
# 系統管理者另外會看到「前往模型設定」按鈕）。內部代碼只進 log 與回傳值的 error_code。
LLM_CONFIG_ERROR_CODES = frozenset({ErrorCode.LLM_NOT_BOUND.value, ErrorCode.SECRET_CONFIG_ERROR.value})
LLM_NOT_CONFIGURED_MESSAGE = (
    "這個 AI 功能還沒有設定模型，所以現在不能用；重試也不會成功。"
    "請系統管理者到「模型設定」替它選一個模型。"
)
_LLM_NOT_CONFIGURED_MARKERS = (
    ErrorCode.LLM_NOT_BOUND.value, ErrorCode.SECRET_CONFIG_ERROR.value, "has no LLM binding", "還沒有設定模型",
)


def is_llm_not_configured(message) -> bool:
    """錯誤訊息（或 error_code）是不是「這個功能沒設定模型／金鑰設定壞了」這一類（重試不會好）。"""
    text = str(message or "")
    return any(marker in text for marker in _LLM_NOT_CONFIGURED_MARKERS)
