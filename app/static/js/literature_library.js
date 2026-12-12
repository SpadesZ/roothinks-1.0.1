// Roothinks source maintenance contract
// 檔案路徑: app/static/js/literature_library.js
// 模組定位: 瀏覽器互動層；把頁面元件、目前 PID 與後端 API/Socket 狀態同步。
// 主要責任: 管理 Literature library 篩選、screening 狀態、資源清單與安全 DOM 更新。
// 上下游: Jinja template 建立 DOM 與初始 PID；本檔呼叫 /api、Socket.IO 或鄰接前端 controller 後更新可見狀態。
// 維護邊界: 前端狀態不是授權來源；外部文字必須 escape/sanitize，非同步回應須核對目前 PID/使用者後才能套用。
// 驗證: node --check app/static/js/literature_library.js
//路徑(./app/static/js/literature_library.js) #版本 v1.2（Fix 6／r3c M2：未解析的 PDF 寫「已上傳，待解析」，全文與去研讀只在解析完成後出現；v1.1 r3a L3：篩選提示放左下角） #更版時間 20261212
// v1.0（Round 3 benchmark P0「快速篩選」）：每列一鍵「納入／排除／待篩選」、鍵盤模式
//   （↑↓ 或 J/K 移動、I 納入、E 排除、C 改回待篩選、X 勾選、Z 復原）、勾選後批次決策、
//   每次決策後提示條附「復原」；計數「已篩 n/N」。狀態一律顯示中文（候選 candidate 等只是 API 值）。
// 持久文獻庫最小面板：列表/篩選/狀態更新/匯入/匯出/索引重建。
// 依賴 window.literatureApp.currentPid；所有寫入皆走後端 API，前端不持狀態。
(function () {
    const SCREENING = ["candidate", "included", "excluded"];
    const STATUS_WORD = {candidate: "待篩選", included: "納入", excluded: "排除"};
    const STATUS_TONE = {candidate: "bg-light text-dark border", included: "bg-success", excluded: "bg-secondary"};
    let lastUndo = null;   // {items: [{entry_id, status}], label}
    // [ui] READING 已不在文獻庫呈現：閱讀進度歸 Study 模組管，
// 放在這裡會與 Screening（納入與否）混淆。後端欄位保留不動。

    function pid() {
        return (window.literatureApp && window.literatureApp.currentPid) || "";
    }

    function esc(s) {
        const div = document.createElement("div");
        div.innerText = String(s == null ? "" : s);
        return div.innerHTML;
    }

    let loadedEntries = [];

    window.recoverLiteratureUpload = async function (failure, projectId) {
        if (!failure.original_saved || !(await RtUI.confirm(`原始檔「${failure.paper_id}」已經存好，只是登記沒完成。要現在補登記嗎？原始檔不會被改寫；完成後請到文獻清單核對連結。`, {title: '補登記上傳', confirmLabel: '補登記'}))) return;
        const response = await fetch('/api/literature/recover_upload', {
            method:'POST', headers:{'Content-Type':'application/json'},
            body:JSON.stringify({pid:projectId,paper_id:failure.paper_id})
        });
        const result = await response.json();
        RtUI.notify(response.ok ? `補登記完成：${result.paper_id}。請核對文獻連結與納入理由。` : (result.message || '補登記失敗；原件仍保留。'));
        if (response.ok && projectId === pid()) await loadLibrary();
    };

    function draftKey(entryId) {
        const owner = document.getElementById('libraryPanel')?.dataset.owner || 'local';
        return `literature-decision:${owner}:${pid()}:${entryId}`;
    }

    function persistDecision(form) {
        const patch = {};
        form.querySelectorAll('[data-field]').forEach(control => {patch[control.dataset.field] = control.value;});
        try { sessionStorage.setItem(draftKey(form.dataset.entry), JSON.stringify({patch, base_rev: Number(form.dataset.rev)})); }
        catch (error) { form.querySelector('.lib-save-status').textContent = '無法保留本機副本，請先複製文字。'; }
    }

    function setBody(host, text, cls) {
        host.innerHTML = `<tr><td colspan="4" class="text-center small py-3 ${cls || 'text-muted'}">${esc(text)}</td></tr>`;
    }

    async function loadLibrary(opts) {
        const host = document.getElementById("libraryTableBody");
        if (!host || !pid()) return;
        const screening = document.getElementById("libFilterScreening").value;
        const q = document.getElementById("libFilterQuery").value.trim();
        const params = new URLSearchParams({ pid: pid() });
        if (screening) params.set("screening", screening);
        if (q) params.set("q", q);
        if (!(opts && opts.quiet)) setBody(host, "正在讀取文獻庫…");
        try {
            const res = await fetch(`/api/literature/library?${params.toString()}`);
            const data = await res.json();
            if (!res.ok || data.status !== 'success') throw new Error(data.message || '文獻讀取失敗');
            loadedEntries = (data && data.entries) || [];
            renderLibrary(opts && opts.focusEntry);
        } catch (err) {
            setBody(host, `文獻庫讀取失敗：${err.message || err}。請按「重新整理」再試一次。`, 'text-danger');
        }
    }

    function mainEntries() {
        return loadedEntries.filter(e => !e.linked_to);
    }

    function updateCounter() {
        const main = mainEntries();
        const decided = main.filter(e => e.screening_status && e.screening_status !== 'candidate').length;
        const counter = document.getElementById('libScreenCounter');
        if (counter) counter.textContent = `已篩 ${decided}/${main.length}`;
        const picked = document.querySelectorAll('#libraryTableBody .lib-pick:checked').length;
        document.querySelectorAll('[data-lib-batch]').forEach(btn => { btn.disabled = picked === 0; });
        const pickedLabel = document.getElementById('libPickedCount');
        if (pickedLabel) pickedLabel.textContent = picked ? `已勾選 ${picked} 篇` : '';
    }

    function decisionButtons(e) {
        const title = e.title || '（無標題）';
        return [['included', '納入', 'I', 'btn-outline-success'], ['excluded', '排除', 'E', 'btn-outline-secondary'],
                ['candidate', '待篩選', 'C', 'btn-outline-primary']].map(([value, word, key, cls]) => {
            const on = e.screening_status === value;
            return `<button type="button" class="btn btn-sm ${cls} lib-decide${on ? ' active' : ''}" data-decide="${value}"
                aria-pressed="${on}" aria-keyshortcuts="${key}" title="${word}（快捷鍵 ${key}）" aria-label="${esc(word)}：${esc(title)}">${word}</button>`;
        }).join('');
    }

    // Fix 6（r3c M2）：「全文／去研讀」只在解析完成後出現；剛上傳的 PDF 寫「已上傳，待解析」並指到步驟 4，
    // 和 Study 側欄、步驟 4 的說法一致。paper_parse_state 來自 /api/literature/library（沒有時當作未知，不說有全文）。
    const PDF_STATE = {
        not_parsed: ['bg-light text-dark border', '已上傳，待解析', '到步驟 4 解析', '到步驟 4 按「文獻解析」'],
        processing: ['bg-info-subtle text-dark border border-info', '解析中', '', '解析完成後就能研讀'],
        failed: ['bg-danger-subtle text-danger border border-danger', '解析失敗', '到步驟 4 重跑', '到步驟 4 按「重跑解析」'],
    };
    function pdfTag(e) {
        const id = esc(e.paper_id);
        if (e.paper_parse_state === 'ready') {
            return `<span class="badge bg-success-subtle text-success border border-success" title="全文已解析，可以研讀">全文 ${id}</span>`
                // R5：從文獻庫直接到 Study 的雙語閱讀器（選文、解釋／批判、證據筆記）。
                + ` <a class="small" data-open-in-study="${id}" href="/study/project/${encodeURIComponent(pid())}?pid=${encodeURIComponent(pid())}&read=${encodeURIComponent(e.paper_id)}">去研讀</a>`;
        }
        const [cls, word, linkText, tip] = PDF_STATE[e.paper_parse_state] || ['bg-light text-dark border', '已上傳 PDF', '看步驟 4', '解析狀態請看步驟 4'];
        const link = linkText ? `<br><a class="small" href="#step4-parse" title="${tip}">${linkText}</a>` : '';
        return `<span class="badge ${cls}" title="${tip}">${word}</span> <span class="text-muted small">${id}</span>${link}`;
    }

    function renderLibrary(focusEntry) {
        const host = document.getElementById("libraryTableBody");
        if (!host) return;
        const entries = loadedEntries;
        const target = document.getElementById('libUploadTarget');
        if (target) {
            target.innerHTML = '<option value="">建立獨立候選文獻</option>' + entries.filter(e => !e.linked_to).map(e =>
                `<option value="${esc(e.entry_id)}">${esc(e.title)}${e.paper_id ? '（已有 PDF，新版需重核）' : ''}</option>`).join('');
        }
        const papers = [...new Set(entries.flatMap(e => [e.paper_id, ...(e.paper_ids || [])]).filter(Boolean))];
        const main = mainEntries();
        const badge = document.getElementById("libCountBadge");
        if (badge) badge.innerText = `${main.length} 篇文獻 · ${entries.length - main.length} 筆來源紀錄`;
        if (!entries.length) {
            host.innerHTML = '';
            const filtered = document.getElementById("libFilterScreening").value || document.getElementById("libFilterQuery").value.trim();
            const td = document.createElement('td');
            td.colSpan = 4;
            td.appendChild(RtUI.emptyState(filtered ? {
                title: '沒有符合條件的文獻',
                text: '換一個篩選條件或關鍵字試試。',
                action: {label: '顯示全部文獻', onClick: () => {
                    document.getElementById("libFilterScreening").value = '';
                    document.getElementById("libFilterQuery").value = '';
                    loadLibrary();
                }},
            } : {
                title: '文獻庫還是空的',
                text: '用上方的「搜尋文獻」找文獻，或在下方貼上引用資料匯入；找到的文獻會累積在這裡等你篩選。',
                action: {label: '到搜尋文獻', onClick: () => {
                    const btn = document.getElementById('btnSearch');
                    if (btn) { btn.scrollIntoView({behavior: 'smooth', block: 'center'}); btn.focus(); }
                }},
            }));
            const tr = document.createElement('tr');
            tr.appendChild(td);
            host.appendChild(tr);
            updateCounter();
            return;
        }
        host.innerHTML = main.map(function (e) {
            const link = e.url || (e.doi ? `https://doi.org/${e.doi}` : "");
            const safeLink = /^https?:\/\//i.test(link) ? link : "";
            const titleText = e.title || "（無標題）";
            const titleHtml = safeLink
                ? `<a href="${esc(safeLink)}" target="_blank" rel="noopener">${esc(titleText)}</a>`
                : esc(titleText);
            const authors = (e.authors || []).slice(0, 3).join(", ") + ((e.authors || []).length > 3 ? " et al." : "");
            // [ui] 移除逐列的「上傳PDF」按鈕：上傳統一由「上傳全文」進入，同一件事不要有兩個入口。
            const paperTag = e.paper_id ? pdfTag(e) : '<span class="text-muted small">尚無全文</span>';
            const revision = Number(e._rev || 0);
            const word = STATUS_WORD[e.screening_status] || esc(e.screening_status);
            const details = `
                <details class="mt-2 lib-decision" data-entry="${esc(e.entry_id)}" data-rev="${revision}" data-server-rev="${revision}">
                    <summary>理由、閱讀筆記與來源版本</summary>
                    <label class="d-block mt-2">採用／排除理由<textarea class="form-control form-control-sm" data-field="screening_note" rows="2">${esc(e.screening_note || '')}</textarea></label>
                    <label class="d-block mt-2">閱讀筆記與適用限制${e.reading_note_hidden ? '<div class="small text-muted border rounded p-1" data-reading-note-hidden="1">研究者有閱讀筆記；審閱模式不顯示。</div>' : `<textarea class="form-control form-control-sm" data-field="reading_note" rows="2">${esc(e.reading_note || '')}</textarea>`}</label>
                    <label class="d-block mt-2">對應 PDF（核對同篇後選擇）<select class="form-select form-select-sm" data-field="paper_id">
                        <option value="">尚未連結</option>${papers.map(p => `<option value="${esc(p)}" ${p === e.paper_id ? 'selected' : ''}>${esc(p)}</option>`).join('')}
                    </select></label>
                    <label class="d-block mt-2">作者決策<select class="form-select form-select-sm" data-field="screening_status">
                        ${SCREENING.map(status => `<option value="${status}" ${status === e.screening_status ? 'selected' : ''}>${STATUS_WORD[status]}</option>`).join('')}
                    </select></label>
                    <div class="small text-muted mt-2">新 PDF 先存為「待篩選」，檢視後再確認納入。只有已確認的目前版本會供寫作使用。</div>
                    <button class="btn btn-sm btn-primary mt-2 lib-save">儲存理由與決策</button><span class="lib-save-status ms-2" role="status"></span>
                    <details class="lib-server-review mt-2" hidden><summary>伺服器目前已存決策（請比對）</summary><div>${esc(STATUS_WORD[e.screening_status] || e.screening_status)} · ${esc(e.paper_id)} · 修訂 ${revision}</div><p>${esc(e.screening_note)}</p><p>${esc(e.reading_note)}</p>
                        <button class="btn btn-sm btn-outline-primary lib-resolve">採用目前編輯內容，另存新版決策</button>
                    </details>
                    <div class="small mt-2">決策者：${esc(e.screening_decided_by || '尚未確認')} · ${esc(e.screening_decided_at || '')} · 修訂 ${revision}</div>
                    <details class="mt-2"><summary>變更紀錄（${(e.history || []).length}）</summary>${(e.history || []).slice().reverse().map(h => { const prev = h.previous || {}; return `<p class="small">修訂 ${Number(h.revision)} · ${esc(h.actor || '舊版／內部流程')} · ${esc(h.at)}${h.previous ? `<br>${esc(STATUS_WORD[prev.screening_status] || prev.screening_status)} · ${esc(prev.paper_id)}<br>${esc(prev.screening_note)}<br>${esc(prev.reading_note)}` : ''}</p>`; }).join('')}</details>
                    <div class="small">來源：${esc((e.sources || []).join(', '))} · 原 ID：${esc((e.source_entry_ids || [e.entry_id]).join(', '))}</div>
                    ${(e.uploaded_sources || []).map(src => `<div class="small text-break">${esc(src.filename)} · ${esc(src.paper_id)} · SHA256 ${esc(src.sha256)}</div>`).join('')}
                </details>`;
            return `<tr class="lib-row" tabindex="0" data-entry="${esc(e.entry_id)}" data-status="${esc(e.screening_status)}" aria-label="${esc(titleText)}，目前：${word}">
                <td class="align-top" style="width:2.2rem;"><input type="checkbox" class="form-check-input lib-pick" aria-label="勾選：${esc(titleText)}"></td>
                <td class="small text-break">${titleHtml}<div class="text-muted">${esc(authors)}${e.year ? ' · ' + esc(e.year) : ''}${e.venue ? ' · ' + esc(e.venue) : ''}${e.doi ? ' · DOI ' + esc(e.doi) : ''}</div>${details}</td>
                <td class="align-top"><span class="badge ${STATUS_TONE[e.screening_status] || 'bg-light text-dark border'} mb-1 lib-status">${word}</span>
                    <div class="btn-group btn-group-sm flex-wrap" role="group" aria-label="篩選決策">${decisionButtons(e)}</div></td>
                <td class="align-top">${paperTag}</td>
            </tr>`;
        }).join('');
        host.querySelectorAll('.lib-decision').forEach(form => {
            const button = form.querySelector('.lib-save');
            button.addEventListener('click', () => saveDecision(form, button));
            form.querySelectorAll('[data-field]').forEach(control => {
                control.addEventListener('input', () => persistDecision(form));
                control.addEventListener('change', () => persistDecision(form));
            });
            form.querySelector('.lib-resolve').addEventListener('click', () => {
                form.dataset.rev = form.dataset.serverRev;
                persistDecision(form);
                saveDecision(form, button);
            });
            try {
                const draft = JSON.parse(sessionStorage.getItem(draftKey(form.dataset.entry)) || 'null');
                if (draft && draft.patch) {
                    form.querySelectorAll('[data-field]').forEach(control => {
                        if (Object.hasOwn(draft.patch, control.dataset.field)) control.value = draft.patch[control.dataset.field];
                    });
                    form.dataset.rev = draft.base_rev;
                    form.open = true;
                    const stale = Number(draft.base_rev) !== Number(form.dataset.serverRev);
                    form.querySelector('.lib-server-review').hidden = !stale;
                    form.querySelector('.lib-save-status').textContent = stale
                        ? '未儲存草稿已保留；伺服器有新版，請先比對再明確另存。' : '未儲存草稿已復原。';
                }
            } catch (error) {}
        });
        updateCounter();
        if (focusEntry) {
            const row = host.querySelector(`tr.lib-row[data-entry="${CSS.escape(focusEntry)}"]`);
            if (row) row.focus();
        }
    }

    // ---- 快速篩選：單鍵／單擊決策、批次、復原 ----------------------------------
    async function decide(entryIds, status, opts) {
        opts = opts || {};
        const batchId = entryIds.length > 1 ? `batch-${Date.now().toString(36)}` : '';
        const undoItems = [];
        let failed = 0;
        let lastMessage = '';
        for (const id of entryIds) {
            const entry = loadedEntries.find(e => e.entry_id === id);
            if (!entry || entry.screening_status === status) continue;
            try {
                const res = await fetch('/api/literature/library/update', {
                    method: 'POST', headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({pid: pid(), entry_id: id, patch: {screening_status: status},
                        base_rev: Number(entry._rev || 0), batch_id: batchId}),
                });
                const data = await res.json().catch(() => ({}));
                if (!res.ok || data.status !== 'success') throw new Error(data.message || '儲存失敗');
                undoItems.push({entry_id: id, status: entry.screening_status || 'candidate'});
                Object.assign(entry, data.entry || {screening_status: status});
            } catch (err) {
                failed += 1;
                lastMessage = err.message || String(err);
            }
        }
        renderLibrary(opts.focusEntry);
        if (failed) {
            RtUI.notify(`有 ${failed} 篇沒有存到：${lastMessage}。請按「重新整理」看最新狀態後再試。`, 'danger');
            if (!undoItems.length) return;
        }
        if (!undoItems.length) return;
        if (opts.isUndo) {
            lastUndo = null;
            RtUI.notify(`已復原 ${undoItems.length} 篇的決策。`, 'success', {placement: 'bottom-start'});
            return;
        }
        lastUndo = {items: undoItems};
        const word = STATUS_WORD[status];
        RtUI.notify(undoItems.length > 1 ? `已將 ${undoItems.length} 篇標為「${word}」。` : `已標為「${word}」。`, 'success',
            // r3a L3：放在左下角，不蓋住文獻庫右上角的匯出（CSL）與批次按鈕。
            {action: {label: '復原（Z）', onClick: undoLast}, placement: 'bottom-start'});
    }

    async function undoLast() {
        if (!lastUndo || !lastUndo.items.length) {
            RtUI.notify('沒有可以復原的篩選決策。', 'info');
            return;
        }
        const items = lastUndo.items;
        lastUndo = null;
        // 每篇回到各自原本的狀態（批次裡可能混著待篩選與排除）：同一個狀態的一起送。
        const groups = {};
        items.forEach(item => { (groups[item.status] = groups[item.status] || []).push(item.entry_id); });
        for (const [status, ids] of Object.entries(groups)) {
            await decide(ids, status, {isUndo: true, focusEntry: ids[0]});
        }
    }

    function rows() {
        return Array.from(document.querySelectorAll('#libraryTableBody tr.lib-row'));
    }

    function nextRow(row, step) {
        const list = rows();
        const i = list.indexOf(row);
        return list[Math.min(list.length - 1, Math.max(0, i + step))] || null;
    }

    function onTableClick(ev) {
        const btn = ev.target.closest('.lib-decide');
        if (btn) {
            const row = btn.closest('tr.lib-row');
            const after = nextRow(row, 1);
            decide([row.dataset.entry], btn.dataset.decide, {focusEntry: after && after !== row ? after.dataset.entry : row.dataset.entry});
            return;
        }
        if (ev.target.classList.contains('lib-pick')) updateCounter();
    }

    function onTableKey(ev) {
        const tag = (ev.target.tagName || '').toLowerCase();
        if (['input', 'textarea', 'select'].includes(tag) && ev.target.type !== 'checkbox') return;
        if (ev.ctrlKey || ev.metaKey || ev.altKey) return;
        const row = ev.target.closest('tr.lib-row');
        if (!row) return;
        const key = ev.key.toLowerCase();
        const move = {arrowdown: 1, j: 1, arrowup: -1, k: -1}[key];
        if (move) {
            const to = nextRow(row, move);
            if (to) to.focus();
            ev.preventDefault();
            return;
        }
        const status = {i: 'included', e: 'excluded', c: 'candidate'}[key];
        if (status) {
            const after = nextRow(row, 1);
            decide([row.dataset.entry], status, {focusEntry: after && after !== row ? after.dataset.entry : row.dataset.entry});
            ev.preventDefault();
            return;
        }
        if (key === 'x') {
            const box = row.querySelector('.lib-pick');
            if (box) { box.checked = !box.checked; updateCounter(); }
            ev.preventDefault();
            return;
        }
        if (key === 'z') {
            undoLast();
            ev.preventDefault();
        }
    }

    async function batchDecide(status) {
        const picked = Array.from(document.querySelectorAll('#libraryTableBody .lib-pick:checked'))
            .map(box => box.closest('tr.lib-row').dataset.entry);
        if (!picked.length) {
            RtUI.notify('請先勾選要處理的文獻。', 'warning');
            return;
        }
        await decide(picked, status);
    }

    function appendUploadTarget(formData) {
        const id = document.getElementById('libUploadTarget')?.value;
        const entry = loadedEntries.find(e => e.entry_id === id);
        if (entry) {
            formData.append('entry_id', id);
            formData.append('base_rev', Number(entry._rev || 0));
        }
    }

    async function saveDecision(form, button) {
        const patch = {};
        form.querySelectorAll('[data-field]').forEach(control => {patch[control.dataset.field] = control.value;});
        const status = form.querySelector('.lib-save-status');
        persistDecision(form);
        button.disabled = true;
        status.textContent = '儲存中…';
        try {
            const res = await fetch('/api/literature/library/update', {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({pid: pid(), entry_id: form.dataset.entry, patch, base_rev: Number(form.dataset.rev)}),
            });
            const data = await res.json();
            if (!res.ok || data.status !== 'success') throw new Error(data.message || '儲存失敗');
            const newer = {};
            form.querySelectorAll('[data-field]').forEach(control => {newer[control.dataset.field] = control.value;});
            form.dataset.rev = data.entry._rev;
            if (JSON.stringify(newer) !== JSON.stringify(patch)) {
                persistDecision(form);
                status.textContent = '有較新文字尚未儲存；本機副本已保留。';
                return;
            }
            status.textContent = '已儲存';
            try { sessionStorage.removeItem(draftKey(form.dataset.entry)); } catch (error) {}
            await loadLibrary();
        } catch (err) {
            status.textContent = `未儲存；輸入已保留。${err.message} 請按「重新整理」比對新版。`;
        } finally { button.disabled = false; }
    }

    // R3b M3：匯入的錯誤放在欄位正下方、白話（不顯示 SyntaxError 這類瀏覽器例外字串）、
    // 標 aria-invalid 並把焦點還給欄位；成功或重新輸入時清掉。
    function setImportError(box, message) {
        const slot = document.getElementById("libImportError");
        if (message) {
            if (slot) { slot.textContent = message; slot.hidden = false; }
            box.setAttribute("aria-invalid", "true");
            box.classList.add("is-invalid");
            box.focus();
        } else {
            if (slot) { slot.textContent = ""; slot.hidden = true; }
            box.removeAttribute("aria-invalid");
            box.classList.remove("is-invalid");
        }
    }

    const IMPORT_HELP = "這段文字不是 CSL JSON。請在 Zotero 選取文獻 → 匯出 →「CSL JSON」，把檔案內容整段貼上"
        + "（以 [ 開頭、] 結尾）。";

    async function importItems() {
        const box = document.getElementById("libImportText");
        if (!box) return;
        if (!box.value.trim()) { setImportError(box, "請先貼上要匯入的引用資料（CSL JSON）。"); return; }
        let items;
        try {
            items = JSON.parse(box.value);
        } catch (err) {
            setImportError(box, IMPORT_HELP);
            return;
        }
        if (!Array.isArray(items)) {
            setImportError(box, "格式不對：需要一整串文獻（以 [ 開頭的清單），不是單一一筆。若只有一篇，請在前後加上 [ ]。");
            return;
        }
        if (!items.length) { setImportError(box, "清單是空的，沒有可匯入的文獻。"); return; }
        try {
            const res = await fetch("/api/literature/library/import", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ pid: pid(), items: items }),
            });
            const data = await res.json().catch(() => ({}));
            if (res.ok && data.status === "success") {
                setImportError(box, "");
                RtUI.notify(`匯入完成：新增 ${data.added} 篇、更新 ${data.updated} 篇、略過 ${data.skipped} 篇。`, "success");
                box.value = "";
                loadLibrary();
            } else {
                setImportError(box, `沒有匯入：${data.message || "伺服器沒有接受這份資料"}。輸入的內容還在，可以修改後再試一次。`);
            }
        } catch (err) {
            setImportError(box, "沒有匯入：連不上伺服器。輸入的內容還在，請稍後再試一次。");
        }
    }

    async function rebuildIndex() {
        if (!(await RtUI.confirm('要重建這個研究的證據索引嗎？可以重複執行，不會改動文獻內容。', {title: '重建證據索引', confirmLabel: '重建'}))) return;
        try {
            const res = await fetch("/api/literature/rebuild_evidence_index", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ pid: pid() }),
            });
            const data = await res.json();
            if (data.status === "success") {
                RtUI.notify(`索引完成: ${data.papers_indexed} 篇入索引, ${data.papers_skipped} 篇無 artifacts`);
            } else {
                RtUI.notify(`重建失敗: ${data.message || "unknown"}`);
            }
        } catch (err) {
            RtUI.notify(`重建失敗: ${err}`);
        }
    }

    function exportRefs(fmt) {
        if (!pid()) return;
        const scope = document.getElementById("libExportScope").value;
        window.open(`/api/literature/library/export?pid=${encodeURIComponent(pid())}&format=${fmt}&scope=${scope}`, "_blank");
    }

    window.literatureLibrary = { loadLibrary: loadLibrary, appendUploadTarget, importItems: importItems, rebuildIndex: rebuildIndex, exportRefs: exportRefs,
        decide: decide, undoLast: undoLast, batchDecide: batchDecide };

    document.addEventListener("DOMContentLoaded", function () {
        if (!document.getElementById("libraryPanel")) return;
        ["libFilterScreening"].forEach(function (id) {
            const el = document.getElementById(id);
            if (el) el.addEventListener("change", loadLibrary);
        });
        const body = document.getElementById("libraryTableBody");
        if (body) {
            body.addEventListener('click', onTableClick);
            body.addEventListener('change', ev => { if (ev.target.classList.contains('lib-pick')) updateCounter(); });
            body.addEventListener('keydown', onTableKey);
        }
        const all = document.getElementById('libPickAll');
        if (all) all.addEventListener('change', () => {
            document.querySelectorAll('#libraryTableBody .lib-pick').forEach(box => { box.checked = all.checked; });
            updateCounter();
        });
        document.querySelectorAll('[data-lib-batch]').forEach(btn => btn.addEventListener('click', () => batchDecide(btn.dataset.libBatch)));
        const importBox = document.getElementById("libImportText");
        if (importBox) importBox.addEventListener("input", () => {
            if (importBox.getAttribute("aria-invalid") === "true") setImportError(importBox, "");
        });
        const qEl = document.getElementById("libFilterQuery");
        if (qEl) qEl.addEventListener("keydown", function (ev) { if (ev.key === "Enter") loadLibrary(); });
        // literatureApp bootstrap 先跑完（拿到 currentPid）再載入
        setTimeout(loadLibrary, 800);
    });
})();
