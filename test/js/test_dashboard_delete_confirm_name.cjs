// Roothinks source maintenance contract
// 檔案路徑: test/js/test_dashboard_delete_confirm_name.cjs
// 建立時間: 2026-12-12 +08:00；版本: v1.0（Fix 6／審查 r3c L3）
// 目的：刪除研究的確認框寫研究名稱（代碼放括號），不是只有「Z9O0LO」這種代碼；按取消不送出刪除。
// 邊界：合成 DOM／fetch；真的點擊流程由 test/e2e 驗。
// 驗證：node test/js/test_dashboard_delete_confirm_name.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

(async () => {
    const asked = [];
    const sent = [];
    const context = vm.createContext({
        console, URLSearchParams, setTimeout, clearTimeout,
        window: {location: {search: ''}},
        document: {addEventListener() {}, getElementById: () => null, querySelectorAll: () => []},
        RtUI: {confirm: async (message) => { asked.push(message); return false; }, notify() {}},
        fetch: async (url) => { sent.push(url); return {json: async () => ({success: true})}; },
    });
    vm.runInContext(fs.readFileSync('app/static/js/dashboard.js', 'utf8'), context);
    vm.runInContext("allProjectsCache = [{project_id: 'Z9O0LO', name: '鈣鈦礦退火穩定性'}];", context);
    await vm.runInContext("deleteProject(null, 'Z9O0LO')", context);
    assert.equal(asked.length, 1);
    assert.ok(asked[0].includes('鈣鈦礦退火穩定性'), `確認框沒有寫研究名稱：${asked[0]}`);
    assert.ok(asked[0].includes('Z9O0LO'), '代碼仍要在括號裡，同名研究才分得開');
    assert.equal(sent.length, 0, '按取消不能送出刪除');
    console.log('test_dashboard_delete_confirm_name: ok');
})().catch((err) => { console.error(err); process.exit(1); });
