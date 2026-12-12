// Roothinks source maintenance contract
// 檔案路徑: app/static/js/nav_progress.js
// 建立時間: 2026-12-11 +08:00；版本: v1.1（r3a L2：「跳到主要內容」的目標；v1.0 Round 3 U5，benchmark P0「導覽列顯示專案進度」）
// 模組定位: 導覽列五個研究步驟旁的進度點（完成／進行中／可開始／未開始）。
// 主要責任:
//   1. 標出目前所在步驟（aria-current="page"）。
//   2. 有 pid 時讀 /api/project/workflow/<pid>，在每個步驟旁放狀態圖示 + 螢幕閱讀器文字，
//      title 顯示「狀態：說明（下一步）」；全部是 textContent，不插入伺服器字串的 HTML。
// 上下游: _navbar.html 的 [data-rt-nav] / [data-nav-step]；後端 app/core_pro/workflow_status.py。
// 維護邊界: 只是提示，失敗就安靜不顯示（不跳錯誤、不阻擋操作）；不是授權來源。
// 驗證: node --check app/static/js/nav_progress.js；pytest test/e2e（瀏覽器）。
(function () {
    'use strict';
    var STATE = {
        complete: { icon: 'bi-check-circle-fill', cls: 'text-success', word: '完成' },
        working: { icon: 'bi-circle-half', cls: 'text-warning', word: '進行中' },
        ready: { icon: 'bi-play-circle', cls: 'text-info', word: '可開始' },
        blocked: { icon: 'bi-circle', cls: 'text-white-50', word: '等前一步' },
        empty: { icon: 'bi-circle', cls: 'text-white-50', word: '未開始' }
    };
    var PATHS = { paq: /^\/paq/, literature: /^\/literature/, study: /^\/study/, manuscript: /^\/manuscript(?!\/change-impact)/, submit: /^\/submit/ };

    // Round 3 review a L2：「跳到主要內容」的目標。各頁的主要區塊結構不同，
    // 所以取 <main>，沒有就取導覽列後面第一個看得見的區塊，給它 id 與 tabindex=-1 讓焦點進得去。
    function setupSkipLink(nav) {
        var link = document.querySelector('[data-rt-skip]');
        if (!link) return;
        var target = document.getElementById('rt-main') || document.querySelector('main');
        if (!target) {
            var el = nav.nextElementSibling;
            while (el && (el.tagName === 'SCRIPT' || el.tagName === 'STYLE' || el.offsetParent === null)) el = el.nextElementSibling;
            target = el;
        }
        if (!target) { link.remove(); return; }
        if (!target.id) target.id = 'rt-main';
        if (!target.hasAttribute('tabindex')) target.setAttribute('tabindex', '-1');
        link.setAttribute('href', '#' + target.id);
        link.addEventListener('click', function (ev) {
            ev.preventDefault();
            target.focus({ preventScroll: false });
        });
    }

    function init() {
        var nav = document.querySelector('[data-rt-nav]');
        if (!nav) return;
        setupSkipLink(nav);
        var here = window.location.pathname;
        nav.querySelectorAll('[data-nav-step]').forEach(function (a) {
            var re = PATHS[a.dataset.navStep];
            if (re && re.test(here)) {
                a.setAttribute('aria-current', 'page');
                a.classList.remove('btn-outline-light');
                a.classList.add('btn-light');
            }
        });
        var pid = String(nav.dataset.pid || '').trim();
        if (!pid || !/^[A-Za-z0-9_-]{1,64}$/.test(pid)) return;
        fetch('/api/project/workflow/' + encodeURIComponent(pid), { credentials: 'same-origin' })
            .then(function (r) { return r.ok ? r.json() : null; })
            .then(function (data) { if (data && data.success && data.modules) paint(nav, data); })
            .catch(function () { /* 進度只是提示；讀不到就不顯示 */ });
    }

    function paint(nav, data) {
        var doneCount = 0, total = 0;
        nav.querySelectorAll('[data-nav-step]').forEach(function (a) {
            var mod = data.modules[a.dataset.navStep];
            var slot = a.querySelector('.rt-step-state');
            if (!mod || !slot) return;
            var st = STATE[mod.status] || STATE.empty;
            total += 1;
            if (mod.status === 'complete') doneCount += 1;
            slot.textContent = '';
            var i = document.createElement('i');
            i.className = 'bi ' + st.icon + ' ' + st.cls;
            i.setAttribute('aria-hidden', 'true');
            var sr = document.createElement('span');
            sr.className = 'visually-hidden';
            sr.textContent = '（' + st.word + '）';
            slot.appendChild(i);
            slot.appendChild(sr);
            slot.dataset.state = mod.status || 'empty';
            var tip = (a.getAttribute('data-base-title') || a.getAttribute('title') || '');
            a.setAttribute('data-base-title', tip);
            var parts = [tip + '｜' + st.word];
            if (mod.detail) parts.push(String(mod.detail));
            if (mod.next_action && mod.status !== 'complete') parts.push('下一步：' + String(mod.next_action));
            a.setAttribute('title', parts.join('\n'));
        });
        var list = nav.querySelector('.rt-steps');
        if (list && total) list.setAttribute('aria-label', '研究步驟與進度：已完成 ' + doneCount + '/' + total + ' 步');
    }

    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
    else init();
})();
