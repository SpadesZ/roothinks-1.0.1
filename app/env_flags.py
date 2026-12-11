# Roothinks source maintenance contract
# 檔案路徑: app/env_flags.py
# 模組定位: 安全相關環境變數的預設值（純函式，不匯入 Flask，可單獨測試）。
# 主要責任: 把「預設關閉、只能用環境變數明確打開」的安全開關集中在一處，create_app 與 deploy_preflight 共用同一個判斷。
# 維護邊界: 只讀傳入的 mapping，不讀檔、不寫任何狀態。
# 驗證: python -m pytest test/unit/test_env_flags.py -q
from __future__ import annotations

from typing import Mapping, Optional

TRUE_VALUES = frozenset({"1", "true", "yes", "y", "on"})
FALSE_VALUES = frozenset({"0", "false", "no", "n", "off"})

# 網址參數 token（?access_token=／?token=）會進入存取日誌、反向代理日誌、瀏覽器歷史與 Referer。
# 預設拒絕；仍有舊用戶端時，Owner 可設 API_QUERY_TOKEN_ALLOWED=1 暫時打開（見 RUNBOOK_QUERY_TOKEN_SHUTOFF）。
QUERY_TOKEN_ENV = "API_QUERY_TOKEN_ALLOWED"
QUERY_TOKEN_DEFAULT = False


def to_bool(raw: Optional[str], default: bool = False) -> bool:
    """寬鬆解析布林；無法辨識的值回傳 default。"""
    if raw is None:
        return default
    v = str(raw).strip().lower()
    if v in TRUE_VALUES:
        return True
    if v in FALSE_VALUES:
        return False
    return default


def query_token_allowed(environ: Mapping[str, str]) -> bool:
    """網址參數 token 只有在環境變數明確設為真值時才允許；未設定或無法辨識一律拒絕。"""
    return to_bool(environ.get(QUERY_TOKEN_ENV), QUERY_TOKEN_DEFAULT)
