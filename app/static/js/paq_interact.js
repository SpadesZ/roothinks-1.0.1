// Roothinks source maintenance contract
// 檔案路徑: app/static/js/paq_interact.js
// 模組定位: 瀏覽器互動層；把頁面元件、目前 PID 與後端 API/Socket 狀態同步。
// 主要責任: 處理 PAQ refinement/fresh-run 輸入與回應渲染，防止重複送出及不安全 HTML。
// 上下游: Jinja template 建立 DOM 與初始 PID；本檔呼叫 /api、Socket.IO 或鄰接前端 controller 後更新可見狀態。
// 維護邊界: 前端狀態不是授權來源；外部文字必須 escape/sanitize，非同步回應須核對目前 PID/使用者後才能套用。
// 驗證: node --check app/static/js/paq_interact.js
/* 路徑(./app/static/js/paq_interact.js) #版本 v4.3（證據檢查：離開提醒改由 setDirty 只在未儲存時掛上；存檔鈕改用 addEventListener） v4.2（Fix 9 r3f H1：白話的「儲存分類軸」只存檔不跑模型、Ctrl+S、離開提醒；「AI 依我的修改優化」改回真的 AI 補強並先預覽） v4.1（r3a M4：立方體失敗依原因顯示白話訊息） #更版時間 20261222 */
/* v4.0（Round 3）：打字或增刪標籤不再默默鎖住「AI 全新生成」；全新生成一律先預覽、採用後可復原。 */
/**
 * ==================================================================================
 * Roothinks-PAQ Panel Interaction Controller 從paq_interact.js v3.4拆分(1045行→3檔案)
 * ==================================================================================
 * [v3.6 Critical Fix — 動態按鈕與純存檔通道]
 * 1. 新增: renderTaxonomyUI 內動態生成 "+ Add Tag" 按鈕，防止按鈕因 HTML 重繪而消失。
 * 2. 新增: saveManualTaxonomy() 專屬存檔通道（Fix 9 起由「儲存分類軸」按鈕觸發，不再攔截 AI 按鈕、不再自動生成立方體）。
 * 3. 修正: runCubeTask 中傳送的 payload 參數精準校正為 labels 與 tags。
 * * [v0.1 Critical Fix — CubeRenderer 函式簽名修正]
 * cube_renderer.js v1.4 的 renderVoxels 期望 2 個參數: renderVoxels(containerId, { voxels: [...], axis_labels: {...} })
 * v3.4 原始碼 (L629) 誤傳 3 個參數:
 * renderVoxels(containerId, voxelArray, labelsObj)
 * 導致 Cube 渲染靜默失敗 (第二參數被當作整個 config，axis_labels 丟失)
 * 修正位置: runCubeTask() 內的 CubeRenderer.renderVoxels 呼叫
 *
 * 負責三個工作面板的互動邏輯：
 * 1. 任務一：分類生成 (Task 1: Taxonomy Generation) — Section 4
 * 2. 任務二：Cube 生成 (Task 2: Cube Generation) — Section 5
 * 3. 任務二 A：Co-Pilot 聊天 (Task 2A: Chat) — Section 6
 *
 * 依賴關係 (Dependencies):
 * - 全域變數: currentPid, localTaxonomy, taxonomyDirty, chatSessionHistory
 * (宣告於 paq_initial.js)
 * - 函式: setDirty(), toggleLoading() (定義於 paq_initial.js)
 * - 外部: CubeRenderer (cube_renderer.js v1.4)
 */

function escapeHtml(value) {
    return String(value ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

// ==================================================================================
// [v3.6 New] 事件攔截器與防呆 UI 鎖定機制
// ==================================================================================
document.addEventListener('DOMContentLoaded', () => {
    // Fix 9（審查 r3f H1）：舊版把「AI 依我的修改優化」攔截成「存檔＋自動生成立方體」，手寫分類軸沒有真正的存檔。
    // 現在存檔是白話的「儲存分類軸」（#btn-tax-save，Ctrl+S 也可以），AI 按鈕回到真的 AI 補強（先預覽）。
    // 點擊在這裡接上，不用模板裡的 inline onclick（嚴格的 CSP 會擋 inline 事件處理；EVIDENCE.md §RT-R3F-H1）。
    document.getElementById('btn-tax-save')?.addEventListener('click', saveManualTaxonomy);

    // 使用者打字只標記「有未儲存修改」。Round 3 起「AI 全新生成」一律先預覽、按採用才取代（可復原），
    // 不再偷偷把按鈕鎖起來（舊版鎖了又沒說原因，使用者以為壞掉）。
    ['x', 'y', 'z'].forEach(axis => {
        const input = document.getElementById(`label-${axis}`);
        if (input) {
            input.addEventListener('input', () => setDirty(true));
        }
    });

    // Ctrl+S／Cmd+S：存分類軸（不打開瀏覽器的「另存網頁」）。只在存檔鈕看得到、可以按時接手。
    document.addEventListener('keydown', (e) => {
        if (!(e.ctrlKey || e.metaKey) || e.altKey || String(e.key).toLowerCase() !== 's') return;
        const btn = document.getElementById('btn-tax-save');
        if (!btn || btn.disabled || btn.offsetParent === null) return;
        e.preventDefault();
        saveManualTaxonomy();
    });

    // 離開提醒（手寫的分類軸還沒存就離開時瀏覽器先問）由 paq_initial.js 的 setDirty 掛上與拿掉，
    // 只在有未儲存的修改時存在（EVIDENCE.md §RT-R3F-H1）。
});

// ==================================================================================
// 4. 任務一：分類生成 (Task 1: Taxonomy Generation)
// ==================================================================================
/**
 * 渲染 Taxonomy UI
 * 將 localTaxonomy.axis_tags 的資料轉為 HTML List
 */
function renderTaxonomyUI() {
    const axes = ['x', 'y', 'z'];
    // R3b L2：正式研究（或沒有編輯權）的分類軸是固定的，重新渲染時不能再長出 × 與「新增項目」。
    const fixed = typeof paqProjectState !== 'undefined'
        && (paqProjectState.status === 'formal' || paqProjectState.canEdit === false);
    
    axes.forEach(axis => {
        const list = document.getElementById(`list-${axis}`);
        if (!list) return;
        
        list.innerHTML = ''; // 清空列表
        
        const tags = localTaxonomy.axis_tags[axis] || [];
        
        tags.forEach((tag, idx) => {
            const li = document.createElement('li');
            li.className = 'list-group-item d-flex justify-content-between align-items-center px-2 py-1 border-0 bg-transparent';
            
            // 處理標籤內容 (換行轉 <br>)
            const displayTag = typeof tag === 'string'
                ? escapeHtml(tag).replace(/\n/g, '<br>')
                : escapeHtml(tag);
            
            li.innerHTML = `
                <span class="badge bg-light text-dark border text-wrap text-start shadow-sm" style="max-width: 90%; font-weight: normal;">
                    ${displayTag}
                </span>
                ${fixed ? '' : `<button type="button" class="btn btn-link btn-sm p-0 ms-1 text-danger remove-tag-icon" onclick="removeTag('${axis}', ${idx})" title="刪除這個項目" aria-label="刪除這個項目"><i class="bi bi-x" aria-hidden="true"></i></button>`}
            `;
            list.appendChild(li);
        });

        if (fixed) return;
        // [v3.6 Critical Fix] 動態注入新增按鈕，確保它永遠存在於列表最下方
        const addBtnLi = document.createElement('li');
        addBtnLi.className = 'list-group-item px-2 py-1 border-0 bg-transparent text-center mt-2';
        addBtnLi.innerHTML = `
            <button class="btn btn-sm btn-outline-secondary w-100" onclick="createTag('${axis}')" style="border-style: dashed;">
                <i class="bi bi-plus-circle" aria-hidden="true"></i> 新增項目
            </button>
        `;
        list.appendChild(addBtnLi);
    });
}

/**
 * 手動建立 Tag (透過 Prompt)
 * @param {string} axis - 'x', 'y', 'z'
 */
async function createTag(axis) {
    const val = await RtUI.prompt(`新增 ${axis.toUpperCase()} 軸的標籤：`, {title: '新增標籤', confirmLabel: '新增'});
    
    if (val && val.trim() !== '') {
        if (!localTaxonomy.axis_tags[axis]) {
            localTaxonomy.axis_tags[axis] = [];
        }
        
        localTaxonomy.axis_tags[axis].push(val.trim());
        
        renderTaxonomyUI();
        setDirty(true); 
    }
}

/**
 * 移除 Tag
 * @param {string} axis 
 * @param {number} idx 
 */
async function removeTag(axis, idx) {
    if (await RtUI.confirm('要移除這個標籤嗎？', {title: '移除標籤', confirmLabel: '移除', danger: true})) {
        if (localTaxonomy.axis_tags[axis]) {
            localTaxonomy.axis_tags[axis].splice(idx, 1);
            renderTaxonomyUI();
            setDirty(true); 
        }
    }
}

/**
 * [Core Logic] 收集當前 DOM 上的資料
 */
function collectCurrentData() {
    const dx = document.getElementById('label-x');
    const dy = document.getElementById('label-y');
    const dz = document.getElementById('label-z');
    
    if(dx) localTaxonomy.axis_labels.x = dx.value.trim();
    if(dy) localTaxonomy.axis_labels.y = dy.value.trim();
    if(dz) localTaxonomy.axis_labels.z = dz.value.trim();
    
    return localTaxonomy;
}

/**
 * 「儲存分類軸」（Fix 9，審查 r3f H1）：只把畫面上手寫的三個軸與標籤存到伺服器，然後說「已儲存」。
 * 不呼叫任何模型、不自動生成立方體（舊版存檔後偷偷跑 task_2cubegen，又沒有任何「已儲存」的回饋）。
 */
let _taxSaving = false;
async function saveManualTaxonomy() {
    if (_taxSaving) return;
    const btnSave = document.getElementById('btn-tax-save');
    _taxSaving = true;
    if (btnSave) btnSave.disabled = true;
    setTaxSaveStatus('saving');
    try {
        await _persistTaxonomy(collectCurrentData());
        setDirty(false, true);
        RtUI.notify('已儲存分類軸。下一步：按「生成研究立方體」，或確認無誤後轉成正式研究。', 'success', {placement: 'bottom-start'});
    } catch (e) {
        console.warn('[PAQ] save taxonomy failed', e);
        setTaxSaveStatus('error', e.message);
        RtUI.notify('分類軸沒有存成功：' + e.message + '。你寫的內容還在畫面上，可以再按一次「儲存分類軸」。', 'danger');
    } finally {
        _taxSaving = false;
        if (btnSave) btnSave.disabled = false;
    }
}

/**
 * [Round 3 U6] 全新生成：先預覽，使用者按「採用」才存檔。
 * 舊版直接覆蓋使用者手動修改的軸向與標籤，只靠瀏覽器原生確認框擋。現在後端 preview=true 不存檔，
 * 這裡顯示「目前 vs AI 新版」對照，提供 採用／捨棄／再試一次；採用後還可以在提示條上按「復原」。
 */
function _taxSnapshot() {
    const cur = collectCurrentData();
    return JSON.parse(JSON.stringify({ axis_labels: cur.axis_labels || {}, axis_tags: cur.axis_tags || {} }));
}

function _applyTaxonomy(data) {
    localTaxonomy.axis_labels = Object.assign({}, data.axis_labels || {});
    localTaxonomy.axis_tags = Object.assign({}, data.axis_tags || {});
    ['x', 'y', 'z'].forEach(axis => {
        const el = document.getElementById(`label-${axis}`);
        if (el) el.value = localTaxonomy.axis_labels[axis] || '';
    });
    renderTaxonomyUI();
}

async function _persistTaxonomy(data) {
    const res = await fetch('/api/paq/save_taxonomy', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ pid: currentPid, labels: data.axis_labels || {}, tags: data.axis_tags || {} })
    });
    let body = {};
    try { body = await res.json(); } catch (e) { /* 非 JSON 回應 */ }
    if (!res.ok || !body.success) {
        throw new Error(body.message || `伺服器回應 ${res.status}`);
    }
}

function _hideTaxonomyPreview() {
    const box = document.getElementById('taxonomy-preview');
    if (box) { box.classList.add('d-none'); box.innerHTML = ''; }
    ['btn-tax-fresh', 'btn-tax-refine'].forEach(id => {
        const b = document.getElementById(id);
        if (b) b.disabled = false;
    });
}

function _previewAxisBlock(axis, before, after) {
    const wrap = document.createElement('div');
    wrap.className = 'border rounded p-2 mb-2 bg-white';
    const h = document.createElement('div');
    h.className = 'fw-bold small mb-1';
    h.textContent = `${axis.toUpperCase()} 軸`;
    wrap.appendChild(h);
    const grid = document.createElement('div');
    grid.className = 'row g-2 small';
    [['目前', before], ['AI 新版', after]].forEach(([title, side]) => {
        const col = document.createElement('div');
        col.className = 'col-6';
        const t = document.createElement('div');
        t.className = 'text-muted';
        t.textContent = title;
        const label = document.createElement('div');
        label.className = 'fw-semibold text-break';
        label.textContent = (side.axis_labels || {})[axis] || '（空白）';
        const tags = document.createElement('div');
        tags.className = 'text-break';
        tags.textContent = ((side.axis_tags || {})[axis] || []).join('、') || '（沒有標籤）';
        col.appendChild(t); col.appendChild(label); col.appendChild(tags);
        grid.appendChild(col);
    });
    wrap.appendChild(grid);
    return wrap;
}

function showTaxonomyPreview(data, mode = 'fresh') {
    const box = document.getElementById('taxonomy-preview');
    if (!box) return;
    const before = _taxSnapshot();
    box.innerHTML = '';
    const title = document.createElement('div');
    title.className = 'fw-bold mb-1';
    title.textContent = mode === 'refine'
        ? 'AI 依你寫的內容補強了三個軸向（還沒有套用）'
        : 'AI 產生了新的三個軸向（還沒有套用）';
    const hint = document.createElement('div');
    hint.className = 'small text-muted mb-2';
    hint.textContent = '比較後再決定：採用會取代目前的軸向與標籤（之後仍可復原）；捨棄則保留你原本的內容。';
    box.appendChild(title);
    box.appendChild(hint);
    ['x', 'y', 'z'].forEach(axis => box.appendChild(_previewAxisBlock(axis, before, data)));
    const acts = document.createElement('div');
    acts.className = 'd-flex gap-2 flex-wrap';
    const mk = (label, cls, fn, id) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = `btn btn-sm ${cls}`;
        b.textContent = label;
        b.id = id;
        b.addEventListener('click', fn);
        acts.appendChild(b);
        return b;
    };
    const accept = mk('採用 AI 新版', 'btn-primary', async () => {
        accept.disabled = true;
        try {
            await _persistTaxonomy(data);
            _applyTaxonomy(data);
            setDirty(false, true);
            if (typeof CubeRenderer !== 'undefined') CubeRenderer.clear('cube-container');
            _hideTaxonomyPreview();
            RtUI.notify('已採用 AI 新版的軸向。下一步：按「生成研究立方體」。', 'success', {
                action: { label: '復原', onClick: async () => {
                    try {
                        await _persistTaxonomy(before);
                        _applyTaxonomy(before);
                        setDirty(false, true);
                        RtUI.notify('已復原為原本的軸向。', 'success');
                    } catch (e) {
                        RtUI.notify('復原失敗：' + e.message + '。你原本的內容仍顯示在畫面上，可以按「儲存分類軸」再存一次。', 'danger');
                        setDirty(true);
                    }
                } },
                // r3a L3：右上角是「轉成正式研究」，提示放左下角才不會蓋住它。
                placement: 'bottom-start'
            });
        } catch (e) {
            accept.disabled = false;
            RtUI.notify('採用失敗：' + e.message + '。目前的內容沒有被改動，請再按一次「採用」。', 'danger');
        }
    }, 'btn-tax-preview-accept');
    mk('捨棄', 'btn-outline-secondary', () => {
        _hideTaxonomyPreview();
        RtUI.notify('已捨棄 AI 新版，保留你原本的內容。', 'info');
    }, 'btn-tax-preview-discard');
    mk('再試一次', 'btn-outline-primary', () => runFreshPreview(mode), 'btn-tax-preview-retry');
    box.appendChild(acts);
    box.classList.remove('d-none');
    accept.focus();
}

async function runFreshPreview(mode = 'fresh') {
    const refine = mode === 'refine';
    const btnFresh = document.getElementById('btn-tax-fresh');
    const btnRefine = document.getElementById('btn-tax-refine');
    const loading = document.getElementById('loading-taxonomy');
    if (btnFresh) btnFresh.disabled = true;
    if (btnRefine) btnRefine.disabled = true;
    if (loading) loading.classList.remove('d-none');
    try {
        const res = await fetch('/api/paq/run_task', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ pid: currentPid, task_id: 'task_1paqswot', input_data: refine
                ? { mode: 'refine', preview: true, user_edits: _taxSnapshot() }
                : { mode: 'fresh', preview: true } })
        });
        let result = {};
        try { result = await res.json(); } catch (e) { /* 非 JSON */ }
        if (!res.ok || !result.success || !result.data) {
            throw new Error(result.message || `伺服器回應 ${res.status}`);
        }
        showTaxonomyPreview({
            axis_labels: result.data.axis_labels || result.data.axis_definitions || {},
            axis_tags: result.data.axis_tags || {}
        }, mode);
    } catch (e) {
        console.warn('[PAQ] taxonomy preview failed', mode, e);
        RtUI.notify((refine ? 'AI 優化失敗：' : 'AI 全新生成失敗：') + e.message + '。你目前的內容沒有被改動，可以稍後再試。', 'danger');
        _hideTaxonomyPreview();
    } finally {
        if (loading) loading.classList.add('d-none');
    }
}

/**
 * 執行 Taxonomy 生成任務 (支援雙模式)
 */
async function runTaxonomyTask(mode = 'fresh') {
    if (mode === 'fresh') {
        return runFreshPreview('fresh');
    }
    if (mode === 'refine') {
        // Fix 9（審查 r3f H1）：真的 AI 補強（帶你寫的內容），和全新生成一樣先預覽、按採用才存。
        const data = collectCurrentData();
        if (!data.axis_labels.x && !data.axis_labels.y) {
            if (!(await RtUI.confirm('目前的軸向名稱還是空的。建議先寫下一些想法，AI 才有東西可以優化。仍要繼續嗎？', {title: 'AI 優化', confirmLabel: '仍要優化'}))) return;
        }
        return runFreshPreview('refine');
    }
    const btnFresh = document.getElementById('btn-tax-fresh');
    const btnRefine = document.getElementById('btn-tax-refine');
    const loading = document.getElementById('loading-taxonomy');

    if (mode === 'refine') {
        const data = collectCurrentData();
        if (!data.axis_labels.x && !data.axis_labels.y) {
             if (!(await RtUI.confirm('目前的軸向名稱還是空的。建議先寫下一些想法，AI 才有東西可以優化。仍要繼續嗎？', {title: 'AI 優化', confirmLabel: '仍要優化'}))) return;
        }
    }

    if(btnFresh) btnFresh.disabled = true;
    if(btnRefine) btnRefine.disabled = true;
    if(loading) loading.classList.remove('d-none');

    try {
        let payload = {
            pid: currentPid,
            task_id: 'task_1paqswot',
            input_data: { mode: mode }
        };

        if (mode === 'refine') {
            const currentData = collectCurrentData();
            payload.input_data.user_edits = {
                axis_labels: currentData.axis_labels,
                axis_tags: currentData.axis_tags
            };
        }

        const res = await fetch('/api/paq/run_task', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(payload)
        });
        
        const result = await res.json();
        
        if (result.success && result.data) {
            const newLabels = result.data.axis_labels || result.data.axis_definitions || {};
            const newTags = result.data.axis_tags || {};

            localTaxonomy.axis_labels = newLabels;
            localTaxonomy.axis_tags = newTags;
            
            ['x', 'y', 'z'].forEach(axis => {
                const el = document.getElementById(`label-${axis}`);
                if(el) el.value = localTaxonomy.axis_labels[axis] || '';
            });
            
            renderTaxonomyUI();
            setDirty(false);
            
            if (typeof CubeRenderer !== 'undefined') CubeRenderer.clear('cube-container');

        } else {
            throw new Error(result.message || 'Unknown error from LLM');
        }

    } catch (e) {
        console.error(e);
        RtUI.notify('AI 生成失敗: ' + e.message);
    } finally {
        if(btnFresh) btnFresh.disabled = false;
        if(btnRefine) btnRefine.disabled = false;
        if(loading) loading.classList.add('d-none');
    }
}
// ==================================================================================
// 5. 任務二：Cube 生成 (Task 2: Cube Generation)
// ==================================================================================
async function runCubeTask() {
    const btn = document.getElementById('btn-run-cube');
    const loading = document.getElementById('loading-cube');
    const containerId = 'cube-container';

    if (typeof CubeRenderer !== 'undefined') {
        CubeRenderer.clear(containerId);
    }
    showCubeError('');

    if(btn) btn.disabled = true;
    if(loading) loading.classList.remove('d-none');

    try {
        const currentData = collectCurrentData();

        const tx = currentData.axis_tags.x || [];
        const ty = currentData.axis_tags.y || [];
        const tz = currentData.axis_tags.z || [];

        if (tx.length === 0 || ty.length === 0 || tz.length === 0) {
            showCubeError('三個軸都要至少有一個分類標籤，才能生成研究立方體。請先完成「步驟 1：研究分類軸」。');
            return;
        }

        let res;
        try {
            res = await fetch('/api/paq/run_task', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    pid: currentPid,
                    task_id: 'task_2cubegen',
                    input_data: {
                        labels: currentData.axis_labels,
                        tags: currentData.axis_tags
                    }
                })
            });
        } catch (_networkErr) {
            showCubeError('連不上伺服器，請確認網路連線後再按一次「生成研究立方體」。');
            return;
        }

        // Round 3 review a M4：伺服器會依原因給白話訊息（格式不對／AI 沒回應／分類不完整）；
        // 不再一律說「可能是 AI 運算逾時」，也不顯示 HTTP 代碼。
        let result = null;
        try { result = await res.json(); } catch (_parseErr) { result = null; }

        if (res.ok && result && result.success && result.data && result.data.view_data) {
            if (typeof paqProjectState !== 'undefined') {
                paqProjectState.hasCube = true;
                // 正式研究只補生成一次（R3b M1）：之後架構固定，按鈕收起來。
                if (paqProjectState.status === 'formal' && btn) btn.classList.add('d-none');
            }
            if (typeof CubeRenderer !== 'undefined') {
                CubeRenderer.renderVoxels(containerId, {
                    voxels: result.data.view_data,
                    axis_labels: currentData.axis_labels
                });
            } else {
                showCubeError('畫立方體的元件沒有載入完成，請重新整理頁面後再試。');
            }
            return;
        }
        const msg = (result && typeof result.message === 'string' && result.error)
            ? result.message
            : '生成研究立方體時發生問題，請稍後再試。';
        showCubeError(msg);
    } finally {
        if(btn) btn.disabled = false;
        if(loading) loading.classList.add('d-none');
    }
}

/** 立方體區的錯誤槽（textContent，不經 innerHTML）；空字串表示清除。 */
function showCubeError(message) {
    const box = document.getElementById('cube-error');
    if (!box) {
        if (message) RtUI.notify(message);
        return;
    }
    box.textContent = message || '';
    box.classList.toggle('d-none', !message);
}

// ==================================================================================
// 6. 任務二 A：Co-Pilot 聊天 (Task 2A: Chat)
// ==================================================================================
async function sendChat() {
    const input = document.getElementById('chat-input');
    if (!input) return;
    
    const text = input.value.trim();
    if (!text) return;

    appendChatBubble('user', text);
    input.value = '';

    const loadingId = appendChatBubble('ai', '', true);

    try {
        const res = await fetch('/api/paq/run_task', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                pid: currentPid,
                task_id: 'task_2a_chat', 
                input_data: { 
                    user_input: text,
                    chat_history: chatSessionHistory 
                }
            })
        });
        const result = await res.json();
        
        removeChatBubble(loadingId);

        if (result.success && result.data && result.data.reply) {
            appendChatBubble('ai', result.data.reply);

            // 伺服器明說這一輪沒存下來時要講出來，不要讓使用者以為留著了。
            if (result.data.persisted === false) {
                appendChatBubble('ai', '（提醒：這一輪對話未能存檔，重新整理後會消失）');
            }

            chatSessionHistory.push({role: 'user', content: text});
            chatSessionHistory.push({role: 'assistant', content: result.data.reply});
            
            if (chatSessionHistory.length > 20) {
                chatSessionHistory = chatSessionHistory.slice(-20);
            }
        } else {
            appendChatBubble('ai', 'AI 這次沒有回覆：' + (result.message || '請稍後再試。'));
        }

    } catch (e) {
        removeChatBubble(loadingId);
        appendChatBubble('ai', 'Network Error: ' + e.message);
    }
}

function handleChatKey(e) {
    if (e.key === 'Enter') sendChat();
}

/**
 * 開啟頁面時把伺服器上的 PAQ 2A 對話讀回來。
 *
 * 在這之前 chatSessionHistory 純粹是瀏覽器變數：重新整理就沒了，
 * 而且伺服器上一筆都沒有（存檔那段程式寫在沒有呼叫端的 PaqCore.run_paq_task 裡）。
 * 見 docs/NOTES.md NOTE-021 隔壁的 NOTE-022。
 */
async function loadChatHistory() {
    if (!currentPid) return;
    const container = document.getElementById('chat-history');
    if (!container) return;

    try {
        const res = await fetch(`/api/paq/chat_history/${currentPid}?limit=40`);
        const result = await res.json();
        if (!result.success || !result.data || !Array.isArray(result.data.records)) return;

        chatSessionHistory = [];
        result.data.records.forEach(rec => {
            // 只認字串。舊格式若曾把 dict 寫進 ai 欄，寧可不顯示也不要印出 [object Object]。
            const userText = typeof rec.user === 'string' ? rec.user : '';
            const aiText = typeof rec.ai === 'string' ? rec.ai : '';
            if (userText) {
                appendChatBubble('user', userText);
                chatSessionHistory.push({role: 'user', content: userText});
            }
            if (aiText) {
                appendChatBubble('ai', aiText);
                chatSessionHistory.push({role: 'assistant', content: aiText});
            }
        });

        if (chatSessionHistory.length > 20) {
            chatSessionHistory = chatSessionHistory.slice(-20);
        }
    } catch (e) {
        console.warn('[Chat] 載入歷史對話失敗:', e);
    }
}

function appendChatBubble(role, text, isLoading=false) {
    const container = document.getElementById('chat-history');
    if (!container) return;

    const div = document.createElement('div');
    div.className = `chat-bubble ${role === 'user' ? 'user-bubble' : 'ai-bubble'}`;
    
    if (isLoading) {
        div.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Thinking...';
        div.id = 'chat-loading-' + Date.now();
    } else {
        div.innerHTML = escapeHtml(text).replace(/\n/g, '<br>');
    }
    
    container.appendChild(div);
    container.scrollTop = container.scrollHeight;
    
    return div.id;
}

function removeChatBubble(id) {
    if (!id) return;
    const el = document.getElementById(id);
    if (el) el.remove();
}
