# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_auth_form_keeps_input.py
# 目的: Fix 7（Round 3 審查 d）L1、L2、L12：
#   L1  註冊失敗時保留 Email，錯誤顯示在出錯的欄位旁（aria-invalid＋aria-describedby），不是頁首。
#   L2  註冊成功的 flash 要在下一頁就顯示掉，登出後的登入頁不能再出現「註冊成功，歡迎！」。
#   L12 登入失敗後，表單仍帶著完整的 next（含 ? 與 & 的站內網址），成功後回到原本要去的頁面。
# 邊界: 只用 in-memory SQLite（沿用 test_email_auth 的 fixture），不碰 data/。
# 驗證: python -m pytest test/unit/test_auth_form_keeps_input.py -q
import re
from html import unescape
from urllib.parse import parse_qs, urlsplit

from test_email_auth import _logout, _register, app_session, client  # noqa: F401（fixture）


def _field(page, field_id):
    m = re.search(r'<input[^>]*\bid="%s"[^>]*>' % field_id, page)
    assert m, f'找不到欄位 {field_id}'
    return m.group(0)


def test_register_mismatch_keeps_the_email_and_puts_the_error_beside_confirm(client):
    page = client.post('/auth/register', data={
        'email': 'keep.me@example.com', 'password': 'password123', 'confirm_password': 'password124',
    }).data.decode()
    email = _field(page, 'email')
    assert 'value="keep.me@example.com"' in email, f'Email 被清空：{email}'
    confirm = _field(page, 'confirm_password')
    assert 'aria-invalid="true"' in confirm, f'確認密碼欄沒有標出錯誤：{confirm}'
    described = re.search(r'aria-describedby="([^"]+)"', confirm)
    assert described, confirm
    err_id = described.group(1).split()[-1]
    err = re.search(r'id="%s"[^>]*>([^<]+)<' % err_id, page)
    assert err and '兩次密碼不一致' in err.group(1), f'錯誤沒有在欄位旁：{err_id}'
    assert 'alert alert-danger' not in page, '錯誤仍放在頁首'
    assert 'password123' not in page, '密碼不能被放回頁面'


def test_register_bad_email_marks_the_email_field(client):
    page = client.post('/auth/register', data={
        'email': 'not-an-email', 'password': 'password123', 'confirm_password': 'password123',
    }).data.decode()
    email = _field(page, 'email')
    assert 'aria-invalid="true"' in email and 'value="not-an-email"' in email, email


def test_register_success_flash_does_not_reappear_on_the_login_page_after_logout(client):
    _register(client, 'flash.once@example.com')
    client.post('/auth/logout')
    _logout(client)
    page = client.get('/auth/login').data.decode()
    assert '註冊成功' not in page, '登出後的登入頁又出現舊的「註冊成功，歡迎！」'


def test_failed_login_keeps_the_whole_next_url_and_success_goes_there(client):
    _register(client, 'next.keeper@example.com')
    _logout(client)
    client.post('/auth/logout')
    target = '/study/view?pid=E2E-p&tab=papers'
    first = client.get('/auth/login', query_string={'next': target}).data.decode()
    action = unescape(re.search(r'<form method="POST" action="([^"]+)"', first).group(1))
    assert parse_qs(urlsplit(action).query).get('next') == [target], f'表單網址的 next 不完整：{action}'
    failed = client.post(action, data={'email': 'next.keeper@example.com', 'password': 'wrong-pass',
                                       'next': target}).data.decode()
    action2 = unescape(re.search(r'<form method="POST" action="([^"]+)"', failed).group(1))
    assert parse_qs(urlsplit(action2).query).get('next') == [target], f'登入失敗後 next 不完整：{action2}'
    hidden = unescape(re.search(r'name="next" value="([^"]*)"', failed).group(1))
    assert hidden == target
    ok = client.post(action2, data={'email': 'next.keeper@example.com', 'password': 'password123', 'next': hidden})
    assert ok.status_code == 302 and ok.headers['Location'].endswith(target), ok.headers.get('Location')
