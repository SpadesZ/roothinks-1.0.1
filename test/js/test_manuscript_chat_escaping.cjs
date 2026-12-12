// Roothinks source maintenance contract
// 檔案路徑: test/js/test_manuscript_chat_escaping.cjs
// 建立時間: 2026-12-12 +08:00；版本: v1.0（Round 3 審查 r3a H1：Manuscript AI 起草對話的儲存型 XSS）
// 目的: 使用者訊息、模型回覆、草稿卡、系統訊息、進度文字、以及「對話紀錄重播」（chat_history，其他成員載入時走的路）
//   都不能把不可信文字寫進 innerHTML；畫面上要照原樣看到那串文字。
// 邊界: 合成 DOM（記下每一次 innerHTML 寫入）、合成 socket；跑真的 safe_html.js 與 manuscript_soed.js。
// 驗證: node test/js/test_manuscript_chat_escaping.cjs
//   在審查版 f55fc73 上會失敗：addBubble 把「<img src=x onerror=…>」寫進 innerHTML。
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const PAYLOAD = '請幫我寫引言 <img src=x onerror="window.__xss=11"><script>window.__xss=12</script>';
const MODEL = '<svg onload=window.__xss=13>Draft</svg>\n**Introduction** [1]';
const htmlWrites = [];

class FakeNode {
    constructor(tag, text) {
        this.tagName = tag ? tag.toUpperCase() : '#text';
        this.nodeType = tag ? 1 : 3;
        this._text = text || '';
        this.children = [];
        this.attrs = {};
        this.style = {};
        this.listeners = {};
        this.className = '';
        this.id = '';
    }
    appendChild(c) { this.children.push(c); c.parentNode = this; return c; }
    replaceChildren(...cs) { this.children = []; cs.forEach(c => this.appendChild(c)); }
    remove() { if (this.parentNode) this.parentNode.children = this.parentNode.children.filter(c => c !== this); }
    setAttribute(k, v) { this.attrs[k] = String(v); }
    getAttribute(k) { return this.attrs[k]; }
    addEventListener(name, fn) { this.listeners[name] = fn; }
    set innerHTML(v) { htmlWrites.push(String(v)); this.children = []; this._rawHtml = String(v); }
    get innerHTML() {
        if (this._rawHtml != null && !this.children.length) return this._rawHtml;
        return this.children.map(c => c.nodeType === 3
            ? c._text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
            : (c.tagName === 'BR' ? '<br>' : `<${c.tagName.toLowerCase()}>${c.innerHTML}</${c.tagName.toLowerCase()}>`)).join('');
    }
    set textContent(v) { this.children = [new FakeNode(null, String(v))]; }
    get textContent() { return this.nodeType === 3 ? this._text : this.children.map(c => c.textContent).join(''); }
    get innerText() { return this.nodeType === 3 ? this._text : this.children.map(c => c.tagName === 'BR' ? '\n' : c.innerText).join(''); }
    _all() { return [this, ...this.children.flatMap(c => c._all ? c._all() : [])]; }
    querySelector(sel) {
        const cls = sel.startsWith('.') ? sel.slice(1) : null;
        return this._all().slice(1).find(n => n.nodeType === 1 && cls && String(n.className).split(/\s+/).includes(cls)) || null;
    }
}

const chat = new FakeNode('div');
const byId = {};
const document = {
    createElement: tag => new FakeNode(tag),
    createTextNode: text => new FakeNode(null, text),
    getElementById: id => chat._all().find(n => n.id === id) || byId[id] || null,
    addEventListener() {},
};
const window = {};
const context = vm.createContext({console, window, document, setTimeout() { return 1; }, clearTimeout() {}});
vm.runInContext(fs.readFileSync('app/static/js/safe_html.js', 'utf8'), context);
vm.runInContext(fs.readFileSync('app/static/js/manuscript_soed.js', 'utf8'), context);
context.window.RtSafeHtml = context.window.RtSafeHtml || context.RtSafeHtml;
const Soed = vm.runInContext('ManuSoed', context);

const handlers = {};
const imported = [];
const soed = Object.create(Soed.prototype);
Object.assign(soed, {
    app: {chatContainer: chat, pid: 'P-p', socket: {connected: true, on: (ev, fn) => { handlers[ev] = fn; }, emit() {}},
          drafterTargetSection: {value: 'introduction'}, importToEditor: c => imported.push(c)},
    _clearAckTimeout() {}, _clearTypingTimeout() {}, _setJobControls() {},
});
soed.importToEditor = c => imported.push(c);

function assertNoMarkupLeak(where) {
    const bad = htmlWrites.filter(w => /<img|<script|<svg|onerror|onload/i.test(w));
    assert.deepEqual(bad, [], `${where}：不可信文字被寫進 innerHTML（會被當成 HTML 執行）：${bad[0]}`);
}

// 1) 送出當下：使用者訊息、AI 回覆、草稿卡、系統訊息、進度文字
soed.addBubble('user', PAYLOAD);
assertNoMarkupLeak('使用者訊息泡泡');
assert.ok(chat.textContent.includes('<img src=x onerror="window.__xss=11">'), '使用者打的文字要照原樣顯示');
soed.addBubble('ai', MODEL);
soed.addDraftCard(MODEL);
assertNoMarkupLeak('AI 回覆／草稿卡');
soed.addSystemMessage(`工作失敗：${PAYLOAD}`);
soed.showTypingIndicator();
soed.updateTypingIndicator(`AI ${PAYLOAD}`);
soed.addCard('sheet', {cell: PAYLOAD}, '表格');
soed.addCard('image_mermaid', PAYLOAD, '流程圖');
assertNoMarkupLeak('系統訊息／進度／表格卡');

// 草稿卡的「放進章節編輯」按鈕：用 addEventListener，不是 onclick 字串；送進編輯器的是已 escape 的文字
const card = chat._all().find(n => String(n.className).includes('draft-card-btn'));
assert.ok(card, '草稿卡沒有「放進章節編輯」按鈕');
assert.equal(card.getAttribute('onclick'), undefined, '草稿卡按鈕不該再用 onclick 字串');
card.listeners.click();
assert.ok(imported.length === 1 && !/<svg/i.test(imported[0]) && imported[0].includes('&lt;svg'), `匯入編輯器的內容沒有 escape：${imported[0]}`);

// 2) 重新載入（或另一位成員開啟）：chat_history 重播存檔的對話
if (typeof soed.setupSocketEvents === 'function') {
    soed._setConnectionBadge = () => {};
    try { soed.setupSocketEvents(); } catch (e) { /* 只需要 handler 註冊 */ }
}
assert.equal(typeof handlers.chat_history, 'function', '找不到 chat_history handler');
htmlWrites.length = 0;
handlers.chat_history({section: 'introduction', history: [
    {role: 'user', content: PAYLOAD, type: 'text'},
    {role: 'ai', type: 'draft', chat_msg: MODEL, content: MODEL},
]});
assertNoMarkupLeak('對話紀錄重播（chat_history）');
assert.ok(chat.textContent.includes('onerror="window.__xss=11"'), '重播後要照原樣看到使用者的文字');

// 3) 即時回覆事件
htmlWrites.length = 0;
handlers.ai_response({type: 'draft', chat_msg: PAYLOAD, content: MODEL});
handlers.ai_response({type: 'text', content: PAYLOAD});
handlers.ai_response({type: 'error', content: PAYLOAD});
assertNoMarkupLeak('ai_response');

console.log('manuscript chat escaping: 3 scenarios passed');
