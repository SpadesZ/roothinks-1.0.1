// Roothinks source maintenance contract
// 檔案路徑: test/js/test_literature_fast_screening.cjs
// 建立時間: 2026-12-11 +08:00；版本: v1.0（Round 3 benchmark P0「快速篩選」）
// 目的：一鍵篩選送出的是「只改 screening_status、帶目前版號」的 patch；批次共用 batch_id；
//       復原把每篇送回各自原本的狀態（不是一律改回待篩選）；失敗時不提供假的復原。
// 邊界：合成 DOM/fetch，真實鍵盤操作另由 test/e2e/test_main_tasks_e2e.py 驗收。
// 驗證：node test/js/test_literature_fast_screening.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

function setup(responder) {
    const notices = [];
    const sent = [];
    const context = vm.createContext({
        console, URLSearchParams, CSS: {escape: s => s},
        RtUI: {notify: (message, level, opts) => notices.push({message, level, opts}), emptyState: () => ({})},
        window: {literatureApp: {currentPid: 'P1-p'}},
        document: {addEventListener() {}, getElementById: () => null, querySelectorAll: () => []},
        sessionStorage: {getItem: () => null, setItem() {}, removeItem() {}},
        fetch: async (url, init) => {
            const body = JSON.parse(init.body);
            sent.push(body);
            return responder(body);
        },
    });
    const source = fs.readFileSync('app/static/js/literature_library.js', 'utf8')
        .replace('    window.literatureLibrary =',
            '    globalThis.check = {decide, undoLast, setEntries: v => { loadedEntries = v; }, entries: () => loadedEntries}; window.literatureLibrary =');
    vm.runInContext(source, context);
    return {check: context.check, notices, sent};
}

const ok = body => ({ok: true, json: async () => ({status: 'success',
    entry: {entry_id: body.entry_id, screening_status: body.patch.screening_status, _rev: body.base_rev + 1}})});

(async () => {
    {   // 單篇：一個動作就送出，只帶狀態與版號
        const {check, notices, sent} = setup(ok);
        check.setEntries([{entry_id: 'a', screening_status: 'candidate', _rev: 3}]);
        await check.decide(['a'], 'included');
        assert.equal(sent.length, 1);
        assert.deepEqual(Object.keys(sent[0].patch), ['screening_status']);
        assert.equal(sent[0].patch.screening_status, 'included');
        assert.equal(sent[0].base_rev, 3);
        assert.equal(sent[0].batch_id, '');
        assert.equal(check.entries()[0]._rev, 4);
        assert.ok(notices.at(-1).opts && notices.at(-1).opts.action, '決策後要有復原動作');
    }
    {   // 批次 + 復原：每篇回到自己原本的狀態
        const {check, sent} = setup(ok);
        check.setEntries([
            {entry_id: 'a', screening_status: 'candidate', _rev: 0},
            {entry_id: 'b', screening_status: 'excluded', _rev: 5},
        ]);
        await check.decide(['a', 'b'], 'included');
        assert.equal(sent.length, 2);
        assert.ok(sent[0].batch_id && sent[0].batch_id === sent[1].batch_id, '批次決策要共用 batch_id');
        await check.undoLast();
        const back = sent.slice(2).map(b => [b.entry_id, b.patch.screening_status, b.base_rev]).sort();
        assert.deepEqual(back, [['a', 'candidate', 1], ['b', 'excluded', 6]]);
    }
    {   // 失敗：不更新本地狀態、不給假的復原
        const {check, notices} = setup(async () => ({ok: false, json: async () => ({status: 'error', message: '文獻決策已更新'})}));
        check.setEntries([{entry_id: 'a', screening_status: 'candidate', _rev: 1}]);
        await check.decide(['a'], 'excluded');
        assert.equal(check.entries()[0].screening_status, 'candidate');
        assert.equal(notices.at(-1).level, 'danger');
        assert.ok(!notices.at(-1).opts);
    }
    console.log('literature fast screening: 3 scenarios passed');
})().catch(error => { console.error(error); process.exitCode = 1; });
