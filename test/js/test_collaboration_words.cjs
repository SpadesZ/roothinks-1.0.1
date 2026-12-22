// Roothinks: test/js/test_collaboration_words.cjs（Fix 9／審查 r3f L2）
// 協作頁的邀請卡片不能顯示原始代碼：角色（editor／viewer／coauthor）、事件（created／accepted…）與
// 帶微秒的 ISO 時間（2026-12-19T15:27:04.004928，伺服器存 UTC）都要換成白話（瀏覽器當地時間）。真的執行 collaboration.js，DOM 與 fetch 是假的。
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm');

class Node {
  constructor(tag) { this.tag = tag; this.children = []; this._text = ''; this.value = ''; this.hidden = false; this.disabled = false; this.attrs = {}; }
  get textContent() { return this._text + this.children.map(c => c.textContent).join(' '); }
  set textContent(v) { this._text = String(v); this.children = []; }
  append(...n) { this.children.push(...n); }
  replaceChildren() { this.children = []; this._text = ''; }
  addEventListener() {}
  setAttribute(k, v) { this.attrs[k] = v; }
  add() {}
}
const nodes = {};
const document = {
  getElementById: id => (nodes[id] = nodes[id] || new Node('div')),
  createElement: tag => new Node(tag),
};
const row = {
  id: 1, pid: 'SYNTH-p', invited_email: 'member@example.invalid', kind: 'team', role: 'editor', sections: [],
  status: 'pending', expired: false,
  history: [{ action: 'created', created_at: '2026-12-19T15:27:04.004928', detail: {} },
            { action: 'accepted', created_at: '2026-12-19T15:30:11.120001', detail: {} }],
};
const fetch = async (url) => ({
  ok: true,
  json: async () => url.includes('/profile') ? { profile: { academic_role: 'researcher', affiliation: '' } }
    : url.includes('/project/list') ? { projects: [] } : { invitations: [row] },
});
const context = { document, fetch, location: { href: 'http://127.0.0.1/collaboration' }, URL, Option: function () {}, console };
vm.runInNewContext(fs.readFileSync('app/static/js/collaboration.js', 'utf8'), context);
setImmediate(() => setImmediate(() => setImmediate(() => {
  const text = nodes['invitation-inbox'].textContent;
  assert.ok(text.includes('member@example.invalid'), `收件匣沒有畫出邀請：${text}`);
  for (const raw of ['editor', 'created', 'accepted', 'T15:27', '.004928']) {
    assert.ok(!text.includes(raw), `邀請卡片顯示原始代碼 ${raw}：${text}`);
  }
  assert.ok(text.includes('編輯者') && text.includes('建立') && /2026\D12\D19/.test(text), `沒有白話的角色／事件／時間：${text}`);
  console.log('collaboration cards: roles, events and times are in plain words');
})));
