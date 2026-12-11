// Roothinks source maintenance contract
// 檔案路徑: app/static/js/submit_checklist.js
// 建立時間: 2026-12-11 +08:00；版本: v1.0（Round 3）
// 模組定位: 投稿前檢查頁的清單。讀 /api/project/workflow/<pid>，每一步顯示完成與否、目前狀況與「去完成」連結。
// 維護邊界: 伺服器字串一律 textContent；連結只用同站相對路徑（workflow_status.py 產生的 href）。
// 驗證: node --check app/static/js/submit_checklist.js；pytest test/e2e（瀏覽器）。
(function () {
    'use strict';
    var ITEMS = [
        { key: 'paq', text: '研究題目與三個分類軸已定案', ok: function (m) { return m.status === 'complete'; } },
        { key: 'literature', text: '已篩選文獻，並有納入的文獻', ok: function (m) { return /納入 [1-9]/.test(m.detail || '') || m.status === 'complete'; } },
        { key: 'study', text: '有文獻比較表或研讀筆記', ok: function (m) { return m.status === 'complete' || m.status === 'working'; } },
        { key: 'manuscript', text: '撰寫頁已保存章節或全文草稿', ok: function (m) { return m.status === 'complete' || m.status === 'working'; } }
    ];

    function safeHref(href) {
        var h = String(href || '');
        return /^\/(?!\/)/.test(h) ? h : '/';
    }

    function row(item, mod) {
        var ok = item.ok(mod);
        var li = document.createElement('li');
        li.className = 'd-flex gap-2 align-items-start py-2 border-bottom';
        li.dataset.check = item.key;
        li.dataset.done = ok ? '1' : '0';
        var icon = document.createElement('i');
        icon.className = 'bi mt-1 ' + (ok ? 'bi-check-circle-fill text-success' : 'bi-circle text-secondary');
        icon.setAttribute('aria-hidden', 'true');
        var body = document.createElement('div');
        body.className = 'flex-grow-1';
        var title = document.createElement('div');
        title.className = 'fw-semibold small';
        title.textContent = item.text + (ok ? '（已完成）' : '（尚未完成）');
        var detail = document.createElement('div');
        detail.className = 'text-muted small';
        detail.textContent = mod.detail || '';
        body.appendChild(title);
        body.appendChild(detail);
        li.appendChild(icon);
        li.appendChild(body);
        if (!ok) {
            var a = document.createElement('a');
            a.className = 'btn btn-outline-primary btn-sm text-nowrap';
            a.href = safeHref(mod.href);
            a.textContent = mod.next_action || '去完成';
            li.appendChild(a);
        }
        return { li: li, ok: ok };
    }

    function render(list, data) {
        list.textContent = '';
        var done = 0;
        ITEMS.forEach(function (item) {
            var r = row(item, (data.modules || {})[item.key] || {});
            if (r.ok) done += 1;
            list.appendChild(r.li);
        });
        var summary = document.getElementById('submit-checklist-summary');
        if (summary) summary.textContent = '已完成 ' + done + '/' + ITEMS.length + ' 項';
    }

    function fail(list) {
        list.textContent = '';
        var li = document.createElement('li');
        li.className = 'text-danger small';
        li.textContent = '讀不到這個研究的進度。請確認你有這個研究的權限，或重新整理頁面再試。';
        list.appendChild(li);
        var summary = document.getElementById('submit-checklist-summary');
        if (summary) summary.textContent = '';
    }

    function init() {
        var list = document.getElementById('submit-checklist');
        if (!list) return;
        var pid = String(list.dataset.pid || '');
        fetch('/api/project/workflow/' + encodeURIComponent(pid), { credentials: 'same-origin' })
            .then(function (r) { return r.ok ? r.json() : null; })
            .then(function (data) { if (data && data.success) render(list, data); else fail(list); })
            .catch(function () { fail(list); });
    }

    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
    else init();
})();
