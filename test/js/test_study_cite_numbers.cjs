// Roothinks source maintenance contract
// 檔案路徑: test/js/test_study_cite_numbers.cjs
// 目的（Round 3）：AI 輸出有原文引文時，描述後面要有 [n] 來源編號，且與下方同號引文對應；沒有引文就不畫編號。
// 範圍：study_matrix_view.js 的每格 HTML（_cellHtml）與 study_chat.js 的結構化回答卡（appendStructured）。
// 執行：node test/js/test_study_cite_numbers.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

// ---------- 極簡 DOM（只夠 study_chat.js 的 _el/appendChild/textContent 用） ----------
class El {
    constructor(tag) { this.tagName = tag.toUpperCase(); this.children = []; this.attrs = {}; this._text = ''; this.className = ''; this.listeners = {}; }
    set textContent(v) { this._text = String(v); this.children = []; }
    get textContent() { return this._text + this.children.map(c => c.textContent).join(''); }
    appendChild(c) { this.children.push(c); return c; }
    setAttribute(k, v) { this.attrs[k] = String(v); }
    getAttribute(k) { return this.attrs[k]; }
    addEventListener(t, f) { this.listeners[t] = f; }
    all(pred, out = []) { if (pred(this)) out.push(this); this.children.forEach(c => c.all(pred, out)); return out; }
}

// ---------- 1. 矩陣格 ----------
{
    const ctx = vm.createContext({
        console, window: {}, localStorage: {getItem: () => null, setItem() {}},
        document: {addEventListener() {}, getElementById: () => null},
    });
    vm.runInContext(fs.readFileSync('app/static/js/study_matrix_view.js', 'utf8'), ctx);
    const view = vm.runInContext('window.studyMatrixView', ctx);
    const cell = {
        status: 'reported', text: 'Batch size 32 with 5-fold CV.',
        evidence: [
            {ref: 'b12', page: 3, quote: 'we used a batch size of 32'},
            {ref: 'b20', page: 5, quote: 'five-fold cross validation'},
        ],
    };
    const html = view._cellHtml({paperId: 'p1', title: 'Paper 1', role: 'baseline'}, {id: 'd1', label: '方法'}, cell);
    const marks = [...html.matchAll(/data-cite-n="(\d+)"/g)].map(m => m[1]);
    assert.deepEqual(marks, ['1', '2'], `矩陣格描述後面沒有 [1][2] 來源編號（找到 ${JSON.stringify(marks)}）`);
    assert.ok(/data-cite-n="2"[^>]*data-evidence-anchor="b20"/.test(html), '來源 [2] 沒有指到第二段引文 b20');
    const labels = [...html.matchAll(/data-cite-label="(\d+)">\[(\d+)\]/g)].map(m => m[1]);
    assert.deepEqual(labels, ['1', '2'], '下方引文沒有標上同號 [1][2]');
    const noEv = view._cellHtml({paperId: 'p1', title: 'Paper 1', role: 'baseline'}, {id: 'd1', label: '方法'},
        {status: 'uncertain', text: 'Unclear.'});
    assert.ok(!/data-cite-n/.test(noEv), '沒有引文的格子不可以出現來源編號');
    const evil = view._cellHtml({paperId: 'p1', title: 'P', role: 'baseline'}, {id: 'd1', label: 'x'},
        {status: 'reported', text: 't', evidence: [{ref: '"><img src=x onerror=alert(1)>', page: 1, quote: 'q'}]});
    assert.ok(!/<img/.test(evil), '來源編號把引文 ref 原樣插進 HTML（XSS）');
}

// ---------- 2. 家教結構化回答卡 ----------
{
    const history = new El('div');
    const ctx = vm.createContext({
        console, setTimeout, clearTimeout, URLSearchParams,
        window: {location: {search: '?pid=P-p', pathname: '/study/project/P-p'}, addEventListener() {}},
        document: {createElement: t => new El(t), getElementById: () => null, addEventListener() {}, querySelector: () => null},
        localStorage: {getItem: () => null, setItem() {}},
    });
    const src = fs.readFileSync('app/static/js/study_chat.js', 'utf8');
    vm.runInContext(src + '\n;globalThis.__Chat = (typeof StudyChat !== "undefined" ? StudyChat : (typeof StudyChatManager !== "undefined" ? StudyChatManager : null));', ctx);
    const Klass = ctx.__Chat;
    assert.ok(Klass, '找不到 study_chat.js 的類別');
    const chat = Object.create(Klass.prototype);
    Object.assign(chat, {historyContainer: history, scrollToBottom() {}, currentConversation: null});
    chat.appendStructured({
        mode: 'explain', interpretation: 'AI says.',
        points: [
            {text: 'Point A', evidence: [{ref: 'b1', page: 2, quote: 'qa'}]},
            {text: 'Point B', evidence: []},
            {text: 'Point C', evidence: [{ref: 'b3', page: 4, quote: 'qc1'}, {ref: 'b4', page: 4, quote: 'qc2'}]},
        ],
        uncertainty: {level: 'low'}, system_check: {quotes_found: 3},
    }, false);
    const marks = history.all(e => e.attrs['data-cite-n']).map(e => e.attrs['data-cite-n']);
    assert.deepEqual(marks, ['1', '2', '3'], `回答卡論點後面沒有連續的 [n] 來源編號（找到 ${JSON.stringify(marks)}）`);
    const chips = history.all(e => e.attrs['data-cite-label']).map(e => e.attrs['data-cite-label']);
    assert.deepEqual(chips, ['1', '2', '3'], '下方引文沒有標上與論點相同的編號');
    const m3 = history.all(e => e.attrs['data-cite-n'] === '3')[0];
    assert.equal(m3.tagName, 'BUTTON');
    assert.ok(/來源 3/.test(m3.attrs['aria-label'] || ''), '來源編號按鈕沒有可讀的名稱');
}
console.log('study cite numbers: ok');
