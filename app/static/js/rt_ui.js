// Roothinks source maintenance contract
// 檔案路徑: app/static/js/rt_ui.js
// 建立時間: 2026-12-11 +08:00；版本: v1.5（Fix 7 r3d H1／M1：RtUI.choose 多選一對話框，例如「先放進全文再匯出／照目前全文匯出／取消」；r3d L3：對話框與 Bootstrap modal 關閉後焦點回到觸發的按鈕（WebKit 用滑鼠按按鈕不會給焦點，所以另記最後按到的元素）；v1.4 Fix 6 r3c L4：頁面可用 <body data-rt-notice-placement="bottom-start"> 讓提示預設出現在左下角，不蓋住頁首的「目前研究」；手機寬度左下角提示讓出右下角浮動鈕；v1.3 r3b L10：同一區最多 3 條提示，舊的先移掉；v1.2 r3a L3：notify 可選 placement:'bottom-start'，不蓋住右上角的操作按鈕；v1.1 載入時即注入樣式）
// 模組定位: 全站共用的非阻塞提示、確認對話框與長任務進度面板（window.RtUI）。
// 主要責任:
//   1. RtUI.notify(message, level, opts)：取代 alert()。浮動提示條（沿用 manuscript_wsui.js 的
//      showNotice 形式）：成功／資訊 6 秒後淡出，錯誤／警告留著等使用者關閉；可帶「復原」等動作按鈕。
//      level 沒給時由文字推斷（失敗／錯誤 → danger，請先／尚未 → warning，成功／完成／已… → success）。
//   2. RtUI.confirm(message, opts) → Promise<boolean>：取代 confirm()。可存取的對話框
//      （role=alertdialog、aria-modal、焦點鎖在框內、Esc＝取消、關閉後焦點回到原按鈕）；
//      opts.danger 時確認鈕為紅色，opts.confirmLabel 寫出動作（例如「刪除」）。
//      RtUI.prompt(message, opts) → Promise<string|null>：取代 prompt()；同一個對話框加一個有 label 的輸入框，
//      Enter＝確定、Esc＝取消（回傳 null）。
//      RtUI.choose(message, {choices:[{value,label,primary,danger}], defaultValue}) → Promise<value|null>：
//      同一個對話框，多個寫出動作的按鈕（data-rt-choice＝value）＋「取消」（回傳 null）；焦點預設在 defaultValue。
//   2b. 沒設定 AI 模型（LLM_NOT_BOUND／SECRET_CONFIG_ERROR／伺服器的「還沒有設定模型」）：notify 收到這類訊息時，
//      整段換成看得懂、不叫人重試的說明；頁面有 <meta name="rt-can-setup" content="1">（系統管理者）時加「前往模型設定」。
//      RtUI.isLlmNotConfigured(text)、RtUI.llmNotConfiguredText() 給不經 notify 的地方（對話紀錄、矩陣）用。
//   3. RtUI.progress(opts)：長任務進度面板（步驟名稱、第 n/N、已用時間、取消按鈕）。
//   4. RtUI.emptyState(opts)：空狀態（說明這裡會出現什麼 + 一個下一步按鈕）。
//   5. 焦點歸還（r3d L3）：任何 Bootstrap modal（包括用 JS new bootstrap.Modal().show() 開的）關閉後，
//      焦點回到開它的按鈕；RtUI.returnFocusTarget() 給需要自己歸還焦點的程式用。
// 上下游: 每個頁面在 _header.html／manuscript_workspace.html 載入本檔；各模組 JS 呼叫 window.RtUI。
// 維護邊界:
//   - 訊息一律用 textContent（訊息常含伺服器回來的檔名、標題、錯誤內容）；不接受 HTML。
//   - 不得再在 app/static/js 或模板裡使用原生 alert()／confirm()／prompt()：它們會凍住整個頁面
//     （NOTE-035），test/unit/test_frontend_no_blocking_dialogs.py 會擋。
// 驗證: node --check app/static/js/rt_ui.js；pytest test/unit/test_frontend_no_blocking_dialogs.py；
//       pytest test/e2e/test_rt_ui_e2e.py（真瀏覽器：焦點、Esc、復原）
(function () {
    'use strict';
    if (window.RtUI) return;

    var STYLE_ID = 'rt-ui-style';
    function ensureStyle() {
        if (document.getElementById(STYLE_ID)) return;
        var s = document.createElement('style');
        s.id = STYLE_ID;
        s.textContent = [
            '#rt-notice-host{position:fixed;top:64px;right:16px;z-index:2000;max-width:min(420px,calc(100vw - 32px));',
            'display:flex;flex-direction:column;gap:8px;pointer-events:none}',
            '#rt-notice-host>.alert,#rt-notice-host-bottom>.alert{pointer-events:auto;white-space:pre-line;word-break:break-word}',
            // Round 3 review a L3：工作區右上角放著操作按鈕的頁面（文獻庫的匯出／批次）用左下角的提示區。
            '#rt-notice-host-bottom{position:fixed;bottom:16px;left:16px;z-index:2000;max-width:min(420px,calc(100vw - 32px));',
            'display:flex;flex-direction:column-reverse;gap:8px;pointer-events:none}',
            // Fix 6（r3c L4）：手機寬度時左下角提示不伸到右下角的浮動按鈕（44px＋邊距）底下。
            '@media (max-width:575.98px){#rt-notice-host-bottom{max-width:calc(100vw - 88px)}}',
            '.rt-notice-actions{display:flex;gap:6px;margin-top:6px}',
            '.rt-dialog-backdrop{position:fixed;inset:0;background:rgba(16,24,40,.45);z-index:2100;display:flex;',
            'align-items:center;justify-content:center;padding:16px}',
            '.rt-dialog{background:#fff;border-radius:10px;box-shadow:0 10px 30px rgba(0,0,0,.25);max-width:480px;width:100%;',
            'padding:20px 20px 16px;color:#1d2939}',
            '.rt-dialog h2{font-size:1.05rem;font-weight:700;margin:0 0 8px}',
            '.rt-dialog p{margin:0 0 16px;white-space:pre-line;word-break:break-word}',
            '.rt-dialog .rt-dialog-actions{display:flex;justify-content:flex-end;gap:8px;flex-wrap:wrap}',
            '.rt-progress{border:1px solid #d0d5dd;border-radius:8px;background:#fff;padding:10px 12px;margin:8px 0}',
            '.rt-progress .rt-progress-head{display:flex;align-items:center;gap:8px;justify-content:space-between;flex-wrap:wrap}',
            '.rt-progress .rt-progress-step{font-weight:600;font-size:.9rem}',
            '.rt-progress .rt-progress-meta{color:#475467;font-size:.8rem}',
            '.rt-empty{border:1px dashed #c8d0dc;border-radius:10px;padding:24px 16px;text-align:center;color:#475467;background:#fcfcfd}',
            '.rt-empty h3{font-size:1rem;font-weight:700;color:#1d2939;margin:0 0 6px}',
            '.rt-empty p{margin:0 0 12px;font-size:.9rem}',
            ':focus-visible{outline:3px solid #2e6bd9;outline-offset:2px}'
        ].join('');
        document.head.appendChild(s);
    }

    function host(placement) {
        // Fix 6（r3c L4）：沒指定位置時用頁面的預設（文獻頁頁首右側是「目前研究」，提示改到左下角）。
        placement = placement || (document.body && document.body.getAttribute('data-rt-notice-placement')) || '';
        var id = placement === 'bottom-start' ? 'rt-notice-host-bottom' : 'rt-notice-host';
        var h = document.getElementById(id);
        if (!h) {
            h = document.createElement('div');
            h.id = id;
            h.setAttribute('aria-live', 'polite');
            h.setAttribute('aria-relevant', 'additions');
            document.body.appendChild(h);
        }
        return h;
    }

    var DANGER = /(失敗|錯誤|無法|不能|拒絕|逾時|error|failed|fail|denied|invalid|❌)/i;
    var WARNING = /(請先|尚未|沒有|未選|不支援|請選|請輸入|⚠|warning|please|cannot be empty|define)/i;
    var SUCCESS = /(成功|完成|已儲存|已刪除|已送出|已啟動|已清除|已切換|已加入|已更新|已複製|已就緒|✅|saved|success)/i;

    function inferLevel(text) {
        if (DANGER.test(text)) return 'danger';
        if (WARNING.test(text)) return 'warning';
        if (SUCCESS.test(text)) return 'success';
        return 'info';
    }

    var MAX_NOTICES = 3;

    // Fix 7（審查 r3d M2）：沒設定模型是設定問題，重試不會成功；和 app/errors.py 的 LLM_NOT_CONFIGURED_MESSAGE 同義。
    var LLM_NOT_CONFIGURED = /LLM_NOT_BOUND|SECRET_CONFIG_ERROR|has no LLM binding|還沒有設定模型/;
    function canSetup() {
        var m = document.querySelector('meta[name="rt-can-setup"]');
        return !!(m && m.getAttribute('content') === '1');
    }
    function isLlmNotConfigured(text) { return LLM_NOT_CONFIGURED.test(String(text == null ? '' : text)); }
    function llmNotConfiguredText() {
        return '這個 AI 功能還沒有設定模型，所以現在不能用；重試也不會成功。'
            + (canSetup() ? '請到「模型設定」替它選一個模型。' : '請系統管理者到「模型設定」替它選一個模型。');
    }

    function notify(message, level, opts) {
        var text = String(message == null ? '' : message).trim();
        if (!text) return null;
        if (typeof level === 'object' && level) { opts = level; level = null; }
        opts = opts || {};
        if (isLlmNotConfigured(text)) {
            text = llmNotConfiguredText();
            level = 'danger';
            opts = Object.assign({}, opts);
            delete opts.action;
            if (canSetup()) opts.action = { label: '前往模型設定', onClick: function () { window.location.href = '/setup'; } };
        }
        level = level || opts.level || inferLevel(text);
        ensureStyle();
        var cls = ({ success: 'alert-success', warning: 'alert-warning', danger: 'alert-danger' })[level] || 'alert-info';
        var bar = document.createElement('div');
        bar.className = 'alert ' + cls + ' shadow-sm py-2 px-3 mb-0 small position-relative';
        // 錯誤用 role=alert（螢幕閱讀器立即唸出），其他用 status。
        bar.setAttribute('role', level === 'danger' ? 'alert' : 'status');
        bar.setAttribute('data-rt-notice', level);
        var body = document.createElement('div');
        body.className = 'pe-4';
        body.textContent = text;
        bar.appendChild(body);
        if (opts.action && opts.action.label && typeof opts.action.onClick === 'function') {
            var acts = document.createElement('div');
            acts.className = 'rt-notice-actions';
            var b = document.createElement('button');
            b.type = 'button';
            b.className = 'btn btn-sm btn-outline-dark py-0';
            b.textContent = opts.action.label;
            b.addEventListener('click', function () { bar.remove(); opts.action.onClick(); });
            acts.appendChild(b);
            bar.appendChild(acts);
        }
        var close = document.createElement('button');
        close.type = 'button';
        close.className = 'btn-close';
        close.setAttribute('aria-label', '關閉提示');
        close.style.cssText = 'position:absolute;top:6px;right:8px;font-size:0.7rem;';
        close.addEventListener('click', function () { bar.remove(); });
        bar.appendChild(close);
        var h = host(opts.placement);
        h.appendChild(bar);
        // R3b L10：提示條不能一直疊下去蓋住頁面上的按鈕；同一區最多留 MAX_NOTICES 條，先移掉最舊的。
        while (h.children.length > MAX_NOTICES) h.removeChild(h.children[0]);
        var ttl = opts.timeout != null ? opts.timeout : ((level === 'success' || level === 'info') ? 6000 : 0);
        if (opts.action && ttl) ttl = Math.max(ttl, 10000);
        if (ttl) setTimeout(function () { bar.remove(); }, ttl);
        return bar;
    }

    var FOCUSABLE = 'button,[href],input,select,textarea,[tabindex]:not([tabindex="-1"])';

    // r3d L3：關閉對話框後要把焦點還給「開它的那顆按鈕」。document.activeElement 不一定是它：
    // WebKit（Safari）用滑鼠按按鈕時不會把焦點放到按鈕上，activeElement 仍是 body。所以另記最後一次按到的可聚焦元素。
    var lastPressed = null;
    var canListen = typeof document.addEventListener === 'function';  // 單元測試的假 DOM 沒有事件
    if (canListen) document.addEventListener('pointerdown', function (ev) {
        var t = ev.target && ev.target.closest ? ev.target.closest(FOCUSABLE) : null;
        if (t) lastPressed = t;
    }, true);
    function returnFocusTarget() {
        var a = document.activeElement;
        if (a && a !== document.body && a !== document.documentElement) return a;
        return (lastPressed && lastPressed.isConnected) ? lastPressed : null;
    }
    // Bootstrap 只替 data-bs-toggle 開的 modal 歸還焦點；JS 開的（例如 PAQ 的「轉成正式研究」）關掉後焦點掉到 body。
    if (canListen) document.addEventListener('show.bs.modal', function (ev) {
        var m = ev.target;
        if (m && !m.__rtReturnFocus) m.__rtReturnFocus = ev.relatedTarget || returnFocusTarget();
    });
    if (canListen) document.addEventListener('hidden.bs.modal', function (ev) {
        var m = ev.target, t = m && m.__rtReturnFocus;
        if (m) m.__rtReturnFocus = null;
        if (!t || !t.isConnected || typeof t.focus !== 'function') return;
        var a = document.activeElement;
        if (!a || a === document.body || a === document.documentElement || m.contains(a)) {
            try { t.focus(); } catch (e) { /* 元素可能已隱藏 */ }
        }
    });

    function confirmDialog(message, opts) {
        opts = opts || {};
        ensureStyle();
        return new Promise(function (resolve) {
            var previous = returnFocusTarget();
            var back = document.createElement('div');
            back.className = 'rt-dialog-backdrop';
            var box = document.createElement('div');
            box.className = 'rt-dialog';
            box.setAttribute('role', 'alertdialog');
            box.setAttribute('aria-modal', 'true');
            var id = 'rt-dialog-' + Math.random().toString(36).slice(2, 8);
            box.setAttribute('aria-labelledby', id + '-t');
            box.setAttribute('aria-describedby', id + '-d');
            var h = document.createElement('h2');
            h.id = id + '-t';
            h.textContent = opts.title || (opts.danger ? '確定要繼續嗎？' : '請確認');
            var p = document.createElement('p');
            p.id = id + '-d';
            p.textContent = String(message == null ? '' : message);
            var input = null;
            if (opts.input) {
                input = document.createElement('input');
                input.type = 'text';
                input.className = 'form-control mb-3';
                input.id = id + '-i';
                input.value = opts.defaultValue == null ? '' : String(opts.defaultValue);
                input.setAttribute('aria-labelledby', id + '-d');
                input.addEventListener('keydown', function (ev) {
                    if (ev.key === 'Enter') { ev.preventDefault(); done(input.value); }
                });
            }
            var acts = document.createElement('div');
            acts.className = 'rt-dialog-actions';
            var cancel = document.createElement('button');
            cancel.type = 'button';
            cancel.className = 'btn btn-outline-secondary';
            cancel.textContent = opts.cancelLabel || '取消';
            cancel.setAttribute('data-rt-dialog', 'cancel');
            acts.appendChild(cancel);
            var ok = null, choiceButtons = [];
            if (Array.isArray(opts.choices) && opts.choices.length) {
                opts.choices.forEach(function (c) {
                    var b = document.createElement('button');
                    b.type = 'button';
                    b.className = 'btn ' + (c.danger ? 'btn-outline-danger' : (c.primary ? 'btn-primary' : 'btn-outline-primary'));
                    b.textContent = c.label;
                    b.setAttribute('data-rt-choice', String(c.value));
                    b.addEventListener('click', function () { done(c.value); });
                    acts.appendChild(b);
                    choiceButtons.push({ value: c.value, el: b });
                });
            } else {
                ok = document.createElement('button');
                ok.type = 'button';
                ok.className = 'btn ' + (opts.danger ? 'btn-danger' : 'btn-primary');
                ok.textContent = opts.confirmLabel || '確定';
                ok.setAttribute('data-rt-dialog', 'confirm');
                acts.appendChild(ok);
            }
            box.appendChild(h);
            box.appendChild(p);
            if (input) box.appendChild(input);
            box.appendChild(acts);
            back.appendChild(box);
            document.body.appendChild(back);

            function done(value) {
                document.removeEventListener('keydown', onKey, true);
                back.remove();
                if (previous && typeof previous.focus === 'function') {
                    try { previous.focus(); } catch (e) { /* 元素可能已不在頁面上 */ }
                }
                resolve(value);
            }
            function onKey(ev) {
                if (ev.key === 'Escape') { ev.preventDefault(); ev.stopPropagation(); done((input || choiceButtons.length) ? null : false); return; }
                if (ev.key === 'Tab') {
                    var items = Array.prototype.slice.call(box.querySelectorAll(FOCUSABLE));
                    if (!items.length) return;
                    var first = items[0], last = items[items.length - 1];
                    if (ev.shiftKey && document.activeElement === first) { ev.preventDefault(); last.focus(); }
                    else if (!ev.shiftKey && document.activeElement === last) { ev.preventDefault(); first.focus(); }
                }
            }
            document.addEventListener('keydown', onKey, true);
            var dismissed = (input || choiceButtons.length) ? null : false;
            cancel.addEventListener('click', function () { done(dismissed); });
            if (ok) ok.addEventListener('click', function () { done(input ? input.value : true); });
            back.addEventListener('mousedown', function (ev) { if (ev.target === back) done(dismissed); });
            // 危險動作預設把焦點放在「取消」，避免一個 Enter 就刪掉東西；多選一時放在 defaultValue（呼叫端選不會丟資料的那一個）。
            if (input) { input.focus(); input.select(); }
            else if (choiceButtons.length) {
                var pick = choiceButtons.filter(function (c) { return c.value === opts.defaultValue; })[0];
                (pick ? pick.el : cancel).focus();
            } else { (opts.danger ? cancel : ok).focus(); }
        });
    }

    function fmtElapsed(ms) {
        var s = Math.max(0, Math.round(ms / 1000));
        return s < 60 ? s + ' 秒' : Math.floor(s / 60) + ' 分 ' + (s % 60) + ' 秒';
    }

    // 長任務進度面板。container：要放面板的元素；onCancel：按「取消」時呼叫（可回傳 Promise）。
    function progress(opts) {
        opts = opts || {};
        ensureStyle();
        var el = document.createElement('div');
        el.className = 'rt-progress';
        el.setAttribute('role', 'status');
        el.setAttribute('aria-live', 'polite');
        el.setAttribute('data-rt-progress', '');
        var head = document.createElement('div');
        head.className = 'rt-progress-head';
        var step = document.createElement('span');
        step.className = 'rt-progress-step';
        var spin = document.createElement('span');
        spin.className = 'spinner-border spinner-border-sm me-2';
        spin.setAttribute('aria-hidden', 'true');
        var stepText = document.createElement('span');
        step.appendChild(spin);
        step.appendChild(stepText);
        var right = document.createElement('span');
        right.className = 'd-flex align-items-center gap-2';
        var meta = document.createElement('span');
        meta.className = 'rt-progress-meta';
        right.appendChild(meta);
        var cancelBtn = null;
        if (typeof opts.onCancel === 'function') {
            cancelBtn = document.createElement('button');
            cancelBtn.type = 'button';
            cancelBtn.className = 'btn btn-sm btn-outline-danger';
            cancelBtn.textContent = opts.cancelLabel || '取消';
            cancelBtn.setAttribute('data-rt-progress-cancel', '');
            cancelBtn.addEventListener('click', function () {
                cancelBtn.disabled = true;
                cancelBtn.textContent = '取消中…';
                Promise.resolve(opts.onCancel()).catch(function () { /* 由呼叫端處理 */ });
            });
            right.appendChild(cancelBtn);
        }
        head.appendChild(step);
        head.appendChild(right);
        el.appendChild(head);
        var bar = document.createElement('div');
        bar.className = 'progress mt-2';
        bar.style.height = '6px';
        var fill = document.createElement('div');
        fill.className = 'progress-bar progress-bar-striped progress-bar-animated';
        fill.style.width = '100%';
        bar.appendChild(fill);
        el.appendChild(bar);
        var started = Date.now();
        var state = { done: null, total: null, label: opts.label || '處理中' };
        function render() {
            stepText.textContent = state.label;
            var parts = [];
            if (state.total) parts.push('第 ' + Math.min(state.done || 0, state.total) + ' / ' + state.total);
            parts.push('已經過 ' + fmtElapsed(Date.now() - started));
            meta.textContent = parts.join(' · ');
            if (state.total) {
                fill.classList.remove('progress-bar-animated', 'progress-bar-striped');
                fill.style.width = Math.round(100 * (state.done || 0) / state.total) + '%';
                bar.setAttribute('role', 'progressbar');
                bar.setAttribute('aria-valuemin', '0');
                bar.setAttribute('aria-valuemax', String(state.total));
                bar.setAttribute('aria-valuenow', String(state.done || 0));
                bar.setAttribute('aria-label', state.label);
            }
        }
        render();
        var timer = setInterval(render, 1000);
        if (opts.container) {
            if (opts.replace) opts.container.innerHTML = '';
            opts.container.appendChild(el);
        }
        return {
            element: el,
            update: function (u) {
                u = u || {};
                if (u.label != null) state.label = String(u.label);
                if (u.done != null) state.done = Number(u.done);
                if (u.total != null) state.total = Number(u.total);
                render();
            },
            close: function () { clearInterval(timer); el.remove(); }
        };
    }

    // 空狀態：title（什麼是空的）、text（怎麼填滿）、action {label, href | onClick}
    function emptyState(opts) {
        opts = opts || {};
        ensureStyle();
        var box = document.createElement('div');
        box.className = 'rt-empty';
        box.setAttribute('data-rt-empty', '');
        var h = document.createElement('h3');
        h.textContent = opts.title || '這裡還沒有內容';
        box.appendChild(h);
        if (opts.text) {
            var p = document.createElement('p');
            p.textContent = opts.text;
            box.appendChild(p);
        }
        if (opts.action && opts.action.label) {
            var a;
            if (opts.action.href) {
                a = document.createElement('a');
                a.href = opts.action.href;
            } else {
                a = document.createElement('button');
                a.type = 'button';
                if (typeof opts.action.onClick === 'function') a.addEventListener('click', opts.action.onClick);
            }
            a.className = 'btn btn-primary btn-sm';
            a.textContent = opts.action.label;
            box.appendChild(a);
        }
        return box;
    }

    window.RtUI = {
        notify: notify,
        confirm: confirmDialog,
        prompt: function (message, opts) {
            opts = Object.assign({}, opts || {}, { input: true });
            if (!opts.title) opts.title = '請輸入';
            return confirmDialog(message, opts);
        },
        choose: function (message, opts) {
            opts = Object.assign({}, opts || {});
            if (!opts.title) opts.title = '請選擇';
            return confirmDialog(message, opts);
        },
        progress: progress,
        emptyState: emptyState,
        isLlmNotConfigured: isLlmNotConfigured,
        canSetup: canSetup,
        returnFocusTarget: returnFocusTarget,
        llmNotConfiguredText: llmNotConfiguredText,
        _inferLevel: inferLevel
    };
    // 模板裡直接寫的 .rt-empty／:focus-visible 也要有樣式，所以載入時就注入一次。
    if (document.head) ensureStyle();
    else document.addEventListener('DOMContentLoaded', ensureStyle);
})();
