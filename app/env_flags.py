# Roothinks source maintenance contract
# 檔案路徑: app/env_flags.py
# 模組定位: 安全相關環境變數的預設值（純函式，不匯入 Flask，可單獨測試）。
# 版本: v1.2（Fix 8 r3e M3：registration_mode——註冊開關 open／invite／closed，看不懂的值當 closed）；
#       v1.1（第二輪審查 L5：weak_secret_reason——正式環境拒絕太短或字元種類太少的 SECRET_KEY）；更新 2026-12-11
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


# 範本／範例裡的佔位值。正式環境若沿用這些值，任何看得到範本的人都能偽造 session 簽章。
# 與 deploy_preflight._is_placeholder 保持一致（test/unit/test_input_safety.py 會比對）。
_PLACEHOLDER_EXACT = frozenset({
    "changeme", "change_me", "change-me", "<strong-random>", "<valid-fernet-key>",
    "dev-only-change-me", "default", "placeholder", "todo",
})
_PLACEHOLDER_PREFIXES = ("change_me", "changeme", "replace_", "replace-me")


def is_placeholder_secret(value: Optional[str]) -> bool:
    """True 表示值是空的或是範本佔位值（例如 CHANGE_ME_...），不能當正式密鑰。"""
    v = (value or "").strip().lower()
    if not v:
        return True
    if v in _PLACEHOLDER_EXACT or v.startswith(_PLACEHOLDER_PREFIXES):
        return True
    if "your-domain.example" in v or "example.com" in v:
        return True
    return "<" in v and ">" in v


# 第二輪審查 L5：`SECRET_KEY=dev`、`secret`、`x`*40 不是範本值，但一樣能被猜到或暴力破解。
# 正式環境（非 dev、非程式內 TESTING）要求至少 32 字元、至少 10 種不同字元；
# secrets.token_urlsafe(32)／token_hex(32) 產生的值都遠超過這個門檻。
SECRET_MIN_LENGTH = 32
SECRET_MIN_DISTINCT = 10


def weak_secret_reason(value: Optional[str]) -> Optional[str]:
    """回傳密鑰太弱的原因（給操作者看的英文句子）；夠強時回傳 None。範本值另由 is_placeholder_secret 判斷。"""
    v = (value or "").strip()
    if len(v) < SECRET_MIN_LENGTH:
        return f"is shorter than {SECRET_MIN_LENGTH} characters"
    if len(set(v)) < SECRET_MIN_DISTINCT:
        return f"uses fewer than {SECRET_MIN_DISTINCT} distinct characters"
    return None


# Fix 8（審查 r3e M3）：開放註冊要有開關。任何人都能註冊就能用管理者設定的付費模型連線。
#   open   ：任何人都能註冊（沒設定時的預設，讓本機開發與測試照舊）
#   invite ：要填對 ROOTHINKS_INVITE_CODE 才能註冊（正式 docker-compose.yml 的預設）；沒設定邀請碼＝關閉
#   closed ：不開放註冊，帳號由管理者另外建立
# 看不懂的值一律當 closed：打錯字不能變成「全開」。
REGISTRATION_ENV = "ROOTHINKS_REGISTRATION"
INVITE_CODE_ENV = "ROOTHINKS_INVITE_CODE"
REGISTRATION_MODES = ("open", "invite", "closed")


def registration_mode(environ: Mapping[str, str]) -> str:
    raw = environ.get(REGISTRATION_ENV)
    value = str(raw or "").strip().lower()
    if not value:
        return "open"
    return value if value in REGISTRATION_MODES else "closed"
