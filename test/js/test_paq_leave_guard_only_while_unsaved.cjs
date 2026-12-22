// Roothinks source maintenance contract
// 檔案路徑: test/js/test_paq_leave_guard_only_while_unsaved.cjs
// 建立時間: 2026-12-22；版本: v1.0（證據檢查，docs/commercial-grade/EVIDENCE.md §RT-R3F-H1）
// 目的: PAQ 的離開提醒（beforeunload）只在「有未儲存的分類軸」時掛上，存好後拿掉。
//       MDN 與 Chrome 的 Page Lifecycle 文件都建議這樣做（只在有未儲存的修改時監聽，存好就移除）；
//       Fix 9 原本在頁面載入時就一直掛著監聽、在裡面才判斷。
// 做法: 在 vm 裡真的執行 app/static/js/paq_initial.js，document／window 是假的，記下 addEventListener／removeEventListener。
// 驗證: node test/js/test_paq_leave_guard_only_while_unsaved.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const calls = [];
const window = {
    addEventListener: (type, fn) => calls.push(['add', type, fn]),
    removeEventListener: (type, fn) => calls.push(['remove', type, fn]),
};
const document = {
    addEventListener() {},           // DOMContentLoaded 不觸發：只測 setDirty 本身
    getElementById: () => null,      // 徽章、狀態行、按鈕都不存在時 setDirty 也不能出錯
    querySelector: () => null,
    querySelectorAll: () => [],
};
const context = { window, document, console, location: { search: '', pathname: '/paq' }, URLSearchParams };
vm.runInNewContext(fs.readFileSync('app/static/js/paq_initial.js', 'utf8'), context);
assert.equal(typeof context.setDirty, 'function', 'paq_initial.js 沒有 setDirty');

const leaveCalls = () => calls.filter(c => c[1] === 'beforeunload');
assert.equal(leaveCalls().length, 0, '頁面一載入（還沒有任何修改）就掛了離開提醒');

context.setDirty(true);
const added = leaveCalls().filter(c => c[0] === 'add');
assert.equal(added.length, 1, '手寫了分類軸還沒存，卻沒有掛上離開提醒');
const handler = added[0][2];

// 提醒的寫法照 MDN：preventDefault()，另外設 returnValue 給舊瀏覽器。
let prevented = false;
const event = { preventDefault: () => { prevented = true; }, returnValue: undefined };
handler(event);
assert.ok(prevented, '離開提醒沒有呼叫 preventDefault()');
assert.ok(event.returnValue !== undefined, '離開提醒沒有設定 returnValue（舊瀏覽器需要）');

context.setDirty(false, true);
const removed = leaveCalls().filter(c => c[0] === 'remove');
assert.equal(removed.length, 1, '存好之後沒有拿掉離開提醒');
assert.equal(removed[0][2], handler, '拿掉的不是同一個監聽函式（會留下舊的提醒）');
console.log('paq leave guard only while unsaved: ok');
