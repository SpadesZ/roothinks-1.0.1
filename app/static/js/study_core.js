// Roothinks source maintenance contract
// 檔案路徑: app/static/js/study_core.js
// 模組定位: 瀏覽器互動層；把頁面元件、目前 PID 與後端 API/Socket 狀態同步。
// 主要責任: 初始化 Study 的 PID/paper context、共享事件與 controller lifecycle，避免子模組各自解析 URL。
// 上下游: Jinja template 建立 DOM 與初始 PID；本檔呼叫 /api、Socket.IO 或鄰接前端 controller 後更新可見狀態。
// 維護邊界: 前端狀態不是授權來源；外部文字必須 escape/sanitize，非同步回應須核對目前 PID/使用者後才能套用。
// 驗證: node --check app/static/js/study_core.js
// #路徑(app/static/js/study_core.js) #版本 v2.5-ParseState #更版時間 20261212（Fix 6：文獻選取的勾選框有名稱、深色側欄按鈕對比、未解析／解析中／失敗分開說；v2.4 提示的關閉鈕有名稱）
/* [MVP+Prototype Handoff Header]
 * 本檔案目前定位為 MVP/Prototype 實作；非最終產品級設計。
 * 對應規劃檔：CHANGE_PLAN_STUDY_FLOWB_2026-04-20.md
 * Study Matrix 生成/歷史載入/模式切換為階段性方案，後續請由人類團隊進行產品級重構與測試。
 */

/**
 * Study Core Controller (Merged v2.2)
 * 整合 v1.0 (Matrix, Sidebar) 與 v2.1 (Gatekeeper, FullText Render)
 * 實現完整的 Study 體驗：閉鎖 -> 列表 -> 全文 -> 矩陣 -> 筆記。
 */
class StudyCore {
    constructor() {
        this.pid = '';
        this.currentPaperId = null; // [New] Track current reading
        this.isLoading = false;
        this.saveTimer = null;
        this.matrixCacheKey = null;
        this.currentLoadedMatrixId = null;
        this.currentLoadedMatrixName = '';
        
        this.init();
    }

    init() {
        // 1. Get Params
        const urlParams = new URLSearchParams(window.location.search);
        const urlPid = urlParams.get('pid');
        const urlPaperId = urlParams.get('paper_id'); // [New]
        const pathParts = window.location.pathname.split('/').filter(Boolean);
        const pathPid = (pathParts.length >= 3 && pathParts[0] === 'study' && pathParts[1] === 'project')
            ? decodeURIComponent(pathParts[2])
            : null;
        
        if (urlPid) this.pid = urlPid;
        else if (pathPid) this.pid = pathPid;
        else this.pid = '';

        if (this.pid) {
            try { localStorage.setItem('activePid', this.pid); } catch (e) {}
        }
        if (urlPaperId) this.currentPaperId = urlPaperId;

        console.log(`[StudyCore] Init: PID=${this.pid}, Paper=${this.currentPaperId}`);
        this.resolvePidRuntime();
        this.matrixCacheKey = this.pid ? `study_matrix_cache_${this.pid}` : null;

        // 2. Load Sidebar List (From v1.0)
        this.loadPapers();

        // 教授審閱模式：自由筆記與矩陣是研究者的私人工作，伺服器會拒絕；不呼叫。
        const reviewScope = !!window.STUDY_REVIEW_SCOPE;
        if (reviewScope) {
            const status = document.getElementById('study-notes-status');
            if (status) status.textContent = '審閱模式：只顯示研究者請求審閱的證據筆記';
        } else {
            // 3. Init Notes (From v1.0)
            this.initNotes();

            // 3.1 Init matrix history list
            this.initMatrixHistory();
        }

        // 最新矩陣早已持久化在伺服器；舊版只填歷史清單，重新整理後主畫面仍空白。
        // 有指定 paper_id 時保留全文入口，不用矩陣把它蓋回去。
        if (!reviewScope && !this.currentPaperId) {
            this.loadLatestMatrix(0, {switchMode: true, silentWhenMissing: true});
        }

        // 4. Gatekeeper & Content Load (From v2.1)
        if (this.currentPaperId) {
            this.checkGatekeeper().then(passed => {
                if (passed) {
                    this.loadPaperData(); // Load Full Text
                }
            });
        }
    }

    // --- Gatekeeper Logic (v2.1) ---
    checkGatekeeper() {
        return new Promise((resolve, reject) => {
            fetch(`/api/study/check_gate/${this.pid}/${this.currentPaperId}`)
                .then(r => {
                    if (r.ok) return r.json();
                    throw r;
                })
                .then(res => {
                    resolve(true); // Status 200: Gold Ready
                })
                .catch(err => {
                    // Status 403 (Locked) or 404/500
                    err.json().then(res => {
                         this.renderGateOverlay(res.message || "Access Denied", res.status === 'locked');
                    }).catch(() => {
                         this.renderGateOverlay("Connection Error", false);
                    });
                    resolve(false);
                });
        });
    }

    renderGateOverlay(msg, isLocked) {
        // Hide Main Content
        const container = document.getElementById('study-main-container');
        if(container) container.style.display = 'none';

        const iconHtml = isLocked 
            ? '<div class="spinner-border text-warning" style="width: 3rem; height: 3rem;"></div>' 
            : '<i class="bi bi-x-circle text-danger" style="font-size: 3rem;"></i>';
        
        const title = isLocked ? 'AI 智能解析進行中' : '資料未就緒';
        
        const overlayHtml = `
            <div id="gate-overlay" style="
                position: fixed; top: 0; left: 0; width: 100%; height: 100%;
                background: rgba(0,0,0,0.85); z-index: 9999;
                display: flex; flex-direction: column; justify-content: center; align-items: center;
                color: white; text-align: center;">
                
                <div class="mb-4">
                    ${iconHtml}
                </div>
                
                <h2>${title}</h2>
                <p class="lead text-light">${this.escapeHtml(msg)}</p>
                
                <div class="mt-4">
                    <a href="/literature?pid=${encodeURIComponent(this.pid)}" class="btn btn-outline-light btn-lg">
                        <i class="bi bi-arrow-left"></i> 返回 Literature 進行解析
                    </a>
                </div>
            </div>
        `;
        
        document.body.insertAdjacentHTML('beforeend', overlayHtml);
    }

    // --- Content Loading (v2.1) ---
    loadPaperData() {
        // Load Full Text
        fetch(`/api/literature/get_full_json?pid=${this.pid}&paper_id=${this.currentPaperId}&type=fulltext`)
            .then(r => r.json())
            .then(data => {
                if (data.error) return RtUI.notify("Error loading text: " + data.error);
                this.renderFullText(data.content || []);
            });

        // Load Summary Sidebar
        fetch(`/api/literature/get_full_json?pid=${this.pid}&paper_id=${this.currentPaperId}&type=summary`)
            .then(r => r.json())
            .then(data => {
                const sumEl = document.getElementById('summary-content');
                if(sumEl) sumEl.innerText = data.abstract_zh || "No summary available.";
                
                const findingsEl = document.getElementById('findings-list');
                if(findingsEl) {
                    findingsEl.innerHTML = '';
                    (data.key_findings || []).forEach(f => {
                        findingsEl.innerHTML += `<li>${this.escapeHtml(f)}</li>`;
                    });
                }
            });
    }

    renderFullText(blocks) {
        const container = document.getElementById('doc-viewer');
        if(!container) return;
        container.innerHTML = '';
        
        // [Enhanced] 改進的全文渲染邏輯，加入翻譯內容支持
        if (!blocks || blocks.length === 0) {
            container.innerHTML = '<div class="text-muted text-center py-5">No content available</div>';
            console.warn('[StudyCore] No blocks to render');
            return;
        }
        
        let blockCount = 0;
        
        blocks.forEach((block, idx) => {
            // block structure: { type: 'Body'/'Title', content: '...', bbox: ..., translation: '...' }
            // 或 { page: N, blocks: [{...}, ...] }
            
            // 處理嵌套結構 (page > blocks)
            let itemsToRender = [];
            if (block.blocks && Array.isArray(block.blocks)) {
                // 這是 {page, blocks} 結構
                console.log(`[StudyCore] Processing page ${block.page} with ${block.blocks.length} blocks`);
                itemsToRender = block.blocks;
            } else {
                // 直接的 block
                itemsToRender = [block];
            }
            
            itemsToRender.forEach((item) => {
                const blockType = (item.type || 'body').toLowerCase();
                const isTitleOrHeader = blockType === 'title' || blockType === 'header';
                
                let html = `<div class="doc-block type-${blockType} mb-3">`;
                
                if (isTitleOrHeader) {
                    html += `<div class="doc-original fw-bold fs-5 text-dark mb-2">${item.content || ''}</div>`;
                } else {
                    html += `<div class="doc-original text-dark mb-2" style="line-height: 1.8;">${item.content || ''}</div>`;
                    
                    // [New] 如果有翻譯，加入雙語對照
                    if (item.translation) {
                        html += `<div class="doc-translation text-secondary small mb-3" style="line-height: 1.8; border-left: 3px solid #ddd; padding-left: 12px;"><em>${item.translation}</em></div>`;
                    }
                }
                
                html += `</div>`;
                container.insertAdjacentHTML('beforeend', html);
                blockCount++;
            });
        });
        
        const mainContainer = document.getElementById('study-main-container');
        if(mainContainer) $(mainContainer).fadeIn();
        
        console.log("[StudyCore] Rendered " + blockCount + " blocks with translation support");
    }

    // --- Sidebar List (v1.0 Preserved) ---
    /**
     * R5：從 Literature 文獻庫「在 Study 閱讀」帶 ?read=<paper_id> 進來時，直接打開雙語閱讀器。
     * 只開已完成處理的論文；找不到或還在處理時留在清單並說明，不改變其他行為。
     */
    _openRequestedPaper(pid, papers) {
        const wanted = new URLSearchParams(window.location.search).get('read');
        if (!wanted || this._openedRequestedPaper) return;
        this._openedRequestedPaper = true;
        const paper = (papers || []).find(p => p.paper_id === wanted);
        if (paper && paper.is_ready && window.studyView && typeof window.studyView.loadFulltext === 'function') {
            window.studyView.loadFulltext(pid, wanted);
        } else {
            this.showToast(paper ? '這篇論文還在處理中，完成後才能閱讀。' : '這個專案找不到指定的論文。', 'warning');
        }
    }

    loadPapers() {
        const container = document.getElementById('paperListContainer');
        if (!container) return;
        const pid = this.resolvePidRuntime();
        if (!pid) {
            container.innerHTML = '<div class="text-warning small p-2">無有效 PID，請從 Dashboard 重新進入 Study。</div>';
            return;
        }

        container.innerHTML = '<div class="text-center py-3"><div class="spinner-border spinner-border-sm text-secondary"></div></div>';

        fetch(`/api/study/paper_list/${pid}`)
            .then(r => r.json())
            .then(res => {
                if (res.ok) {
                    this.renderPaperList(res.papers, container);
                    this._openRequestedPaper(pid, res.papers);
                } else {
                    container.innerHTML = `<div class="text-danger small p-2">Error: ${this.escapeHtml(res.msg)}</div>`;
                }
            })
            .catch(err => {
                container.innerHTML = `<div class="text-danger small p-2">Net Error: ${this.escapeHtml(err)}</div>`;
            });
    }

    renderPaperList(papers, container) {
        if (!papers || papers.length === 0) {
            container.innerHTML = '<div class="text-light small p-2">還沒有文獻。先到文獻頁上傳 PDF 並按「文獻解析」，解析完成的文獻會出現在這裡。</div>';
            return;
        }

        // Fix 6（r3c M2）：四種狀態各說各的，不再把「已上傳、還沒解析」說成「處理中」。
        // parse_state 來自 /api/study/paper_list（app/core_pro/paper_parse_state.py）；舊回應沒有時退回 is_ready。
        const literatureUrl = `/literature?pid=${encodeURIComponent(this.pid || '')}#step4-parse`;
        const STATE = {
            ready:      {badge: 'bg-success', word: '可閱讀', tip: '全文已解析，可以閱讀與比較'},
            processing: {badge: 'bg-info text-dark', word: '解析中', tip: '正在解析，完成後可以閱讀與比較'},
            not_parsed: {badge: 'bg-light text-dark', word: '尚未解析', tip: '已上傳，還沒有解析；到文獻頁按「文獻解析」'},
            failed:     {badge: 'bg-danger', word: '解析失敗', tip: '解析沒有完成；到文獻頁按「重跑解析」'},
        };
        let html = `<div class="list-group list-group-flush bg-transparent">`;
        papers.forEach(p => {
            const safeTitle = this.escapeHtml(p.title || p.paper_id);
            const safePaperId = this.escapeHtml(p.paper_id);
            const safePaperIdJs = this.escapeJs(p.paper_id);
            const safePidJs = this.escapeJs(this.pid);
            const isActive = (p.paper_id === this.currentPaperId) ? 'active' : '';
            const state = STATE[p.parse_state] ? p.parse_state : (p.is_ready ? 'ready' : 'processing');
            const ready = state === 'ready' && p.is_ready !== false;
            const info = STATE[state];
            const statusBadge = `<span class="badge ${info.badge} rounded-pill" title="${info.tip}">${info.word}</span>`;
            // Fix 6（r3c M1）：勾選框要有名稱（報讀軟體唸出是哪一篇），不能只是「核取方塊，未勾選」。
            const pickLabel = ready ? `選取「${safeTitle}」來比較` : `「${safeTitle}」${info.word}，還不能比較`;
            let action;
            if (ready) {
                action = `<button type="button" class="btn btn-sm btn-outline-light w-100"
                        onclick="window.studyView.loadFulltext('${safePidJs}', '${safePaperIdJs}')">
                    <i class="bi bi-book-half me-1" aria-hidden="true"></i> 閱讀全文
                </button>`;
            } else if (state === 'processing') {
                action = `<div class="small text-light"><span class="spinner-border spinner-border-sm me-1" aria-hidden="true"></span>解析中，完成後就能閱讀與比較。</div>`;
            } else {
                const verb = state === 'failed' ? '到文獻頁重跑解析' : '到文獻頁解析';
                action = `<a class="btn btn-sm btn-outline-light w-100" href="${literatureUrl}">
                    <i class="bi bi-cpu me-1" aria-hidden="true"></i> ${verb}
                </a>`;
            }

            html += `
            <div class="list-group-item bg-transparent text-light border-secondary px-0 py-2 ${isActive}" data-parse-state="${state}">
                <div class="d-flex w-100 justify-content-between align-items-start mb-2">
                    <h6 class="mb-1 text-truncate flex-grow-1" title="${safeTitle}" style="max-width: 70%;">
                        ${safeTitle}
                    </h6>
                    ${statusBadge}
                </div>
                <div class="d-flex justify-content-between align-items-center mb-2">
                    <small style="font-size:0.7em;">${safePaperId}</small>
                    <input class="form-check-input paper-checkbox" type="checkbox" value="${safePaperId}"
                           aria-label="${pickLabel}" ${ready ? '' : 'disabled'}>
                </div>
                ${action}
            </div>`;
        });
        html += `</div>`;
        container.innerHTML = html;
    }

    // --- Notes & Matrix (v1.0 Preserved) ---
    resolvePidRuntime() {
        if (this.pid && String(this.pid).trim()) return this.pid;
        const urlParams = new URLSearchParams(window.location.search);
        const urlPid = urlParams.get('pid');
        const pathParts = window.location.pathname.split('/').filter(Boolean);
        const pathPid = (pathParts.length >= 3 && pathParts[0] === 'study' && pathParts[1] === 'project')
            ? decodeURIComponent(pathParts[2])
            : null;
        this.pid = (urlPid || pathPid || '').trim();
        if (this.pid) {
            try { localStorage.setItem('activePid', this.pid); } catch (e) {}
        }
        return this.pid;
    }

    initNotes() {
        const area = document.getElementById('study-notes');
        if (!area) return;
        this.notesRev = null;
        this.notesDirty = false;
        this.notesConflict = false;
        this.loadNotes();
        area.addEventListener('input', () => {
            this.notesDirty = true;
            this._rememberNotes();
            this._notesStatus('尚未儲存', false);
            clearTimeout(this.saveTimer);
            if (!this.notesConflict) this.saveTimer = setTimeout(() => this.saveNotes(), 2000);
        });
        window.addEventListener('beforeunload', event => {
            if (!this.notesDirty && !this.notesSavePending) return;
            this._rememberNotes();
            event.preventDefault();
            event.returnValue = '';
        });
    }

    _notesPrefix() {
        const area = document.getElementById('study-notes');
        return `study-notes:${area?.dataset.owner || 'local'}:${this.resolvePidRuntime()}`;
    }

    _notesKey() {
        this.notesRecoveryId ||= `${Date.now()}-${Math.random().toString(36).slice(2)}`;
        return `${this._notesPrefix()}:${this.notesRecoveryId}`;
    }

    _noteRecoveries() {
        const prefix = this._notesPrefix();
        const records = [];
        // ponytail: localStorage 小量草稿採線性掃描；若達大量長期紀錄，改 IndexedDB 索引。
        try {
            for (let i = 0; i < localStorage.length; i++) {
                const key = localStorage.key(i);
                if (key !== prefix && !key.startsWith(prefix + ':')) continue;
                try {
                    const record = JSON.parse(localStorage.getItem(key));
                    if (record && typeof record.notes === 'string') records.push({...record, key});
                } catch (error) {}
            }
        } catch (error) {}
        return records.sort((a, b) => (b.timestamp || 0) - (a.timestamp || 0));
    }

    _renderNoteRecoveries() {
        const select = document.getElementById('study-note-recovery');
        if (!select) return;
        select.replaceChildren();
        const empty = document.createElement('option');
        empty.value = '';
        empty.textContent = '選擇要復原的本機草稿';
        select.appendChild(empty);
        this._noteRecoveries().forEach(record => {
            const option = document.createElement('option');
            option.value = record.key;
            option.textContent = `${new Date(record.timestamp || 0).toLocaleString()} · ${record.notes.slice(0, 45)}`;
            select.appendChild(option);
        });
    }

    restoreNotesDraft() {
        const key = document.getElementById('study-note-recovery')?.value;
        const record = this._noteRecoveries().find(item => item.key === key);
        const area = document.getElementById('study-notes');
        if (!record || !area) return;
        if (this.notesDirty) {
            this._rememberNotes();
            this.notesRecoveryId = null;
        }
        this.notesRecoveredKey = record.key;
        area.value = record.notes;
        this.notesDirty = true;
        this.notesConflict = record.base_rev !== this.notesRev;
        this.notesRev = Number.isInteger(record.base_rev) ? record.base_rev : null;
        this.notesReviewedRev = null;
        this._notesStatus(this.notesConflict ? '草稿已復原；請核對伺服器版本後另存' : '草稿已復原，請確認後儲存', false);
    }

    _rememberNotes() {
        const area = document.getElementById('study-notes');
        try {
            localStorage.setItem(this._notesKey(), JSON.stringify({notes: area.value, base_rev: this.notesRev, timestamp: Date.now()}));
        } catch (error) {
            this.showToast('無法保留本機副本，請下載草稿後再離開。', 'error');
        }
    }

    _notesStatus(text, saved) {
        const status = document.getElementById('study-notes-status');
        if (status) status.textContent = text;
        const area = document.getElementById('study-notes');
        if (area) area.style.borderColor = saved ? '#198754' : '#dc3545';
    }

    downloadNotesDraft() {
        const area = document.getElementById('study-notes');
        const url = URL.createObjectURL(new Blob([area.value], {type: 'text/plain;charset=utf-8'}));
        const link = document.createElement('a');
        link.href = url;
        link.download = 'research-notes.txt';
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
    }

    async saveNotes() {
        const area = document.getElementById('study-notes');
        const pid = this.resolvePidRuntime();
        if (!area || !pid) return;
        this.notesDirty = true;
        this._rememberNotes();
        if (this.notesSavePending) return;
        if (this.notesRev == null || this.notesConflict) {
            this._notesStatus('需核對伺服器版本；本機文字已保留', false);
            return;
        }
        const content = area.value;
        this.notesSavePending = true;
        this._notesStatus('儲存中…', false);
        try {
            const response = await fetch('/api/study/notes/save', {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({pid, notes: content, base_rev: this.notesRev})
            });
            const data = await response.json();
            if (response.status === 409) this.notesConflict = true;
            if (!response.ok || !data.ok || !Number.isInteger(data.rev)) {
                throw new Error(data.conflict ? '版本衝突；請下載本機草稿，再核對伺服器版本。' : (data.msg || '儲存失敗'));
            }
            this.notesRev = data.rev;
            this.notesDirty = area.value !== content;
            if (!this.notesDirty) {
                try {
                    localStorage.removeItem(this._notesKey());
                    if (this.notesRecoveredKey) {
                        const original = JSON.parse(localStorage.getItem(this.notesRecoveredKey) || 'null');
                        if (original?.notes === content) localStorage.removeItem(this.notesRecoveredKey);
                    }
                } catch (error) {}
                this.notesRecoveredKey = null;
                this._renderNoteRecoveries();
                this._notesStatus('已儲存', true);
            } else {
                this._rememberNotes();
                this._notesStatus('有較新的文字尚未儲存', false);
            }
        } catch (error) {
            this._notesStatus('未儲存；本機文字已保留', false);
            this.showToast(String(error.message || error), 'error');
        } finally {
            this.notesSavePending = false;
        }
        if (this.notesDirty && !this.notesConflict && area.value !== content) this.saveNotes();
    }

    async loadNotes(reload = false) {
        const area = document.getElementById('study-notes');
        const pid = this.resolvePidRuntime();
        if (!area || !pid || this.notesSavePending) return;
        const before = area.value;
        try {
            const response = await fetch(`/api/study/notes/load/${encodeURIComponent(pid)}`);
            const data = await response.json();
            if (!response.ok || !data.ok || !Number.isInteger(data.rev)) throw new Error('筆記讀取失敗');
            if (area.value !== before) {
                this.notesConflict = true;
                this._rememberNotes();
                this._notesStatus('讀取期間有新輸入；請先保留本機文字再核對版本', false);
                return;
            }
            this._renderNoteRecoveries();
            if (reload) {
                this.notesReviewedRev = data.rev;
                const review = document.getElementById('study-note-review');
                const text = document.getElementById('study-note-server-text');
                if (review) { review.hidden = false; review.open = true; }
                if (text) text.textContent = data.notes || '(空白筆記)';
                this._notesStatus('已顯示伺服器版本；合併文字後可另存', false);
                return;
            }
            this.notesRev = data.rev;
            this.notesConflict = false;
            this.notesDirty = false;
            area.value = data.notes || '';
            this._notesStatus(this._noteRecoveries().length ? '伺服器版本已載入；另有本機草稿可選擇復原' : '已讀取伺服器版本', true);
        } catch (error) {
            this.notesRev = null;
            this._notesStatus('讀取失敗；保留目前文字', false);
            this.showToast(String(error.message || error), 'error');
        }
    }

    resolveNotesConflict() {
        if (!Number.isInteger(this.notesReviewedRev) || this.notesSavePending) return;
        this.notesRev = this.notesReviewedRev;
        this.notesReviewedRev = null;
        this.notesConflict = false;
        this.saveNotes();
    }

    runTask6() {
        // R7：多篇比較矩陣由 study_matrix_view.js 送出（研究者勾選的順序、明示基準與比較維度）；
        // 該檔沒載入時才走下面的舊流程。
        if (window.studyMatrixView && typeof window.studyMatrixView.runFromSidebar === 'function') {
            return window.studyMatrixView.runFromSidebar(this);
        }
        if (this.isLoading) return;
        const pid = this.resolvePidRuntime();
        if (!pid) {
            this.showToast('無法生成矩陣：PID 不存在', 'error');
            return;
        }

        const checkboxes = document.querySelectorAll('.paper-checkbox:checked');
        const selectedIds = Array.from(checkboxes).map(cb => cb.value);

        if (selectedIds.length < 2) {
            RtUI.notify("請至少勾選 2 篇文獻進行比較！");
            return;
        }

        this.setLoading(true, `AI 正在深度閱讀 ${selectedIds.length} 篇文獻...`);
        
        fetch('/api/study/compare', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ pid: pid, paper_ids: selectedIds })
        })
        .then(r => r.json())
        .then(res => {
            this.setLoading(false);
            console.log('[StudyCore] Matrix API response:', res);
            if (res.data && Array.isArray(res.data.comparisons)) {
                if (!res.ok) this.showToast(res.error || '部分比較未完成；請核對失敗項目。', 'error');
                console.log('[StudyCore] Matrix data received:', res.data);
                this.cacheMatrix(res.data, res.matrix_id || null);
                if (window.studyView) window.studyView.renderMatrix(res.data);
                this.currentLoadedMatrixId = res.matrix_id || null;
                this.currentLoadedMatrixName = (res.display_name || '').trim() || this.currentLoadedMatrixId || '';
                this.loadMatrixHistory();
                if (res.matrix_id && res.saved) {
                    this.showToast('比較表已保存，之後可在「比較紀錄」再打開。', 'success');
                }
                if (window.studyView && typeof window.studyView.setDisplayMode === 'function') {
                    window.studyView.setDisplayMode('matrix');
                }
            } else {
                console.error('[StudyCore] Matrix generation failed:', res.error);
                RtUI.notify("生成失敗: " + (res.error || "Unknown Error"));
            }
        })
        .catch(err => {
            this.setLoading(false);
            console.error('[StudyCore] Network error:', err);
            RtUI.notify("網絡錯誤: " + err);
        });
    }

    initMatrixHistory() {
        const historyTabBtn = document.getElementById('btn-tab-history');
        if (historyTabBtn) {
            historyTabBtn.addEventListener('shown.bs.tab', () => this.loadMatrixHistory());
        }
        this.loadMatrixHistory();
    }

    loadMatrixHistory() {
        const pid = this.resolvePidRuntime();
        if (!pid) return;
        const container = document.getElementById('historyListContainer');
        if (!container) return;

        container.innerHTML = '<div class="text-secondary small py-2"><div class="spinner-border spinner-border-sm me-2"></div>載入中…</div>';
        fetch(`/api/study/${pid}/matrix/history`)
            .then(r => r.json())
            .then(res => {
                if (!res.ok) {
                    container.innerHTML = `<div class="text-danger small">載入失敗：${this.escapeHtml(res.msg || '請重新整理')}</div>`;
                    return;
                }

                const rows = Array.isArray(res.history) ? res.history : [];
                if (!rows.length) {
                    container.innerHTML = '<div class="text-secondary small"><i class="bi bi-info-circle me-1"></i> 暫無記錄</div>';
                    return;
                }

                let html = '<div class="list-group list-group-flush">';
                rows.forEach((item) => {
                    const matrixIdJs = this.escapeJs(item.matrix_id);
                    // R7：列出全部論文（第一篇是基準），不再只顯示前兩篇
                    const papers = Array.isArray(item.paper_titles) ? item.paper_titles.filter(Boolean) : [];
                    const count = Number(item.paper_count) || papers.length;
                    const p1 = this.escapeHtml(papers[0] || '（未記錄）');
                    const others = papers.slice(1).map(x => this.escapeHtml(x));
                    const created = this.escapeHtml(item.created_at || '');
                    const criteria = this.escapeHtml(item.criteria || 'General');
                    const displayName = this.escapeHtml(item.display_name || item.matrix_id || criteria);
                    const isLegacy = !!item.is_legacy;
                    const activeClass = (item.matrix_id === this.currentLoadedMatrixId) ? 'active' : '';
                    html += `
                        <div class="list-group-item ${activeClass}">
                            <div class="d-flex justify-content-between align-items-start gap-2">
                                <button class="btn btn-link text-start text-decoration-none flex-grow-1 p-0"
                                        onclick="window.studyCore.loadMatrixRecord('${matrixIdJs}')">
                                    <div class="fw-bold small text-dark">${displayName}</div>
                                    <div class="small text-muted text-truncate">${criteria}</div>
                                    <div class="small text-muted text-truncate" title="${p1}">基準：${p1}</div>
                                    <div class="small text-muted" data-matrix-history-count="${count}">比較：${others.length ? others.join('；') : '（未記錄）'}（共 ${count} 篇）</div>
                                    <div class="small text-secondary mt-1">${created}</div>
                                </button>
                                <div class="btn-group btn-group-sm ms-2" role="group">
                                    <button class="btn btn-outline-secondary"
                                            title="${isLegacy ? '舊版記錄不支援改名' : '改名'}"
                                            ${isLegacy ? 'disabled' : ''}
                                            onclick="window.studyCore.renameMatrixRecord('${matrixIdJs}')">
                                        <i class="bi bi-pencil"></i>
                                    </button>
                                    <button class="btn btn-outline-danger"
                                            title="刪除"
                                            onclick="window.studyCore.deleteMatrixRecord('${matrixIdJs}')">
                                        <i class="bi bi-trash"></i>
                                    </button>
                                </div>
                            </div>
                        </div>`;
                });
                html += '</div>';
                container.innerHTML = html;
            })
            .catch(err => {
                container.innerHTML = `<div class="text-danger small">Net Error: ${this.escapeHtml(err)}</div>`;
            });
    }

    loadMatrixRecord(matrixId) {
        const pid = this.resolvePidRuntime();
        if (!pid || !matrixId) return;
        fetch(`/api/study/${pid}/matrix/${matrixId}`)
            .then(r => r.json())
            .then(res => {
                if (!res.ok || !res.record || !res.record.data) {
                    this.showToast('載入矩陣記錄失敗', 'error');
                    return;
                }
                const loadedId = res.record.matrix_id || matrixId;
                const loadedName = (res.record.display_name || '').trim() || loadedId;
                this.cacheMatrix(res.record.data, loadedId);
                this.currentLoadedMatrixId = loadedId;
                this.currentLoadedMatrixName = loadedName;
                if (window.studyView) window.studyView.renderMatrix(res.record.data);
                const titleEl = document.getElementById('matrix-title');
                if (titleEl) titleEl.innerText = `已載入記錄: ${loadedName}`;
                if (window.studyView && typeof window.studyView.setDisplayMode === 'function') {
                    window.studyView.setDisplayMode('matrix');
                }
                this.loadMatrixHistory();
                this.showToast('已載入歷史比較矩陣', 'info');
            })
            .catch(err => {
                console.error('[StudyCore] Load matrix record failed:', err);
                this.showToast('載入矩陣記錄失敗', 'error');
            });
    }

    loadLatestMatrix(attempt = 0, options = {}) {
        const pid = this.resolvePidRuntime();
        if (!pid) return;
        const switchMode = options.switchMode !== false;
        const silentWhenMissing = options.silentWhenMissing !== false;
        let status = 0;
        fetch(`/api/study/${pid}/matrix/latest`)
            .then(r => { status = r.status; return r.json(); })
            .then(res => {
                if (!res.ok || !res.record || !res.record.data) {
                    // 404「沒有矩陣」是確定的答案，不是暫時錯誤；只有 5xx 才重試（舊版每次都多打 3 次 404）。
                    if (status >= 500 && attempt < 3) {
                        setTimeout(() => this.loadLatestMatrix(attempt + 1, options), 300 * (attempt + 1));
                    } else if (!silentWhenMissing) {
                        this.showToast('目前沒有可載入的矩陣記錄', 'warning');
                    }
                    return;
                }
                const loadedId = res.record.matrix_id || null;
                const loadedName = (res.record.display_name || '').trim() || loadedId || '';
                this.cacheMatrix(res.record.data, loadedId);
                this.currentLoadedMatrixId = loadedId;
                this.currentLoadedMatrixName = loadedName;
                if (window.studyView && typeof window.studyView.renderMatrix === 'function') {
                    window.studyView.renderMatrix(res.record.data);
                } else {
                    // In rare race conditions, retry once after StudyView is ready.
                    setTimeout(() => {
                        if (window.studyView && typeof window.studyView.renderMatrix === 'function') {
                            window.studyView.renderMatrix(res.record.data);
                        }
                    }, 120);
                }
                const titleEl = document.getElementById('matrix-title');
                if (titleEl) titleEl.innerText = `已載入最近比較: ${loadedName || ''}`;
                if (switchMode && window.studyView && typeof window.studyView.setDisplayMode === 'function') {
                    window.studyView.setDisplayMode('matrix');
                }
                this.loadMatrixHistory();
            })
            .catch(err => {
                console.warn('[StudyCore] loadLatestMatrix failed:', err);
                if (attempt < 3) {
                    setTimeout(() => this.loadLatestMatrix(attempt + 1, options), 300 * (attempt + 1));
                } else if (!silentWhenMissing) {
                    this.showToast('載入最近矩陣失敗', 'error');
                }
            });
    }

    cacheMatrix(data, matrixId = null) {
        const pid = this.resolvePidRuntime();
        if (!pid) return;
        const key = `study_matrix_cache_${pid}`;
        try {
            localStorage.setItem(key, JSON.stringify({
                matrixId: matrixId,
                updatedAt: new Date().toISOString(),
                data: data,
            }));
            this.matrixCacheKey = key;
        } catch (err) {
            console.warn('[StudyCore] cacheMatrix failed:', err);
        }
    }

    restoreMatrixFromCache() {
        const pid = this.resolvePidRuntime();
        if (!pid) return;
        const key = `study_matrix_cache_${pid}`;
        this.matrixCacheKey = key;
        try {
            const raw = localStorage.getItem(key);
            if (!raw) return;
            const cached = JSON.parse(raw);
            if (!cached || !cached.data) return;
            this.currentLoadedMatrixId = cached.matrixId || null;
            this.currentLoadedMatrixName = cached.matrixId || '';
            if (window.studyView && typeof window.studyView.renderMatrix === 'function') {
                window.studyView.renderMatrix(cached.data);
            }
            const titleEl = document.getElementById('matrix-title');
            if (titleEl) titleEl.innerText = `已還原快取矩陣: ${cached.matrixId || ''}`;
        } catch (err) {
            console.warn('[StudyCore] restoreMatrixFromCache failed:', err);
        }
    }

    async renameMatrixRecord(matrixId) {
        const pid = this.resolvePidRuntime();
        if (!pid || !matrixId) return;
        if (String(matrixId).startsWith('legacy::')) {
            this.showToast('Legacy 記錄不支援改名', 'warning');
            return;
        }
        const currentName = this.currentLoadedMatrixId === matrixId ? this.currentLoadedMatrixName : matrixId;
        const displayName = await RtUI.prompt('新的矩陣名稱：', {title: '重新命名比較矩陣', defaultValue: currentName || matrixId, confirmLabel: '儲存'});
        if (displayName === null) return;
        const trimmed = String(displayName || '').trim();
        if (!trimmed) {
            this.showToast('名稱不可為空', 'warning');
            return;
        }
        fetch(`/api/study/${pid}/matrix/${encodeURIComponent(matrixId)}/rename`, {
            method: 'PATCH',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({display_name: trimmed})
        })
            .then(r => r.json())
            .then(res => {
                if (!res.ok) {
                    this.showToast(`改名失敗: ${res.msg || 'unknown error'}`, 'error');
                    return;
                }
                if (this.currentLoadedMatrixId === matrixId) {
                    this.currentLoadedMatrixName = trimmed;
                    const titleEl = document.getElementById('matrix-title');
                    if (titleEl) titleEl.innerText = `已載入記錄: ${trimmed}`;
                }
                this.loadMatrixHistory();
                this.showToast('記錄名稱已更新', 'success');
            })
            .catch(err => {
                this.showToast(`改名失敗: ${err}`, 'error');
            });
    }

    async deleteMatrixRecord(matrixId) {
        const pid = this.resolvePidRuntime();
        if (!pid || !matrixId) return;
        if (!(await RtUI.confirm(`要刪除比較矩陣「${matrixId}」嗎？刪除後無法復原。`, {title: '刪除比較矩陣', confirmLabel: '刪除', danger: true}))) return;
        fetch(`/api/study/${pid}/matrix/${encodeURIComponent(matrixId)}`, {
            method: 'DELETE'
        })
            .then(r => r.json())
            .then(res => {
                if (!res.ok) {
                    this.showToast(`刪除失敗: ${res.msg || 'unknown error'}`, 'error');
                    return;
                }
                const deletedCurrent = this.currentLoadedMatrixId === matrixId;
                if (deletedCurrent) {
                    this.currentLoadedMatrixId = null;
                    this.currentLoadedMatrixName = '';
                }
                this.loadMatrixHistory();
                this.showToast('矩陣記錄已刪除', 'success');
                if (deletedCurrent) {
                    this.loadLatestMatrix(0, {switchMode: true, silentWhenMissing: true});
                }
            })
            .catch(err => {
                this.showToast(`刪除失敗: ${err}`, 'error');
            });
    }

    setLoading(isLoading, msg) {
        this.isLoading = isLoading;
        const matrixContainer = document.getElementById('matrixContainer');
        const titleEl = document.getElementById('matrix-title');
        
        if (isLoading) {
            if (titleEl) titleEl.innerText = "比較中…";
            if (matrixContainer) {
                matrixContainer.innerHTML = `
                <div class="d-flex flex-column align-items-center justify-content-center h-100 text-primary" role="status">
                    <div class="spinner-border" style="width: 3rem; height: 3rem;" aria-hidden="true"></div>
                    <div class="mt-3 fw-bold fs-5">AI 正在比較文獻</div>
                    <div class="small text-muted mt-2">${this.escapeHtml(msg)}</div>
                </div>`;
            }
        } else {
            if (titleEl) titleEl.innerText = "文獻比較表";
        }
    }

    escapeHtml(text) {
        // Fix 6：結果也會放進屬性值（title、aria-label），引號一定要跳脫；只轉 innerHTML 會留下 " 和 '。
        return String(text ?? '').replace(/[&<>"']/g,
            (c) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
    }

    escapeJs(text) {
        return String(text ?? '').replace(/\\/g, '\\\\').replace(/'/g, "\\'");
    }

    // Toast 通知系統
    showToast(message, type = 'info') {
        // 確保容器存在
        let container = document.getElementById('toastContainer');
        if (!container) {
            const html = '<div class="position-fixed bottom-0 end-0 p-3" style="z-index: 11"><div id="toastContainer"></div></div>';
            document.body.insertAdjacentHTML('beforeend', html);
            container = document.getElementById('toastContainer');
        }
        
        const id = 'toast-' + Date.now();
        const bgClass = {
            'success': 'bg-success',
            'error': 'bg-danger',
            'warning': 'bg-warning',
            'info': 'bg-info'
        }[type] || 'bg-secondary';
        
        const html = `
            <div id="${id}" class="toast align-items-center text-white ${bgClass} border-0" role="alert">
                <div class="d-flex">
                    <div class="toast-body">${this.escapeHtml(message)}</div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto"
                            data-bs-dismiss="toast" aria-label="關閉提示"></button>
                </div>
            </div>
        `;
        
        container.insertAdjacentHTML('beforeend', html);
        const toastEl = document.getElementById(id);
        const toast = new bootstrap.Toast(toastEl, {delay: 3000});
        toast.show();
        
        toastEl.addEventListener('hidden.bs.toast', () => toastEl.remove());
    }
}
