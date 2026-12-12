// 目的（Fix 5／審查 r3b L10）：提示條不能無限疊起來蓋住頁面按鈕。同一個提示區最多留 3 條，先移掉最舊的。
// 用 vm 沙盒載入真的 app/static/js/rt_ui.js，只假造最少的 DOM。
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm');

function el(tag) {
    const e = {tagName: tag, children: [], attrs: {}, style: {}, className: '', textContent: '', parentNode: null,
        setAttribute(k, v) { this.attrs[k] = String(v); }, getAttribute(k) { return this.attrs[k]; },
        appendChild(c) { c.parentNode = this; this.children.push(c); return c; },
        removeChild(c) { this.children = this.children.filter(x => x !== c); c.parentNode = null; return c; },
        remove() { if (this.parentNode) this.parentNode.removeChild(this); },
        addEventListener() {}};
    return e;
}
const byId = {};
const body = el('body');
const head = el('head');
const document = {
    body, head,
    createElement: tag => el(tag),
    getElementById: id => byId[id] || null,
};
// host() 用 getElementById 找提示區；appendChild 時登錄 id。
const origAppend = body.appendChild.bind(body);
body.appendChild = c => { if (c.id) byId[c.id] = c; return origAppend(c); };
head.appendChild = c => { if (c.id) byId[c.id] = c; return c; };

const ctx = vm.createContext({console, document, window: {}, setTimeout: () => 0, clearTimeout() {}});
ctx.window = ctx;
vm.runInContext(fs.readFileSync('app/static/js/rt_ui.js', 'utf8'), ctx);

for (let i = 1; i <= 6; i++) ctx.RtUI.notify(`第 ${i} 個錯誤：上傳失敗`, 'danger');
const hostEl = byId['rt-notice-host'];
assert.ok(hostEl, '提示區沒有建立');
const texts = hostEl.children.map(b => b.children[0].textContent);
assert.ok(hostEl.children.length <= 3, `提示條疊了 ${hostEl.children.length} 條：${texts.join('／')}`);
assert.deepEqual(texts, ['第 4 個錯誤：上傳失敗', '第 5 個錯誤：上傳失敗', '第 6 個錯誤：上傳失敗'], '留下的應該是最新的三條');
console.log('rt_ui notice cap: ok');
