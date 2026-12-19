// Roothinks source maintenance contract
// 檔案路徑: test/js/test_paq_promote_missing.cjs
// 建立時間: 2026-12-19；版本: v1.0（Fix 8／審查 r3e M1）
// 目的: 轉正確認框要列出還缺什麼（三個軸的名稱、每軸至少一個標籤、還沒儲存的修改），
//       規則與文字和後端 app/core_pro/paq/promote_readiness.py 相同。
// 驗證: node test/js/test_paq_promote_missing.cjs
const assert = require('node:assert/strict');
const { promoteMissingItems } = require('../../app/static/js/paq_project.js');

assert.equal(typeof promoteMissingItems, 'function', 'paq_project.js 沒有匯出 promoteMissingItems');
const empty = promoteMissingItems({axis_labels: {x: '', y: '', z: ''}, axis_tags: {x: [], y: [], z: []}}, false);
assert.deepEqual(empty.map(m => m.text), [
    'X 軸還沒有名稱', 'X 軸還沒有任何分類標籤',
    'Y 軸還沒有名稱', 'Y 軸還沒有任何分類標籤',
    'Z 軸還沒有名稱', 'Z 軸還沒有任何分類標籤',
]);
const full = {axis_labels: {x: '方法', y: '對象', z: '結果'}, axis_tags: {x: ['a'], y: ['b'], z: ['c']}};
assert.deepEqual(promoteMissingItems(full, false), [], '完整的分類軸不該列出任何缺項');
assert.deepEqual(promoteMissingItems({axis_labels: full.axis_labels, axis_tags: {x: ['a'], y: ['  '], z: ['c']}}, false)
    .map(m => m.text), ['Y 軸還沒有任何分類標籤']);
assert.deepEqual(promoteMissingItems(full, true).map(m => m.field), ['unsaved'], '有未儲存修改要先存');
assert.equal(promoteMissingItems(null, false).length, 6, '沒有資料一律當成缺');
console.log('paq promote missing: ok');
