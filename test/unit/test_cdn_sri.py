# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_cdn_sri.py
# 目的: Fix 7（r3d L4 的 SRI 部分）：樣板裡每一個從外部 CDN 載入的 <script src> 與 <link rel=stylesheet href>
#   都要帶 integrity（sha384）與 crossorigin，CDN 被竄改時瀏覽器才會拒絕執行。
#   CSP 的 'unsafe-inline' 是另一件事，列在 PROJECT_STATE 的待辦（要先把行內 script 搬走）。
# 驗證: python -m pytest test/unit/test_cdn_sri.py -q
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Google 的載入程式（Drive 匯出用）網址不帶版本、內容會變，無法釘 SRI；只在使用者按 Google Drive 時才用到。
# 列在 PROJECT_STATE 待辦（r3d L4 剩下的部分）。新增的外部資源不能加進這裡，除非也寫明理由。
UNVERSIONED_LOADERS = {'https://apis.google.com/js/api.js', 'https://accounts.google.com/gsi/client'}
TEMPLATES = ROOT / 'app' / 'templates'
TAG = re.compile(r'<(script|link)\b[^>]*>', re.S | re.I)
EXTERNAL = re.compile(r'''\b(?:src|href)\s*=\s*["'](https?:)?//''', re.I)


def _external_tags():
    for path in sorted(TEMPLATES.rglob('*.html')):
        # 去掉註解但保留換行，回報的行號才對得上原檔。
        text = re.sub(r'\{#.*?#\}|<!--.*?-->', lambda c: '\n' * c.group(0).count('\n'),
                      path.read_text(encoding='utf-8'), flags=re.S)
        for m in TAG.finditer(text):
            tag = m.group(0)
            if m.group(1).lower() == 'link' and not re.search(r'rel\s*=\s*["\']stylesheet', tag, re.I):
                continue
            if EXTERNAL.search(tag):
                yield path.relative_to(ROOT).as_posix(), text.count('\n', 0, m.start()) + 1, ' '.join(tag.split())


def test_every_cdn_script_and_stylesheet_has_sri():
    missing = [f'{p}:{line} {tag[:120]}' for p, line, tag in _external_tags()
               if not any(f'"{u}"' in tag for u in UNVERSIONED_LOADERS) and (not re.search(r'integrity\s*=\s*["\']sha(256|384|512)-[A-Za-z0-9+/=]{40,}["\']', tag)
               or not re.search(r'crossorigin\s*=', tag))]
    assert not missing, 'CDN 資源缺 integrity／crossorigin：\n' + '\n'.join(missing)


def test_the_check_really_sees_cdn_tags():
    assert sum(1 for _ in _external_tags()) >= 10
