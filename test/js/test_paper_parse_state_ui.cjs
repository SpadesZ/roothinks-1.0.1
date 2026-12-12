// Roothinks source maintenance contract
// 檔案路徑: test/js/test_paper_parse_state_ui.cjs
// 建立時間: 2026-12-12 +08:00；版本: v1.0（Fix 6／審查 r3c M1、M2）
// 目的：
//   M2：剛上傳、還沒解析的 PDF，Study 側欄要說「尚未解析」並指到文獻頁（不是「處理中」）；文獻庫要說
//       「已上傳，待解析」（不是「全文 xxx／去研讀」）。真的在解析才說「解析中」；失敗說「解析失敗」並指到重跑。
//   M1：側欄每個勾選框都有名稱（aria-label 帶論文標題）；「閱讀全文」用深色背景上讀得到的樣式（不是 btn-outline-primary）。
//   另外：論文標題裡的引號不能跳出 title／aria-label 屬性（標題來自 PDF 或匯入的書目，不可信）。
// 邊界：合成 DOM；真的畫面、axe 與點擊由 test/e2e/test_e2e_states.py 驗。
// 驗證：node test/js/test_paper_parse_state_ui.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

function fakeDiv() {
    let text = '';
    return {
        set innerText(v) { text = String(v); },
        set textContent(v) { text = String(v); },
        get innerHTML() { return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); },
    };
}

function studyRender(papers) {
    const context = vm.createContext({
        console, setTimeout, clearTimeout, URLSearchParams,
        window: {location: {search: '?pid=P-p', pathname: '/study'}},
        document: {createElement: fakeDiv, getElementById: () => null},
        localStorage: {getItem: () => null, setItem() {}, removeItem() {}},
    });
    vm.runInContext(fs.readFileSync('app/static/js/study_core.js', 'utf8'), context);
    const Core = vm.runInContext('StudyCore', context);
    const app = Object.create(Core.prototype);
    app.pid = 'P-p';
    const container = {innerHTML: ''};
    app.renderPaperList(papers, container);
    return container.innerHTML;
}

function itemOf(html, paperId) {
    const parts = html.split('list-group-item').slice(1);
    const hit = parts.find(p => p.includes(`value="${paperId}"`));
    assert.ok(hit, `找不到 ${paperId} 那一列`);
    return hit;
}

function libraryRender(entries) {
    const host = {innerHTML: '', querySelectorAll: () => [], querySelector: () => null};
    const context = vm.createContext({
        console, URLSearchParams, CSS: {escape: s => s},
        RtUI: {notify() {}, emptyState: () => ({})},
        window: {literatureApp: {currentPid: 'P1-p'}},
        document: {
            addEventListener() {}, createElement: fakeDiv, querySelectorAll: () => [],
            getElementById: id => (id === 'libraryTableBody' ? host : null),
        },
        sessionStorage: {getItem: () => null, setItem() {}, removeItem() {}},
    });
    const source = fs.readFileSync('app/static/js/literature_library.js', 'utf8')
        .replace('    window.literatureLibrary =',
            '    globalThis.check = {renderLibrary, setEntries: v => { loadedEntries = v; }}; window.literatureLibrary =');
    vm.runInContext(source, context);
    context.check.setEntries(entries);
    context.check.renderLibrary();
    return host.innerHTML;
}

function rowOf(html, entryId) {
    const rows = html.split('<tr class="lib-row"').slice(1);
    const hit = rows.find(r => r.includes(`data-entry="${entryId}"`));
    assert.ok(hit, `找不到 ${entryId} 那一列`);
    return hit.slice(hit.lastIndexOf('<td class="align-top">'));  // 只看最後一欄（PDF）
}

{   // M2：Study 側欄四種狀態各說各的
    const base = {status: 'pending', is_ready: false};
    const html = studyRender([
        {paper_id: 'UP1', title: 'Uploaded only', ...base, parse_state: 'not_parsed'},
        {paper_id: 'RUN1', title: 'Parsing now', ...base, parse_state: 'processing'},
        {paper_id: 'BAD1', title: 'Parse failed', ...base, parse_state: 'failed'},
        {paper_id: 'OK1', title: 'Ready paper', status: 'ready', is_ready: true, parse_state: 'ready'},
    ]);
    const up = itemOf(html, 'UP1');
    assert.ok(!up.includes('處理中'), `未解析的 PDF 不能說「處理中」：${up}`);
    assert.ok(up.includes('尚未解析'), '未解析的 PDF 要說「尚未解析」');
    assert.match(up, /href="\/literature\?pid=P-p#step4-parse"[^>]*>[\s\S]*到文獻頁解析/, '要附「到文獻頁解析」連結');
    const run = itemOf(html, 'RUN1');
    assert.ok(run.includes('解析中') && !run.includes('到文獻頁'), '真的在解析：說「解析中」，不叫人去按解析');
    const bad = itemOf(html, 'BAD1');
    assert.ok(bad.includes('解析失敗') && bad.includes('到文獻頁重跑解析'), '失敗要說失敗並指到重跑');
    for (const row of [up, run, bad]) assert.match(row, /paper-checkbox"[^>]*disabled/, '還不能比較的勾選框要停用');
    const ok = itemOf(html, 'OK1');
    assert.ok(ok.includes('可閱讀') && ok.includes('閱讀全文'));
    assert.doesNotMatch(ok, /paper-checkbox"[^>]*disabled/);
}

{   // M1：勾選框有名稱、深色側欄上的按鈕不是 btn-outline-primary
    const html = studyRender([{paper_id: 'OK1', title: 'Ready paper', status: 'ready', is_ready: true, parse_state: 'ready'}]);
    const box = html.match(/<input[^>]*paper-checkbox[^>]*>/);
    assert.ok(box, '沒有勾選框');
    assert.match(box[0], /aria-label="選取「Ready paper」來比較"/, `勾選框沒有帶論文標題的名稱：${box[0]}`);
    assert.ok(!html.includes('btn-outline-primary'), '深色側欄上的「閱讀全文」用 btn-outline-primary 對比不足（axe color-contrast）');
}

{   // 標題裡的引號不能跳出屬性
    const html = studyRender([{paper_id: 'X1', title: 'Evil" onmouseover="window.__xss=1', status: 'ready', is_ready: true,
                               parse_state: 'ready'}]);
    assert.ok(!/\sonmouseover="/.test(html), `標題的引號跳出了屬性：${html}`);
}

{   // M2：文獻庫的 PDF 欄
    const entry = (id, paperId, state) => ({entry_id: id, title: `T ${id}`, screening_status: 'included', _rev: 0, paper_id: paperId,
                                            ...(state ? {paper_parse_state: state} : {})});
    const html = libraryRender([entry('e1', 'UP1', 'not_parsed'), entry('e2', 'OK1', 'ready'), entry('e3', 'RUN1', 'processing'),
                                entry('e4', 'BAD1', 'failed'), entry('e5', 'OLD1', null)]);
    const up = rowOf(html, 'e1');
    assert.ok(!up.includes('全文 UP1') && !up.includes('去研讀'), `未解析的 PDF 不能顯示「全文／去研讀」：${up}`);
    assert.ok(up.includes('已上傳，待解析') && up.includes('href="#step4-parse"'), '要說「已上傳，待解析」並指到步驟 4');
    const ok = rowOf(html, 'e2');
    assert.ok(ok.includes('全文 OK1') && ok.includes('去研讀'), '解析完成才有「全文／去研讀」');
    assert.ok(rowOf(html, 'e3').includes('解析中'));
    assert.ok(rowOf(html, 'e4').includes('解析失敗'));
    const old = rowOf(html, 'e5');
    assert.ok(!old.includes('去研讀'), '不知道解析狀態時不能說有全文可以研讀');
}

console.log('test_paper_parse_state_ui: ok');
