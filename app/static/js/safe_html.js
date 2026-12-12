// Roothinks source maintenance contract
// 檔案路徑: app/static/js/safe_html.js
// 建立時間: 2026-12-12 +08:00；版本: v1.1（v1.1 沒有網址的圖片拿掉、沒有 alt 的圖片給空 alt（axe image-alt）；v1.0 Round 3 F7／審查 r3a H1：Manuscript 儲存型 XSS）
// 模組定位: 全站共用的「不可信文字／不可信 HTML」輸出工具（window.RtSafeHtml）。
// 主要責任:
//   1. appendText(el, text)：把純文字放進元素，換行變成 <br>，其他一律是文字節點（不解析 HTML）。
//      AI 起草對話的使用者訊息、模型回覆、草稿卡都走這裡：模型輸出是 Markdown 純文字，不需要也不准當 HTML。
//   2. sanitize(html)：章節編輯（2B）與全文（2C）本來就存 HTML（粗體、表格、圖片），而且同一研究的成員
//      都會載入彼此存的內容；所以在放進畫面之前，用允許清單過濾：
//      - 先放進 <template>（惰性文件：<img onerror>、<script> 在這裡不會執行、圖片不會載入）再逐一檢查節點；
//      - script／style／iframe／object／embed／form／svg／math 等整段丟掉；不在允許清單的標籤只留內文；
//      - 屬性只留允許清單（class、title、alt、data-*、表格的 colspan／rowspan、a 的 href、img 的 src 等），
//        所有 on* 事件屬性、javascript:／vbscript: 網址、含 url( 或 expression( 的 style 都拿掉。
// 上下游: manuscript_workspace.html 在 manuscript_*.js 之前載入本檔；manuscript_soed.js／manuscript_wsui.js 呼叫。
// 維護邊界: 不依賴任何外部套件；不得放寬成「預設允許」。新增允許的標籤或屬性時，要在 test/js/test_safe_html.cjs
//   與 test/e2e/test_e2e_manuscript.py 補案例。
// 驗證: node --check app/static/js/safe_html.js；node test/js/test_manuscript_chat_escaping.cjs；pytest test/e2e/test_e2e_manuscript.py
(function (root) {
    'use strict';

    var DROP_WITH_CONTENT = {
        SCRIPT: 1, STYLE: 1, IFRAME: 1, FRAME: 1, FRAMESET: 1, OBJECT: 1, EMBED: 1, APPLET: 1, LINK: 1, META: 1,
        BASE: 1, FORM: 1, INPUT: 1, TEXTAREA: 1, SELECT: 1, OPTION: 1, BUTTON: 1, SVG: 1, MATH: 1, NOSCRIPT: 1,
        TEMPLATE: 1, AUDIO: 1, VIDEO: 1, SOURCE: 1, TRACK: 1, PORTAL: 1, TITLE: 1, XMP: 1, PLAINTEXT: 1, NOEMBED: 1,
        NOFRAMES: 1
    };
    var ALLOWED_TAGS = {
        P: 1, BR: 1, DIV: 1, SPAN: 1, B: 1, STRONG: 1, I: 1, EM: 1, U: 1, S: 1, SUB: 1, SUP: 1, SMALL: 1, MARK: 1,
        H1: 1, H2: 1, H3: 1, H4: 1, H5: 1, H6: 1, UL: 1, OL: 1, LI: 1, BLOCKQUOTE: 1, PRE: 1, CODE: 1, HR: 1,
        TABLE: 1, THEAD: 1, TBODY: 1, TFOOT: 1, TR: 1, TH: 1, TD: 1, CAPTION: 1, COLGROUP: 1, COL: 1,
        IMG: 1, FIGURE: 1, FIGCAPTION: 1, A: 1, CITE: 1, ABBR: 1, Q: 1, DEL: 1, INS: 1, SECTION: 1, ARTICLE: 1,
        DL: 1, DT: 1, DD: 1, FONT: 1
    };
    var GLOBAL_ATTRS = {'class': 1, title: 1, lang: 1, dir: 1, style: 1, role: 1, 'aria-label': 1, 'aria-hidden': 1};
    var TAG_ATTRS = {
        A: {href: 1, target: 1, rel: 1},
        IMG: {src: 1, alt: 1, width: 1, height: 1},
        TD: {colspan: 1, rowspan: 1, align: 1}, TH: {colspan: 1, rowspan: 1, align: 1, scope: 1},
        COL: {span: 1}, COLGROUP: {span: 1}, OL: {start: 1, type: 1}, FONT: {color: 1, size: 1}
    };
    var SAFE_HREF = /^(?:https?:|mailto:|#|\/(?!\/)|\.{0,2}\/|[^:/?#]*(?:[/?#]|$))/i;
    var SAFE_IMG = /^(?:https?:|\/(?!\/)|\.{0,2}\/|data:image\/(?:png|jpe?g|gif|webp|bmp|svg\+xml)[;,]|blob:)/i;

    function _url(value) {
        // 瀏覽器解析網址前會去掉控制字元與空白（"java\tscript:" 仍是 javascript:）；比對前照做。
        return String(value || '').replace(/[\u0000- \u007f-\u009f]/g, '');
    }

    function _cleanAttrs(el) {
        var tag = el.tagName;
        var allowed = TAG_ATTRS[tag] || {};
        Array.prototype.slice.call(el.attributes).forEach(function (attr) {
            var name = attr.name.toLowerCase();
            var keep = GLOBAL_ATTRS[name] || allowed[name] || /^data-[a-z0-9_.-]+$/.test(name);
            if (!keep || name.indexOf('on') === 0) { el.removeAttribute(attr.name); return; }
            var v = attr.value;
            if (name === 'href' && !SAFE_HREF.test(_url(v))) { el.removeAttribute(attr.name); return; }
            if (name === 'src' && !SAFE_IMG.test(_url(v))) { el.removeAttribute(attr.name); return; }
            if (name === 'style' && /url\s*\(|expression\s*\(|javascript:|behavior\s*:|-moz-binding/i.test(v)) {
                el.removeAttribute(attr.name); return;
            }
            if (name === 'target') el.setAttribute('rel', 'noopener noreferrer');
        });
    }

    function _walk(parent) {
        var child = parent.firstChild;
        while (child) {
            var next = child.nextSibling;
            if (child.nodeType === 1) {
                var tag = String(child.tagName || '').toUpperCase();
                if (DROP_WITH_CONTENT[tag] || child.namespaceURI && child.namespaceURI !== 'http://www.w3.org/1999/xhtml') {
                    parent.removeChild(child);
                } else if (!ALLOWED_TAGS[tag]) {
                    _walk(child);
                    while (child.firstChild) parent.insertBefore(child.firstChild, child);
                    parent.removeChild(child);
                } else {
                    _cleanAttrs(child);
                    if (tag === 'IMG' && !child.getAttribute('src')) {
                        parent.removeChild(child);   // 網址被拿掉（或本來就沒有）的圖片什麼都顯示不了，只會留下沒有說明的空框
                    } else {
                        // 沒有替代文字的圖片：報讀軟體會唸出檔名或網址。給空的 alt（當成裝飾圖），
                        // 有說明的圖片（插入素材時用圖說當 alt）不受影響。
                        if (tag === 'IMG' && !child.hasAttribute('alt')) child.setAttribute('alt', '');
                        _walk(child);
                    }
                }
            } else if (child.nodeType !== 3) {
                parent.removeChild(child);  // 註解、處理指令等一律不留
            }
            child = next;
        }
    }

    function sanitize(html) {
        if (html == null) return '';
        var tpl = document.createElement('template');
        tpl.innerHTML = String(html);
        _walk(tpl.content);
        return tpl.innerHTML;
    }

    function appendText(el, text) {
        var lines = String(text == null ? '' : text).split('\n');
        lines.forEach(function (line, i) {
            if (i) el.appendChild(document.createElement('br'));
            el.appendChild(document.createTextNode(line));
        });
        return el;
    }

    function escapeHtml(text) {
        return String(text == null ? '' : text)
            .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
    }

    root.RtSafeHtml = {sanitize: sanitize, appendText: appendText, escapeHtml: escapeHtml};
})(typeof window !== 'undefined' ? window : this);
