# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_account_errors_and_words.py
# 建立時間: 2026-12-19；版本: v1.0（Fix 8／Round 3 審查 e L6）
# 目的:
#   1. 帳號頁改密碼的錯誤要放在出錯的欄位旁（aria-invalid＋aria-describedby），不是只在頁首。
#   2. 用詞：設定頁不再說「線路」；文獻頁與寫作頁不再有說不清楚會做什麼的「取消鎖定」
#      （寫作頁那顆還是沒有任何動作的按鈕）；文獻搜尋鈕說清楚會用 AI 並開 Google Scholar 新分頁。
# 邊界: 只用 in-memory SQLite（沿用 test_email_auth 的 fixture），不碰 data/。
# 驗證: python -m pytest test/unit/test_account_errors_and_words.py -q
import re
from pathlib import Path

import pytest

from test_email_auth import _register, app_session, client  # noqa: F401（fixture）

ROOT = Path(__file__).resolve().parents[2]


def _field(page, field_id):
    m = re.search(r'<input[^>]*\bid="%s"[^>]*>' % field_id, page)
    assert m, f'找不到欄位 {field_id}'
    return m.group(0)


@pytest.mark.parametrize("form,field,word", [
    ({"old_password": "wrong-password", "new_password": "newpassword1", "confirm_password": "newpassword1"},
     "old_password", "舊密碼錯誤"),
    ({"old_password": "password123", "new_password": "newpassword1", "confirm_password": "newpassword2"},
     "confirm_password", "兩次新密碼不一致"),
])
def test_account_error_is_beside_the_field(client, form, field, word):
    _register(client, "acct.user@example.com")
    page = client.post("/auth/account", data=form).data.decode()
    tag = _field(page, field)
    assert 'aria-invalid="true"' in tag, f"{field} 沒有標出錯誤：{tag}"
    described = re.search(r'aria-describedby="([^"]+)"', tag)
    assert described, tag
    err_id = described.group(1).split()[-1]
    err = re.search(r'id="%s"[^>]*>([^<]+)<' % err_id, page)
    assert err and word in err.group(1), f"錯誤沒有放在 {field} 旁"
    assert "alert alert-danger" not in page, "錯誤仍只放在頁首"


def test_unclear_words_are_gone():
    setup = (ROOT / "app/templates/lava_setup.html").read_text(encoding="utf-8")
    setup_js = (ROOT / "app/static/js/lava_setup.js").read_text(encoding="utf-8")
    assert "線路" not in setup and "線路" not in setup_js, "設定頁還在用「線路」"
    lit = (ROOT / "app/templates/literature.html").read_text(encoding="utf-8")
    ms = (ROOT / "app/templates/manuscript_workspace.html").read_text(encoding="utf-8")
    assert "取消鎖定" not in lit and "取消鎖定" not in ms, "還有說不清楚會做什麼的「取消鎖定」"
    scholar = (ROOT / "app/static/js/literature_scholar.js").read_text(encoding="utf-8")
    assert "執行雲端分析並開啟 Scholar" not in lit + scholar
