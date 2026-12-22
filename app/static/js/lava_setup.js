// Roothinks source maintenance contract
// 檔案路徑: app/static/js/lava_setup.js
// 模組定位: 瀏覽器互動層；把頁面元件、目前 PID 與後端 API/Socket 狀態同步。
// 主要責任: 管理 LAVA runtime 設定表單、狀態顯示與安全文字渲染，不在前端保存秘密。
// 上下游: Jinja template 建立 DOM 與初始 PID；本檔呼叫 /api、Socket.IO 或鄰接前端 controller 後更新可見狀態。
// 維護邊界: 前端狀態不是授權來源；外部文字必須 escape/sanitize，非同步回應須核對目前 PID/使用者後才能套用。
// 驗證: node --check app/static/js/lava_setup.js
/* 路徑(./app/static/js/lava_setup.js) #版本 v0.12（Fix 9 r3f M1：key 不放進輸入框、只在輸入新 key 時送出，測試／取得模型用 conn_id 找存著的 key） v0.11（r3a M3：功能名稱對上伺服器 task id） #更版時間 20261222 */
/* [v0.9] 配對下拉選單把非生成模型（is_non_generative）關成 disabled，
 *   並讓 updateBinding 真的去看 /binding/update 的回應。
 *   原本這兩件都沒做：guardrail 模型照樣出現在選單，選下去後端就算擋了，
 *   畫面也只是靜靜地跳回舊值，使用者拿不到任何理由。
 *   對應後端 llm_routes.py v0.5。
 *   注意：lava_setup.html 的 <script src> 要一起 bump 版號，否則瀏覽器吃舊 JS。
 */
/* [MVP+Prototype Handoff Header]
 * 本檔案目前定位為 MVP/Prototype 實作；非最終產品級設計。
 * 對應規劃檔：CHANGE_PLAN_STUDY_FLOWB_2026-04-20.md
 * 與 LAVA 綁定流程與 CPU/runtime 設定調整相關，後續請由人類團隊接手做完整治理。
 */

document.addEventListener('DOMContentLoaded', () => {
    loadConnections();
    loadRuntimeCpuSettings();
    loadBindings();

    const saveCpuBtn = document.getElementById('btnSaveCpuCores');
    if (saveCpuBtn) {
        saveCpuBtn.addEventListener('click', () => saveRuntimeCpuSettings());
    }
    const saveWorkersBtn = document.getElementById('btnSaveFlowaWorkers');
    if (saveWorkersBtn) {
        saveWorkersBtn.addEventListener('click', () => saveFlowaWorkersSettings());
    }
});

function escapeHtml(value) {
    return String(value ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function escapeJsSingle(value) {
    return String(value ?? '').replace(/\\/g, '\\\\').replace(/'/g, "\\'");
}

// =========================================
// 1. Connection Logic (三階段狀態機與 CRUD)
// =========================================

// Round 3 U4：設定頁與確認框改用使用者看得懂的功能名稱；未知的 task id 原樣顯示。
const TASK_LABELS = {
    task_1paqswot: '題目分類軸（PAQ 步驟 1）',
    task_2cubegen: '研究立方體（PAQ 步驟 2）',
    task_2a_chat: 'PAQ AI 討論',
    task_3search: '文獻搜尋',
    task_3a_litchat: '文獻 AI 討論',
    // Round 3 review a M3：key 要跟伺服器的 task id 一致（原本 task_3b_scout／task_6_comparison 等對不上，畫面顯示原始代碼）。
    task_3b_scout: '文獻探勘 B（引用追蹤，角度一）',
    task_3c_scout: '文獻探勘 C（引用追蹤，角度二）',
    task_4cv: '論文版面解析（讀圖）',
    task_5interpret: '論文內容解讀',
    task_5b_reflow: '論文翻譯與重排',
    task_6_comparison: '讀文獻比較表',
    task_7_qachat: '讀文獻 AI 問答',
    task_8drafter: '寫論文 AI 起草',
    task_9visioner: '寫論文圖表建議',
    task_xtabulator: '寫論文表格整理',
    ptsc_t1: '實驗功能（研究團隊測試用）',
};
function taskLabel(taskId) {
    const key = String(taskId || '');
    return TASK_LABELS[key] || key;
}

async function loadConnections() {
    const container = document.getElementById('connection-list-container');
    container.innerHTML = ''; 

    try {
        const res = await fetch('/api/llm/connection/list');
        const data = await res.json();

        if (!data.success) {
            console.warn(data.message);
        }

        if (!data.connections || data.connections.length === 0) {
            container.innerHTML = '<div class="text-center text-muted py-3" id="empty-conn-msg">還沒有任何模型連線。請按「新增連線」。</div>';
        } else {
            // 動態賦予連續的視覺序號 (Visual ID)
            data.connections.forEach((conn, index) => {
                conn.visual_id = index + 1;
                renderConnection(container, conn);
            });
        }
        
        refreshBindingDropdowns(data.connections || []);

    } catch (e) {
        console.error(e);
        container.innerHTML = '<div class="text-danger p-3">載入失敗: ' + escapeHtml(e.message) + '</div>';
    }
}

async function createConnection() {
    try {
        const res = await fetch('/api/llm/connection/create', { method: 'POST' });
        const result = await res.json();
        
        if (result.success && result.connection) {
            const container = document.getElementById('connection-list-container');
            const emptyMsg = document.getElementById('empty-conn-msg');
            if (emptyMsg) emptyMsg.remove();
            
            // 新增時延續當前畫面的數量作為視覺序號
            result.connection.visual_id = container.children.length + 1;
            renderConnection(container, result.connection);
        } else {
            RtUI.notify('新增失敗: ' + (result.message || 'Unknown API format'));
            loadConnections();
        }
    } catch (e) {
        console.error('Create Error:', e);
        RtUI.notify('系統錯誤: 無法建立連線');
    }
}

// 將真實 ID 與視覺顯示名稱分開處理
async function deleteConnection(connId, visualName, rowElement) {
    if (!(await RtUI.confirm(`要刪除模型連線「${visualName}」嗎？\n使用這條連線的功能會一併解除設定，之後需要重新指定模型。`, {title: '刪除模型連線', confirmLabel: '刪除', danger: true}))) {
        return;
    }

    try {
        const res = await fetch(`/api/llm/connection/delete/${connId}`, { method: 'DELETE' });
        const result = await res.json();

        if (result.success) {
            if (rowElement) {
                rowElement.remove();
            }
            
            const container = document.getElementById('connection-list-container');
            if (container.children.length === 0) {
                container.innerHTML = '<div class="text-center text-muted py-3" id="empty-conn-msg">還沒有任何模型連線。請按「新增連線」。</div>';
            }

            // 刪除後必須重新載入，以重新計算並整齊排列視覺序號
            loadConnections(); 
            loadBindings();
        } else {
            RtUI.notify('刪除失敗: ' + (result.message || 'Unknown error'));
        }
    } catch (e) {
        console.error('Delete Error:', e);
        RtUI.notify('系統錯誤: 無法刪除連線');
    }
}

function renderConnection(container, conn) {
    const template = document.getElementById('conn-row-template');
    const clone = template.content.cloneNode(true);
    const row = clone.querySelector('.conn-row');
    
    const badge = row.querySelector('.conn-id-badge');
    const selectVendor = row.querySelector('.conn-vendor');
    const inputKey = row.querySelector('.conn-key');
    const btnFetch = row.querySelector('.conn-btn-fetch');
    const selectModel = row.querySelector('.conn-model');
    const statusBadge = row.querySelector('.conn-status');
    const btnTest = row.querySelector('.conn-btn-test');
    const btnLock = row.querySelector('.conn-btn-lock');
    const btnDel = row.querySelector('.conn-btn-del');

    // 顯示連續的視覺序號，而非跳號的真實資料庫 ID
    const visualName = `LLM-${conn.visual_id || conn.id}`;
    badge.textContent = visualName;
    
    selectVendor.value = conn.vendor || 'openrouter';
    // Fix 9（審查 r3f M1）：key（不管有沒有遮罩）不放進輸入框。舊版把清單回的 "****…abcd" 放進來，
    // 換供應商／模型或按「測試」時又原封不動送回去，存著的 key 就被換成星號。
    // 輸入框只用來輸入「新的」key；已設定的 key 只顯示最後 4 碼。
    const keyState = row.querySelector('.conn-key-state');
    let hasKey = !!conn.api_key;
    const showKeyState = (tail) => {
        inputKey.value = '';
        inputKey.placeholder = hasKey ? '要換 key 才輸入新的' : '輸入 API Key...';
        if (keyState) {
            keyState.textContent = hasKey ? `已設定（…${tail}）` : '還沒設定 key';
            keyState.classList.toggle('text-success', hasKey);
            keyState.classList.toggle('text-muted', !hasKey);
        }
    };
    showKeyState(String(conn.api_key || '').slice(-4));
    const typedKey = () => inputKey.value.trim();
    
    if (conn.model_name) {
        const opt = document.createElement('option');
        opt.value = conn.model_name;
        opt.textContent = conn.model_name;
        selectModel.appendChild(opt);
        selectModel.value = conn.model_name;
        selectModel.disabled = false;
    }

    updateRowUIByStatus(conn.status, { selectVendor, inputKey, btnFetch, selectModel, statusBadge, btnTest, btnLock, btnDel });

    // 傳遞真實 ID 供刪除使用，傳遞視覺名稱供 Alert 提示
    btnDel.addEventListener('click', () => deleteConnection(conn.id, visualName, row));

    const saveChanges = async (newStatus = 'draft') => {
        try {
            const body = {
                id: conn.id,
                vendor: selectVendor.value,
                model_name: selectModel.value,
                status: newStatus
            };
            // 只有使用者真的輸入了新 key 才送 api_key；沒送代表「保留存著的 key」（伺服器端也這樣處理，
            // EVIDENCE.md §RT-R3F-M1）。
            if (typedKey()) body.api_key = typedKey();
            const res = await fetch('/api/llm/connection/update', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body)
            });
            const data = await res.json();
            if (!data.success) throw new Error(data.message);
            if (typedKey()) {
                const tail = typedKey().slice(-4);
                hasKey = true;
                showKeyState(tail);
            }

            conn.status = newStatus;
            updateRowUIByStatus(newStatus, { selectVendor, inputKey, btnFetch, selectModel, statusBadge, btnTest, btnLock, btnDel });
            refreshBindingDropdowns();
        } catch(e) {
            RtUI.notify('儲存狀態失敗: ' + e.message);
            updateRowUIByStatus(conn.status, { selectVendor, inputKey, btnFetch, selectModel, statusBadge, btnTest, btnLock, btnDel });
        }
    };

    selectVendor.addEventListener('change', () => saveChanges('draft'));
    inputKey.addEventListener('change', () => saveChanges('draft'));
    
    selectModel.addEventListener('change', () => {
        if (selectModel.value) {
            saveChanges('fetched'); 
        } else {
            saveChanges('draft');
        }
    });

    // [v0.8 核心升級] 改寫 fetch 行為，精準處理 Object Array 並高亮免費模型
    btnFetch.addEventListener('click', async () => {
        if (!typedKey() && !hasKey) {
            RtUI.notify('請先輸入 API Key');
            return;
        }
        btnFetch.disabled = true;
        btnFetch.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';
        
        try {
            const res = await fetch('/api/llm/connection/fetch_models', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ vendor: selectVendor.value, api_key: typedKey(), conn_id: conn.id })
            });
            const result = await res.json();
            
            if (result.success && result.models.length > 0) {
                selectModel.innerHTML = '<option value="">-- 選擇模型 --</option>';
                result.models.forEach(m => {
                    const opt = document.createElement('option');
                    // 兼容 Object(OpenRouter) 與 String(Google/OpenAI) 的回傳結構
                    if (typeof m === 'object' && m !== null) {
                        opt.value = m.id; // 真實寫入 DB 的乾淨 ID
                        opt.textContent = m.is_free ? `[免費] ${m.name || m.id}` : (m.name || m.id);
                        if (m.is_free) {
                            // 使用原生 DOM 控制樣式，不污染 value
                            opt.style.color = 'red';
                            opt.style.fontWeight = 'bold';
                        }
                    } else {
                        opt.value = m;
                        opt.textContent = m;
                    }
                    selectModel.appendChild(opt);
                });
                
                const preferredModel = result.models.find(m => {
                    const val = typeof m === 'object' && m !== null ? m.id : m;
                    return typeof val === 'string' && val.trim() !== '';
                });
                if (preferredModel) {
                    selectModel.value = typeof preferredModel === 'object' ? preferredModel.id : preferredModel;
                }
                
                selectModel.disabled = false;
                saveChanges('fetched');
            } else {
                RtUI.notify('無法取得模型: ' + (result.message || 'Key 無效或無可用模型'));
            }
        } catch (e) {
            RtUI.notify('取得模型清單失敗：' + e.message);
        } finally {
            btnFetch.disabled = false;
            btnFetch.innerHTML = '<i class="bi bi-cloud-download" aria-hidden="true"></i> 取得模型';
        }
    });

    btnTest.addEventListener('click', async () => {
        if (!selectModel.value || (!typedKey() && !hasKey)) {
            RtUI.notify('請確認已輸入 API Key 並選擇模型');
            return;
        }
        
        const originalHtml = btnTest.innerHTML;
        btnTest.disabled = true;
        btnTest.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';
        
        try {
            const res = await fetch('/api/llm/connection/test', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ vendor: selectVendor.value, api_key: typedKey(), model_name: selectModel.value, conn_id: conn.id })
            });
            const result = await res.json();
            
            if (result.success) {
                RtUI.notify('連線測試成功！伺服器已回應。');
                saveChanges('connected');
            } else {
                RtUI.notify('測試失敗: ' + result.message);
                updateRowUIByStatus(conn.status, { selectVendor, inputKey, btnFetch, selectModel, statusBadge, btnTest, btnLock, btnDel });
            }
        } catch(e) {
            RtUI.notify('網路異常，測試中斷。');
            updateRowUIByStatus(conn.status, { selectVendor, inputKey, btnFetch, selectModel, statusBadge, btnTest, btnLock, btnDel });
        } finally {
            btnTest.disabled = false;
            btnTest.innerHTML = originalHtml;
        }
    });

    btnLock.addEventListener('click', async () => {
        if (await RtUI.confirm('鎖定後這條連線會正式提供服務，設定不能再修改（要改需先解除鎖定）。', {title: '鎖定模型連線', confirmLabel: '鎖定'})) {
            const originalHtml = btnLock.innerHTML;
            btnLock.disabled = true;
            btnLock.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';
            
            saveChanges('locked').finally(() => {
                btnLock.innerHTML = originalHtml;
            });
        }
    });

    container.appendChild(row);
}

function updateRowUIByStatus(status, elements) {
    const { selectVendor, inputKey, btnFetch, selectModel, statusBadge, btnTest, btnLock, btnDel } = elements;
    
    selectVendor.disabled = false;
    inputKey.disabled = false;
    btnFetch.disabled = false;
    btnDel.disabled = false;
    
    switch (status) {
        case 'draft':
            statusBadge.className = 'badge bg-secondary conn-status';
            statusBadge.textContent = '草稿';
            btnTest.disabled = true;
            btnLock.disabled = true;
            break;
        case 'fetched':
            statusBadge.className = 'badge bg-info text-dark conn-status';
            statusBadge.textContent = '已取得模型';
            btnTest.disabled = false;
            btnLock.disabled = true;
            break;
        case 'connected':
            statusBadge.className = 'badge bg-primary conn-status';
            statusBadge.textContent = '測試成功';
            btnTest.disabled = false;
            btnLock.disabled = false;
            break;
        case 'locked':
            statusBadge.className = 'badge bg-success conn-status';
            statusBadge.textContent = '已鎖定';
            selectVendor.disabled = true;
            inputKey.disabled = true;
            btnFetch.disabled = true;
            selectModel.disabled = true;
            btnTest.disabled = true;
            btnLock.disabled = true;
            break;
        default:
            break;
    }
}

// =========================================
// 1.5 Runtime CPU & FlowA Workers Control
// =========================================

function loadRuntimeCpuSettings() {
    const cpuSel = document.getElementById('cpuCoresSelect');
    const workerSel = document.getElementById('flowaWorkersSelect');
    const info = document.getElementById('cpuRuntimeInfo');
    if (!cpuSel || !workerSel || !info) return;

    Promise.all([
        fetch('/api/llm/runtime/cpu').then(r => r.json()),
        fetch('/api/llm/runtime/flowa_workers').then(r => r.json()),
    ])
        .then(([cpuRes, workerRes]) => {
            if (!cpuRes.ok) throw new Error(cpuRes.msg || '讀取 CPU 設定失敗');
            if (!workerRes.ok) throw new Error(workerRes.msg || '讀取論文解析同時處理篇數設定失敗');

            cpuSel.innerHTML = '';
            const cpuChoices = Array.isArray(cpuRes.choices) ? cpuRes.choices : [];
            cpuChoices.forEach(c => {
                const opt = document.createElement('option');
                opt.value = c.value;
                opt.innerText = c.label;
                cpuSel.appendChild(opt);
            });
            cpuSel.value = cpuRes.selected_value || 'auto';

            workerSel.innerHTML = '';
            const workerChoices = Array.isArray(workerRes.choices) ? workerRes.choices : [];
            workerChoices.forEach(c => {
                const opt = document.createElement('option');
                opt.value = c.value;
                opt.innerText = c.label;
                workerSel.appendChild(opt);
            });
            workerSel.value = workerRes.selected_value || '1';

            const cpu = cpuRes.cpu_limit || {};
            info.innerHTML = `
                <span class="badge text-bg-light me-2">設定的 CPU 上限：${cpu.requested ? cpu.requested : '自動'}</span>
                <span class="badge text-bg-light me-2">邏輯核心：${cpu.logical ?? '-'}</span>
                <span class="badge text-bg-light me-2">實體核心：${cpu.physical ? cpu.physical : '不明'}</span>
                <span class="badge text-bg-success me-2">實際使用 CPU：${cpu.effective ?? '-'}</span>
                <span class="badge text-bg-info">實際同時解析篇數：${workerRes.effective_workers ?? '-'}</span>
            `;
        })
        .catch(err => {
            console.error('讀取 Runtime 設定失敗:', err);
            info.innerText = `讀取失敗: ${err.message}`;
        });
}

function saveRuntimeCpuSettings() {
    const sel = document.getElementById('cpuCoresSelect');
    const btn = document.getElementById('btnSaveCpuCores');
    if (!sel || !btn) return;

    const original = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> 套用中...';

    fetch('/api/llm/runtime/cpu', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ cpu_cores: sel.value || 'auto' }),
    })
        .then(r => r.json())
        .then(res => {
            btn.disabled = false;
            btn.innerHTML = original;
            if (!res.ok) {
                RtUI.notify(`套用失敗: ${res.msg || '未知錯誤'}`);
                return;
            }
            loadRuntimeCpuSettings();
            RtUI.notify(`CPU 核數已套用（實際使用：${res.cpu_limit?.effective ?? '-'}）`);
        })
        .catch(err => {
            btn.disabled = false;
            btn.innerHTML = original;
            RtUI.notify(`套用失敗: ${err.message}`);
        });
}

function saveFlowaWorkersSettings() {
    const sel = document.getElementById('flowaWorkersSelect');
    const btn = document.getElementById('btnSaveFlowaWorkers');
    if (!sel || !btn) return;

    const original = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> 套用中...';

    fetch('/api/llm/runtime/flowa_workers', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ page_workers: sel.value || '1' }),
    })
        .then(r => r.json())
        .then(res => {
            btn.disabled = false;
            btn.innerHTML = original;
            if (!res.ok) {
                RtUI.notify(`套用失敗: ${res.msg || '未知錯誤'}`);
                return;
            }
            loadRuntimeCpuSettings();
            RtUI.notify(`論文解析同時處理篇數已套用（實際：${res.effective_workers ?? '-'}）`);
        })
        .catch(err => {
            btn.disabled = false;
            btn.innerHTML = original;
            RtUI.notify(`套用失敗: ${err.message}`);
        });
}

// =========================================
// 2. Service Binding Logic
// =========================================

let globalLockedConnections = [];
let bindingCacheHtml = '';
let bindingRateLimitRetryTimer = null;
let bindingRateLimitRetryCount = 0;
let bindingLoadInFlight = false;

function getBindingStatusBanner() {
    const tbody = document.getElementById('binding-table-body');
    if (!tbody) return null;
    const table = tbody.closest('table');
    if (!table || !table.parentElement) return null;

    let banner = document.getElementById('binding-status-banner');
    if (!banner) {
        banner = document.createElement('div');
        banner.id = 'binding-status-banner';
        banner.className = 'alert py-2 px-3 mb-2 d-none';
        table.parentElement.insertBefore(banner, table);
    }
    return banner;
}

function showBindingStatusBanner(message, level = 'warning') {
    const banner = getBindingStatusBanner();
    if (!banner) return;
    banner.className = `alert alert-${level} py-2 px-3 mb-2`;
    banner.innerHTML = `<i class="bi bi-exclamation-circle-fill me-1"></i>${escapeHtml(message)}`;
}

function hideBindingStatusBanner() {
    const banner = document.getElementById('binding-status-banner');
    if (!banner) return;
    banner.className = 'alert py-2 px-3 mb-2 d-none';
    banner.textContent = '';
}

function scheduleBindingRateLimitRetry(waitSeconds) {
    const retrySeconds = Number.isFinite(waitSeconds) && waitSeconds > 0 ? waitSeconds : 60;
    if (bindingRateLimitRetryCount >= 1) {
        showBindingStatusBanner(`讀取頻率仍受限流，請 ${retrySeconds} 秒後手動重試。`, 'warning');
        return;
    }

    bindingRateLimitRetryCount += 1;
    if (bindingRateLimitRetryTimer) {
        clearTimeout(bindingRateLimitRetryTimer);
    }
    showBindingStatusBanner(`讀取頻率過高，已保留現有清單，${retrySeconds} 秒後自動重試一次。`, 'warning');
    bindingRateLimitRetryTimer = window.setTimeout(() => {
        bindingRateLimitRetryTimer = null;
        loadBindings();
    }, retrySeconds * 1000);
}

async function refreshBindingDropdowns(connectionsData = null) {
    if (!connectionsData) {
        try {
            const res = await fetch('/api/llm/connection/list');
            const data = await res.json();
            if(data.success && data.connections) {
                connectionsData = data.connections;
            } else {
                connectionsData = [];
            }
        } catch (e) {
            connectionsData = [];
        }
    }
    
    // 確保背景更新或無參數呼叫時，也能賦予連續視覺序號
    connectionsData.forEach((c, idx) => c.visual_id = idx + 1);
    
    globalLockedConnections = connectionsData.filter(c => c.status === 'locked');
    loadBindings(); 
}

async function loadBindings() {
    const tbody = document.getElementById('binding-table-body');
    if (!tbody) return;

    if (bindingLoadInFlight) return;
    bindingLoadInFlight = true;

    if (!bindingCacheHtml) {
        tbody.innerHTML = '<tr><td colspan="4" class="text-center text-muted"><span class="spinner-border spinner-border-sm"></span> 讀取綁定中...</td></tr>';
    }

    try {
        const res = await fetch('/api/llm/binding/list');

        if (!res.ok) {
            let errData = {};
            try {
                errData = await res.json();
            } catch (_) {
                errData = {};
            }
            const err = new Error(errData.message || `HTTP Server Error: ${res.status}`);
            err.status = res.status;
            const retryAfterRaw = res.headers.get('Retry-After');
            const retryAfterParsed = parseInt(retryAfterRaw || '', 10);
            if (!Number.isNaN(retryAfterParsed) && retryAfterParsed > 0) {
                err.retryAfter = retryAfterParsed;
            }
            throw err;
        }

        const data = await res.json();

        if (!data.success) {
            throw new Error(data.message || 'API responded with Success=False');
        }

        tbody.innerHTML = '';

        if (data.bindings && data.bindings.length > 0) {
            data.bindings.forEach(task => renderBindingRow(tbody, task));
        } else {
            tbody.innerHTML = '<tr><td colspan="4" class="text-center text-warning">目前無任何任務綁定資料</td></tr>';
        }
        bindingCacheHtml = tbody.innerHTML;
        bindingRateLimitRetryCount = 0;
        if (bindingRateLimitRetryTimer) {
            clearTimeout(bindingRateLimitRetryTimer);
            bindingRateLimitRetryTimer = null;
        }
        hideBindingStatusBanner();
    } catch (e) {
        console.error('Load Bindings Error:', e);
        const isRateLimited = Number(e.status) === 429 || /(^|\s)429(\s|$)|Too Many Requests|per\s+1\s+minute/i.test(String(e.message || ''));
        if (isRateLimited) {
            if (bindingCacheHtml) {
                tbody.innerHTML = bindingCacheHtml;
            } else {
                tbody.innerHTML = '<tr><td colspan="4" class="text-center text-warning fw-bold"><i class="bi bi-hourglass-split"></i> 讀取頻率過高，請稍後重試。</td></tr>';
            }
            scheduleBindingRateLimitRetry(Number(e.retryAfter || 60));
        } else {
            bindingRateLimitRetryCount = 0;
            if (bindingRateLimitRetryTimer) {
                clearTimeout(bindingRateLimitRetryTimer);
                bindingRateLimitRetryTimer = null;
            }
            showBindingStatusBanner(`系統讀取異常: ${e.message}`, 'danger');
            tbody.innerHTML = `<tr><td colspan="4" class="text-center text-danger fw-bold"><i class="bi bi-exclamation-triangle-fill"></i> 系統讀取異常: ${escapeHtml(e.message)}</td></tr>`;
        }
    } finally {
        bindingLoadInFlight = false;
    }
}

function renderBindingRow(tbody, task) {
    const tr = document.createElement('tr');
    const isBound = task.connection_id !== null;
    
    const isLocked = Boolean(task.is_locked === 1 || task.is_locked === true || task.is_locked === '1');
    const safeTaskId = escapeHtml(task.task_id);
    const safeTaskIdJs = escapeJsSingle(task.task_id);

    let optionsHtml = '<option value="">-- 尚未指派 --</option>';
    globalLockedConnections.forEach(conn => {
        const selected = (task.connection_id === conn.id) ? 'selected' : '';
        // guardrail／embedding／rerank 這類非生成模型綁上去不會噴錯，只會安靜地
        // 吐垃圾（task_8drafter 就這樣轉了三小時），所以選單先關掉；
        // 後端 /binding/update 另有同一道擋 —— 兩邊都不能少。
        const blocked = conn.is_non_generative ? 'disabled' : '';
        const tag = conn.is_non_generative ? ' ⚠ 非生成模型，不可綁定' : '';
        // 下拉選單同步顯示連續視覺序號
        optionsHtml += `<option value="${conn.id}" ${selected} ${blocked}>LLM-${escapeHtml(conn.visual_id || conn.id)} (${escapeHtml(conn.model_name)})${tag}</option>`;
    });

    tr.innerHTML = `
        <td><i class="bi bi-cpu-fill text-primary" aria-hidden="true"></i> ${escapeHtml(taskLabel(task.task_id))}<div class="small text-muted">內部代碼 ${safeTaskId}</div></td>
        <td>
            <select class="form-select form-select-sm binding-select" aria-label="${escapeHtml(taskLabel(task.task_id))} 使用的模型連線" onchange="updateBinding('${safeTaskIdJs}', this.value)" ${isLocked ? 'disabled' : ''}>
                ${optionsHtml}
            </select>
        </td>
        <td>
            <div class="btn-group btn-group-sm">
                <button class="btn btn-outline-primary" onclick="testBinding('${safeTaskIdJs}', this)" ${!isBound ? 'disabled' : ''}>
                    <i class="bi bi-play-fill" aria-hidden="true"></i> 測試
                </button>
                <button class="btn btn-outline-success" onclick="lockBinding('${safeTaskIdJs}', this)" ${(!isBound || isLocked) ? 'disabled' : ''}>
                    <i class="bi bi-lock-fill" aria-hidden="true"></i> 鎖定
                </button>
                <button class="btn btn-outline-secondary" onclick="unlockBinding('${safeTaskIdJs}', this)" ${!isLocked ? 'disabled' : ''}>
                    <i class="bi bi-unlock-fill" aria-hidden="true"></i> 解除鎖定
                </button>
            </div>
        </td>
        <td>
            ${isLocked 
                ? '<span class="badge bg-dark">已鎖定</span>' 
                : (isBound ? '<span class="badge bg-success">已配對</span>' : '<span class="badge bg-secondary">未配對</span>')}
        </td>
    `;
    tbody.appendChild(tr);
}

async function updateBinding(taskId, connId) {
    const targetConnId = connId ? parseInt(connId) : null;
    try {
        const res = await fetch('/api/llm/binding/update', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ task_id: taskId, connection_id: targetConnId })
        });
        // 這裡原本完全不看回應：後端就算擋下來，畫面也只是被 loadBindings()
        // 重畫回舊值，使用者看到「我選的沒存進去」卻拿不到任何理由。
        const result = await res.json().catch(() => ({}));
        if (!res.ok || result.success === false) {
            RtUI.notify('更新配對失敗: ' + (result.message || `HTTP ${res.status}`));
        }
        loadBindings();
    } catch(e) {
        console.error(e);
        RtUI.notify('更新配對失敗');
        loadBindings();
    }
}

async function testBinding(taskId, btnEl) {
    const originalHtml = btnEl.innerHTML;
    btnEl.disabled = true;
    btnEl.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';
    
    try {
        const res = await fetch('/api/llm/binding/test', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ task_id: taskId })
        });
        const result = await res.json();
        if (result.success) {
            RtUI.notify('任務綁定測試成功: ' + result.message);
        } else {
            RtUI.notify('測試失敗: ' + result.message);
        }
    } catch(e) {
        RtUI.notify('系統錯誤: 無法執行測試');
    } finally {
        btnEl.disabled = false;
        btnEl.innerHTML = originalHtml;
    }
}

async function lockBinding(taskId, btnEl) {
    if (!(await RtUI.confirm(`要鎖定「${taskLabel(taskId)}」使用的模型嗎？鎖定後這個功能會正式使用這條連線。`, {title: '鎖定功能設定', confirmLabel: '鎖定'}))) return;
    
    const originalHtml = btnEl.innerHTML;
    btnEl.disabled = true;
    btnEl.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';
    
    try {
        const res = await fetch('/api/llm/binding/lock', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ task_id: taskId })
        });
        const result = await res.json();
        if (result.success) {
            loadBindings();
        } else {
            RtUI.notify('鎖定失敗: ' + result.message);
            btnEl.disabled = false;
            btnEl.innerHTML = originalHtml;
        }
    } catch(e) {
        RtUI.notify('系統錯誤: 無法鎖定');
        btnEl.disabled = false;
        btnEl.innerHTML = originalHtml;
    }
}

async function unlockBinding(taskId, btnEl) {
    if (!(await RtUI.confirm(`要解除「${taskLabel(taskId)}」的鎖定嗎？解除後可以改用其他模型連線。`, {title: '解除鎖定', confirmLabel: '解除鎖定'}))) return;

    const originalHtml = btnEl.innerHTML;
    btnEl.disabled = true;
    btnEl.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';

    try {
        const res = await fetch('/api/llm/binding/unlock', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ task_id: taskId })
        });
        const result = await res.json();
        if (result.success) {
            loadBindings();
        } else {
            RtUI.notify('解除鎖定失敗: ' + result.message);
            btnEl.disabled = false;
            btnEl.innerHTML = originalHtml;
        }
    } catch(e) {
        RtUI.notify('系統錯誤: 無法解除鎖定');
        btnEl.disabled = false;
        btnEl.innerHTML = originalHtml;
    }
}
