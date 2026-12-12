// 目的（Fix 5／審查 r3b L2）：正式研究（或沒有編輯權）的分類軸重新渲染時，不得長出刪除鈕 × 與「新增項目」；
// 待擬研究照常有。用 vm 沙盒載入真的 app/static/js/paq_interact.js，只假造 DOM。
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm');

function element(id) {
    return {id, innerHTML: '', children: [], className: '', appendChild(child) { this.children.push(child); },
            addEventListener() {}, classList: {add() {}, remove() {}}, style: {}};
}
function run(state) {
    const lists = {'list-x': element('list-x'), 'list-y': element('list-y'), 'list-z': element('list-z')};
    const document = {
        getElementById: id => lists[id] || null,
        createElement: () => element(),
        addEventListener() {}, querySelectorAll: () => [],
    };
    const ctx = vm.createContext({console, document, window: {}, setTimeout, clearTimeout,
        RtUI: {notify() {}}, escapeHtml: s => String(s),
        localTaxonomy: {axis_labels: {}, axis_tags: {x: ['a', 'b'], y: ['c'], z: ['d']}},
        paqProjectState: state});
    vm.runInContext(fs.readFileSync('app/static/js/paq_interact.js', 'utf8'), ctx);
    vm.runInContext('renderTaxonomyUI()', ctx);
    const html = Object.values(lists).map(l => l.children.map(c => c.innerHTML).join('')).join('');
    return {remove: (html.match(/remove-tag-icon/g) || []).length, add: (html.match(/新增項目/g) || []).length};
}

const temp = run({status: 'temp', canEdit: true, hasCube: false});
assert.equal(temp.remove, 4, '待擬研究每個項目都要有刪除鈕');
assert.equal(temp.add, 3, '待擬研究每個軸都要有「新增項目」');
const formal = run({status: 'formal', canEdit: true, hasCube: false});
assert.equal(formal.remove, 0, `正式研究的分類軸重新渲染後長出 ${formal.remove} 個刪除鈕 ×`);
assert.equal(formal.add, 0, '正式研究的分類軸重新渲染後長出「新增項目」');
const viewer = run({status: 'temp', canEdit: false, hasCube: false});
assert.equal(viewer.remove + viewer.add, 0, '沒有編輯權的人看到刪除鈕或「新增項目」');
console.log('paq formal tags fixed: ok');
