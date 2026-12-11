# Roothinks source maintenance contract
# 檔案路徑: app/input_safety.py
# 模組定位: 不可信輸入的小型純函式（只用標準函式庫，不匯入 Flask，可單獨測試）。
# 主要責任:
#   1. safe_next_url — 登入後 next 參數只允許站內絕對路徑，擋 //、反斜線、控制字元等 open redirect 變形。
#   2. build_command_argv — 把營運者設定的指令範本拆成 argv（不經 shell），資料欄位只會成為單一參數。
#   3. read_zip_member_limited — 讀 zip 成員前先檢查解壓後大小，擋 zip bomb。
# 維護邊界: 不讀環境變數、不寫檔、不記錄輸入內容。
# 驗證: python -m pytest test/unit/test_input_safety.py -q
from __future__ import annotations

import shlex
import zipfile
from typing import List, Optional

# 瀏覽器會把 \ 當成 /，並在解析前移除 tab／換行；這些字元一律視為不安全。
_UNSAFE_REDIRECT_CHARS = frozenset("\\\t\r\n\x00")


def safe_next_url(next_url: Optional[str]) -> Optional[str]:
    """只允許以單一 / 開頭的站內路徑；其他（絕對網址、//host、/\\host、控制字元）回傳 None。"""
    if not next_url:
        return None
    text = str(next_url)
    if text != text.strip() or any(ch in _UNSAFE_REDIRECT_CHARS or ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        return None
    if not text.startswith("/") or text.startswith("//"):
        return None
    return text


def build_command_argv(template: str, default_arg: str, **fields: str) -> List[str]:
    """把指令範本拆成 argv 後再逐一代入欄位；不經 shell，欄位內容不會被當成指令或額外參數。

    範本含 {image} 時逐段代入所有欄位；否則把 default_arg 接在最後（相容舊的「指令 + 圖檔路徑」寫法）。
    範本若用了管線、重新導向等 shell 語法，請改寫成一支包裝腳本。
    """
    text = str(template or "")
    tokens = shlex.split(text)
    if not tokens:
        raise ValueError("empty command template")
    if "{image}" not in text:
        return tokens + [str(default_arg)]
    return [tok.format(**fields) for tok in tokens]


class ZipMemberTooLarge(ValueError):
    pass


def read_zip_member_limited(zf: zipfile.ZipFile, name: str, max_bytes: int) -> bytes:
    """讀 zip 成員；宣告大小或實際解壓大小超過 max_bytes 就丟 ZipMemberTooLarge。"""
    info = zf.getinfo(name)
    if info.file_size > max_bytes:
        raise ZipMemberTooLarge(name)
    with zf.open(info) as handle:
        data = handle.read(max_bytes + 1)  # 不信任標頭：實際讀到超過上限也拒絕
    if len(data) > max_bytes:
        raise ZipMemberTooLarge(name)
    return data
