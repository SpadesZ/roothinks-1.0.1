// 目的（Fix 7／審查 r3d M2）：沒設定 AI 模型（LLM_NOT_BOUND）時，提示不能顯示內部代碼、不能叫人稍後再試；
// 一般使用者看到「請系統管理者到「模型設定」…」，系統管理者（頁面有 <meta name="rt-can-setup" content="1">）多一顆「前往模型設定」。
// 用 vm 沙盒載入真的 app/static/js/rt_ui.js，只假造最少的 DOM。
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm');

function el(tag) {
    return {tagName: tag, children: [], attrs: {}, style: {}, className: '', textContent: '', parentNode: null,
        setAttribute(k, v) { this.attrs[k] = String(v); }, getAttribute(k) { return this.attrs[k]; },
        appendChild(c) { c.parentNode = this; this.children.push(c); return c; },
        removeChild(c) { this.children = this.children.filter(x => x !== c); c.parentNode = null; return c; },
        remove() { if (this.parentNode) this.parentNode.removeChild(this); },
        addEventListener() {}};
}

function load(isAdmin) {
    const byId = {};
    const body = el('body'), head = el('head');
    const meta = el('meta'); meta.setAttribute('content', '1');
    const document = {
        body, head,
        createElement: tag => el(tag),
        getElementById: id => byId[id] || null,
        querySelector: sel => (isAdmin && sel === 'meta[name="rt-can-setup"]') ? meta : null,
    };
    const origAppend = body.appendChild.bind(body);
    body.appendChild = c => { if (c.id) byId[c.id] = c; return origAppend(c); };
    head.appendChild = c => { if (c.id) byId[c.id] = c; return c; };
    const ctx = vm.createContext({console, document, window: {}, setTimeout: () => 0, clearTimeout() {}});
    ctx.window = ctx;
    vm.runInContext(fs.readFileSync('app/static/js/rt_ui.js', 'utf8'), ctx);
    return {ctx, byId};
}

function texts(node) {
    const out = [];
    (function walk(n) { if (n.textContent) out.push(n.textContent); (n.children || []).forEach(walk); })(node);
    return out.join(' ');
}

const RAW = "AI 全新生成失敗：LLM Error: LLM_NOT_BOUND: Task 'task_1paqswot' has no LLM binding.。你目前的內容沒有被改動，可以稍後再試。";

for (const isAdmin of [false, true]) {
    const {ctx, byId} = load(isAdmin);
    ctx.RtUI.notify(RAW, 'danger');
    const bar = byId['rt-notice-host'].children[0];
    const shown = texts(bar);
    for (const bad of ['LLM_NOT_BOUND', 'has no LLM binding', 'task_1paqswot', '稍後再試']) {
        assert.ok(!shown.includes(bad), `${isAdmin ? '管理者' : '一般使用者'}看到「${bad}」：${shown}`);
    }
    assert.ok(shown.includes('模型設定'), `沒有說下一步：${shown}`);
    const hasGo = shown.includes('前往模型設定');
    assert.equal(hasGo, isAdmin, isAdmin ? '系統管理者應該有「前往模型設定」' : '一般使用者不該有「前往模型設定」（進不去）');
    if (!isAdmin) assert.ok(shown.includes('請系統管理者'), `一般使用者要知道找誰：${shown}`);
    assert.equal(ctx.RtUI.isLlmNotConfigured('SECRET_CONFIG_ERROR: bad key'), true);
    assert.equal(ctx.RtUI.isLlmNotConfigured('上傳失敗'), false);
}
console.log('rt_ui llm not configured: ok');
