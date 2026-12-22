// Roothinks source maintenance contract
// 檔案路徑: app/static/js/paq_project.js
// 模組定位: 瀏覽器互動層；把頁面元件、目前 PID 與後端 API/Socket 狀態同步。
// 主要責任: 載入 PAQ project 狀態並控制 PI 可用動作，協調 promotion 與 Dashboard 導航。
// 上下游: Jinja template 建立 DOM 與初始 PID；本檔呼叫 /api、Socket.IO 或鄰接前端 controller 後更新可見狀態。
// 維護邊界: 前端狀態不是授權來源；外部文字必須 escape/sanitize，非同步回應須核對目前 PID/使用者後才能套用。
// 驗證: node --check app/static/js/paq_project.js
/* 路徑(./app/static/js/paq_project.js) #版本 v0.9（Fix 9 r3f H1：缺項說怎麼存、「回去補分類軸」焦點到「儲存分類軸」、正式研究隱藏存檔列） v0.8（Fix 8 r3e M1：分類軸不完整時確認框列出缺什麼、鎖住定案鈕、可回去補） v0.7（r3a M4：轉正後開啟正式研究、正式研究顯示「下一步：找文獻」） #更版時間 20261222 */
/**
 * ==================================================================================
 * Roothinks-PAQ Project Manager (v0.5)從paq_interact.js v3.4 拆分 (1045 行 → 3 檔案)
 * ==================================================================================
 * [v0.5 Critical Fix #6 — 破解三層嵌套姓名物件]
 * 根據 Log 證實，資料庫的 name 欄位為三層嵌套結構：
 * name: { original: { surname: '林', given: '銘杰' }, en: { ... } }
 * 新增專屬解析邏輯，完美組裝 original.surname + original.given。
 * * [v0.4 Critical Fix #5 — PI 終極萃取與底層資料透視]
 * 1. 強化 PI 解析：若無指定 role，無差別抓取第一個出現的姓名；若無法解析為 JSON，直接視為純文字姓名。
 * 2. 埋入 Console 偵察點：協助開發者直接於 F12 查看底層 API 吐出的原始 members 資料。
 * * [v0.3 Critical Fix #4 — PI 極致萃取與歷史資料清洗]
 * 1. PI 解析增強：後端若傳來 Unknown，前端啟動深度遞迴解析 `proj.members`。
 * 2. Taxonomy \n 清洗：自動將資料庫撈出的舊版 "中文 \n English" 轉換為 "中文 (English)"。
 * * [v0.2 Critical Fix #3 — PI 顯示 [object Object] 修復]
 * 問題：前端原有的 members 解析邏輯，抓到的是 JSON 物件 {"zh": "...", "en": "..."}，
 * 修正：全面廢除前端多餘的 members 陣列解析，直接使用後端已解析字串，加入型別防呆。
 *
 * [v0.1 Critical Fix #1 — API 回傳結構不匹配]
 * paq_routes.py 的 /api/paq/status/<pid> 回傳 FLAT (扁平) 結構。
 * 修正: 改為 `const proj = data;` 直接使用頂層屬性。
 * * [v0.1 Critical Fix #2 — CubeRenderer 函式簽名修正 (初始載入)]
 * 修正: 改為 renderVoxels('cube-container', { voxels: ..., axis_labels: ... })
 *
 * 本程式碼負責：
 * 1. 專案狀態載入 (loadPaqStatus) — Section 3
 * 2. 介面鎖定 (lockInterfaceForFormal) — Section 3.5
 * 3. 專案轉正 (Promote) — Section 8
 *
 * 依賴關係 (Dependencies):
 * - 全域變數: currentPid, localTaxonomy (宣告於 paq_initial.js)
 * - 函式: toggleLoading(), setDirty() (定義於 paq_initial.js)
 * - 函式: renderTaxonomyUI() (定義於 paq_interact.js)
 * - 外部: CubeRenderer (cube_renderer.js v1.4), bootstrap (Bootstrap 5)
 * ==================================================================================
 */

// ==================================================================================
// 3. 資料載入與 API 串接 (Data Loading & API)
// ==================================================================================

function isPaqPrincipalInvestigator(role) {
    const r = String(role || '').trim();
    if (!r || r.startsWith('共同主持人') || /\bco[\s-]*pi\b/i.test(r)) return false;
    return r.startsWith('主持人')
        || /^principal investigator\b/i.test(r)
        || /\bpi\b/i.test(r);
}

/**
 * 載入專案完整狀態 (Status & Survey Data)
 * 呼叫 API: GET /api/paq/status/<pid> 
 */
async function loadPaqStatus() {
    // 顯示全域 Loading (如果有的話) 或 Panel Specific Loading
    toggleLoading('taxonomy', true);

    // NOTE(NOTE-026): 提到 try 之外，好讓 voxel 那一段能在**主 try 結束之後**
    // 獨立執行。留在 try 內的話，voxel 就只能待在同一個 catch 底下，
    // 那正是「一個子資源失敗抹掉全部」的成因。
    //
    // 初值刻意是 null 而非 {}：null 代表「**根本沒拿到 survey**」，
    // 與「拿到了、但矩陣是空的」是兩件不同的事。用 {} 當初值的話，
    // 專案整個載入失敗時 voxel 區會顯示「尚未建立分類矩陣」——
    // 那是我們**無從得知**的事，等於用另一種形式再犯一次錯誤歸因。
    let surveyForVoxels = null;

    try {
        console.log(`[API] Fetching status for ${currentPid}...`);
        const res = await fetch(`/api/paq/status/${currentPid}`);
        
        if (!res.ok) {
            throw new Error(`HTTP Error: ${res.status}`);
        }

        const data = await res.json();

        if (!data.success) {
            throw new Error(data.message || 'Unknown API Error');
        }

        // 3.1 渲染 Header 資訊
        const proj = data;  

        document.getElementById('header-pid').textContent = proj.project_id || currentPid;
        document.getElementById('header-pname').textContent = proj.name || 'Untitled Project';
        document.getElementById('header-pname').title = proj.name || 'Untitled Project'; 
        
        // ====================================================================
        // [v0.5 Critical Fix] PI 終極無差別萃取器 (支援三層嵌套 JSON)
        // ====================================================================
        console.log("---------------------------------------------------");
        console.log("[PI Debug] Backend raw pi_name:", proj.pi_name);
        console.log("[PI Debug] Backend raw members:", proj.members);
        console.log("---------------------------------------------------");

        let piName = proj.pi_name;
        
        // 若後端解析失敗給了空值或 Unknown，啟動前端暴力萃取
        if (!piName || piName === 'Unknown') {
            let members = proj.members;
            
            if (members) {
                // 若為字串型態，嘗試轉為 JSON
                if (typeof members === 'string') {
                    try { 
                        members = JSON.parse(members); 
                    } catch (e) {
                        piName = members.trim();
                    }
                }

                // 嘗試從陣列中尋找 PI
                if (Array.isArray(members) && members.length > 0) {
                    // 精準排除 Co-PI，同時保留舊資料的 PI / Lead PI 英文角色。
                    let piObj = members.find(
                        m => m && isPaqPrincipalInvestigator(m.role)
                    );
                    
                    if (!piObj) {
                        // 無差別攻擊：如果沒有標註 role，直接抓出第一個有名字的人！
                        piObj = members.find(m => m && (m.name || m.zh || m.en));
                    }
                    
                    if (piObj && piObj.name) {
                        let n = piObj.name;
                        // [v0.5 核心邏輯] 處理三層嵌套物件： { original: {surname, given}, en: {surname, given} }
                        if (typeof n === 'object' && n !== null) {
                            let orig = n.original || n.zh || n.native;
                            let en = n.en || n.english;
                            
                            if (orig && typeof orig === 'object') {
                                // 中文習慣：姓 + 名 (不加空白)
                                piName = `${orig.surname || ''}${orig.given || ''}`.trim();
                            } else if (en && typeof en === 'object') {
                                // 英文習慣：名 + 姓 (加空白)
                                piName = `${en.given || ''} ${en.surname || ''}`.trim();
                            } else if (typeof orig === 'string') {
                                piName = orig;
                            } else if (typeof en === 'string') {
                                piName = en;
                            } else {
                                piName = n.full || n.display || '未填寫負責人';
                            }
                        } else if (typeof n === 'string') {
                            piName = n; // 單純字串
                        }
                    } else if (piObj) {
                        // 兼容舊格式
                        piName = piObj.zh || piObj.en || piName;
                    }
                } 
                // 嘗試從單一物件中尋找
                else if (members && typeof members === 'object' && !Array.isArray(members)) {
                    piName = members.name || members.zh || members.en || members.PI || members.pi || piName;
                }
            }
        }

        // 最終型別防呆：確保物件被轉化為乾淨的字串
        if (typeof piName === 'object' && piName !== null) {
            piName = piName.zh || piName.en || piName.full || piName.display || '未填寫負責人';
        }
        
        if (!piName || piName === 'Unknown' || piName === '[object Object]' || piName.trim() === '') {
            piName = '未填寫負責人';
        }

        document.getElementById('header-pi').textContent = piName;
        // ====================================================================

        // 填入轉正 Modal 的預設值（temp/formal 都預填，避免空白）
        const finalTopicEl = document.getElementById('modal-final-topic');
        if (finalTopicEl) {
            finalTopicEl.value = (proj.research_title || proj.name || '').trim();
        }

        // 3.2 依專案狀態與**伺服器回報的存取權**設定介面。
        // NOTE(NOTE-027): formal 只鎖 taxonomy 編輯面，對話維持可用；
        // 是否唯讀由 access.can_edit（伺服器算）決定，前端不自行推導角色。
        paqProjectState.status = proj.status || '';
        paqProjectState.canEdit = !(proj.access && proj.access.can_edit === false);
        if (proj.status === 'formal') {
            lockInterfaceForFormal();
        }
        if (proj.access && proj.access.can_edit === false) {
            lockInterfaceForViewer();
        }

        // 3.3 載入 Survey 資料 (Taxonomy & Cube)
        const survey = data.survey || {};
        surveyForVoxels = survey;

        // [v3.3 Fix] 資料結構對接: 優先使用 axis_labels, 兼容 axis_definitions
        const loadedLabels = survey.axis_labels || survey.axis_definitions || {};
        const loadedTags = survey.axis_tags || {};

        // ====================================================================
        // [v0.3 New] 歷史資料清洗器 (Legacy Data Cleaner)
        // 自動將資料庫裡舊版的 "\n" 轉換為 "( )"，無須使用者重新生成
        // ====================================================================
        const cleanBilingual = (str) => {
            if (typeof str !== 'string') return str;
            // 攔截並轉換 \n 或 \\n
            if (str.includes('\\n')) {
                let parts = str.split('\\n');
                return `${parts[0].trim()} (${parts[1].trim()})`;
            }
            if (str.includes('\n')) {
                let parts = str.split('\n');
                return `${parts[0].trim()} (${parts[1].trim()})`;
            }
            return str;
        };

        // 清洗 Labels
        ['x', 'y', 'z'].forEach(axis => {
            if (loadedLabels[axis]) loadedLabels[axis] = cleanBilingual(loadedLabels[axis]);
        });

        // 清洗 Tags
        ['x', 'y', 'z'].forEach(axis => {
            if (Array.isArray(loadedTags[axis])) {
                loadedTags[axis] = loadedTags[axis].map(cleanBilingual);
            }
        });
        // ====================================================================

        // 更新本地暫存 (Deep Copy to avoid ref issues)
        localTaxonomy.axis_labels = JSON.parse(JSON.stringify(loadedLabels));
        localTaxonomy.axis_tags = JSON.parse(JSON.stringify(loadedTags));

        // 更新 UI 輸入框 (X/Y/Z)
        ['x', 'y', 'z'].forEach(axis => {
            const el = document.getElementById(`label-${axis}`);
            if (el) el.value = localTaxonomy.axis_labels[axis] || '';
        });

        // 更新 Tag 列表 UI
        // NOTE(NOTE-026): taxonomy 渲染失敗寫進自己的錯誤槽，不得冒到外層
        // 而把專案名稱改寫成載入失敗。
        try {
            const taxErr = document.getElementById('taxonomy-error');
            if (taxErr) taxErr.classList.add('d-none');
            renderTaxonomyUI();
        } catch (taxError) {
            console.error('[Taxonomy] render failed', taxError);
            showTaxonomyError(taxError);
        }

        // 重置 Dirty 狀態 (剛載入視為乾淨)
        setDirty(false);

    } catch (e) {
        // NOTE(NOTE-026): 這個 catch 現在**只**負責「專案身分載不到」。
        // 3D voxel 已經移到下面自己的 try（見 renderVoxelsFromSurvey）——
        // 舊碼把它包在這裡，於是 cube_renderer 對壞 voxel 抛的 TypeError 會
        // 一路冒上來，把**已經正確寫進畫面**的專案名稱覆蓋成「⚠ Load Failed」。
        // 壞的是 3D 渲染器，畫面卻說專案名稱載入失敗 —— 錯誤歸因指向錯的元件，
        // 會讓下一個查的人往完全錯的方向走。
        console.error('[Load Error]', e);
        showProjectIdentityError(e);
    } finally {
        toggleLoading('taxonomy', false);
    }

    // 3.4 3D Voxel：獨立責任、獨立 try。
    // 刻意排在主 try 之外 —— 這一段失敗時，上面已經成功的專案名稱、PI、
    // taxonomy 與聊天都必須留在畫面上。
    try {
        renderVoxelsFromSurvey(surveyForVoxels);
    } catch (e) {
        console.error('[Voxel] render failed', e);
        showVoxelError(e);
    }
}

/**
 * 3D voxel 渲染與其失敗分類。
 *
 * NOTE(NOTE-026): 「沒有矩陣」與「矩陣壞掉」是兩種不同的使用者行動
 * （去建一個 vs 回報壞資料），所以在這裡就分流，不留給呼叫端猜。
 * 空值判斷刻意做在呼叫 renderVoxels **之前**：renderer 自己對空陣列會畫
 * 「Waiting for Data…」，那句話對「還沒建立矩陣」的人沒有任何指示作用。
 */
/** 這一頁的研究狀態（R3b M1）：正式研究有沒有立方體、能不能編輯，決定立方體區要顯示什麼。 */
var paqProjectState = { status: '', canEdit: true, hasCube: false };

/** 正式研究還沒有立方體時，給一個「用固定的分類軸生成」的按鈕（R3b M1：原本按鈕被藏起來，定題目永遠完成不了）。 */
function offerFormalCubeGeneration() {
    const btn = document.getElementById('btn-run-cube');
    if (!btn || paqProjectState.status !== 'formal' || paqProjectState.hasCube || !paqProjectState.canEdit) return false;
    btn.classList.remove('d-none');
    btn.innerHTML = '<i class="bi bi-cpu" aria-hidden="true"></i> 用固定的分類軸生成研究立方體';
    return true;
}

function renderVoxelsFromSurvey(survey) {
    // survey === null 代表「專案資料根本沒載到」。這時候**不能說**「尚未建立
    // 分類矩陣」—— 我們沒有任何依據宣稱矩陣不存在。呼叫端已經在
    // #header-pname 報過真正的失敗，這裡保持沉默即可。
    if (survey === null || survey === undefined) {
        showVoxelNotice('分類矩陣狀態未知',
            '專案資料未能載入，無法判斷矩陣是否存在。請重新整理或稍後再試。');
        return;
    }

    const voxels = survey.cube_data;

    if (voxels === null || voxels === undefined
        || (Array.isArray(voxels) && voxels.length === 0)) {
        paqProjectState.hasCube = false;
        if (paqProjectState.status === 'formal') {
            // R3b M1：正式研究的分類軸已固定，但還可以（也必須）補生成一次立方體，「定題目」才算完成。
            const offered = offerFormalCubeGeneration();
            showVoxelNotice('這個正式研究還沒有研究立方體',
                offered
                    ? '三個分類軸已固定。按下方「用固定的分類軸生成研究立方體」建立（不會改動分類軸）；建立後「定題目」才算完成。'
                    : '三個分類軸已固定，還沒有生成研究立方體。請研究負責人或編輯者在這頁生成。');
            return;
        }
        showVoxelNotice('尚未建立分類矩陣',
            '完成「步驟 1：研究分類軸」的三個軸與標籤後，按「生成研究立方體」即可建立。');
        return;
    }
    paqProjectState.hasCube = true;

    if (!Array.isArray(voxels)) {
        // 型別就不對，連交給 renderer 都不必。
        throw new TypeError(`cube_data 應為陣列，實際為 ${typeof voxels}`);
    }

    if (typeof CubeRenderer === 'undefined') {
        throw new Error('CubeRenderer library not loaded');
    }

    console.log(`[Init] Rendering Cube with ${voxels.length} voxels.`);
    CubeRenderer.renderVoxels('cube-container', {
        voxels: voxels,
        axis_labels: localTaxonomy.axis_labels
    });
}

// --- 各區域專屬的錯誤呈現：每個只寫自己的 DOM（NOTE-026） ---------------------

/**
 * 只有「專案本身載不到」才寫 #header-pname。
 * 不 alert：子資源失敗時彈窗會擋住使用者操作，而且看不出是哪一塊壞了。
 */
function showProjectIdentityError(err) {
    const nameEl = document.getElementById('header-pname');
    if (!nameEl) return;
    nameEl.textContent = '專案載入失敗';
    nameEl.title = `無法取得專案資料：${(err && err.message) || err}`;
    nameEl.classList.add('text-danger');
}

/** 尚未建立矩陣：這不是錯誤，是還沒做，因此用中性語氣並指出下一步。 */
function showVoxelNotice(title, hint) {
    const el = document.getElementById('cube-container');
    if (!el) return;
    el.classList.add('d-flex', 'align-items-center', 'justify-content-center');
    el.innerHTML = `
        <div class="text-center text-white-50 px-3">
            <i class="bi bi-box" style="font-size: 2rem;"></i>
            <div class="fw-bold mt-2">${escapeHtml(title)}</div>
            <div class="small mt-1">${escapeHtml(hint || '')}</div>
        </div>`;
}

/** Voxel 資料格式錯誤：明說是 voxel，並保留原因供回報。 */
function showVoxelError(err) {
    const el = document.getElementById('cube-container');
    if (!el) return;
    el.classList.add('d-flex', 'align-items-center', 'justify-content-center');
    el.innerHTML = `
        <div class="text-center text-warning px-3">
            <i class="bi bi-exclamation-triangle" style="font-size: 2rem;"></i>
            <div class="fw-bold mt-2">Voxel 資料格式錯誤</div>
            <div class="small mt-1 text-white-50">${escapeHtml((err && err.message) || String(err))}</div>
            <div class="small mt-1 text-white-50">請重新執行 Task 2 產生矩陣。</div>
        </div>`;
}

/** taxonomy 清單顯示失敗：寫進 taxonomy 面板自己的錯誤槽。 */
function showTaxonomyError(err) {
    const el = document.getElementById('taxonomy-error');
    if (!el) return;
    el.textContent = `分類清單顯示失敗：${(err && err.message) || err}`;
    el.classList.remove('d-none');
}

/**
 * 鎖定介面 (唯讀模式)
 * 當專案狀態為 'formal' 時呼叫，防止修改
 */
function lockInterfaceForFormal() {
    console.log('[Mode] Locking interface for Formal Project.');
    
    // 1. 只鎖 taxonomy 編輯面。
    //
    // NOTE(NOTE-027): 舊碼是 `document.querySelectorAll('input')` —— 一個**全頁面**
    // 選擇器，於是 `#chat-input` 一起被停用：專案一轉正，PAQ Co-Pilot 對話就完全
    // 不能用，連 PI 自己都不行。轉正是專案的正常生命週期，不是降級。
    // 這個函式的意圖一直都只是「鎖住 taxonomy 編輯」，是範圍寫錯而不是意圖如此。
    const taxPanel = document.getElementById('panel-tax');
    if (taxPanel) {
        taxPanel.querySelectorAll('input, textarea').forEach(el => el.disabled = true);
    }

    // 2. 隱藏操作按鈕
    const btnFresh = document.getElementById('btn-tax-fresh');
    const btnRefine = document.getElementById('btn-tax-refine');
    const btnCube = document.getElementById('btn-run-cube');
    const promoteBtn = document.querySelector('button[onclick="openPromoteModal()"]');

    if (btnFresh) btnFresh.classList.add('d-none');
    if (btnRefine) btnRefine.classList.add('d-none');
    const saveBar = document.getElementById('tax-save-bar');  // Fix 9：正式研究的分類軸已固定，沒有東西可存
    if (saveBar) saveBar.classList.add('d-none');
    if (btnCube) btnCube.classList.add('d-none');
    if (promoteBtn) promoteBtn.classList.add('d-none');
    
    // 3. 移除 Tag 刪除按鈕與新增按鈕
    document.querySelectorAll('.remove-tag-icon').forEach(icon => icon.style.display = 'none');
    
    // 4. 對話維持可用。
    // NOTE(NOTE-027): 明確把 #chat-input 解鎖，不是「剛好沒被選到」而已 ——
    // 這一行同時是文件：轉正之後 PI/Co-PI 仍必須能延續 PAQ 對話。
    const chatInput = document.getElementById('chat-input');
    if (chatInput) chatInput.disabled = false;

    // 5. 顯示 Formal 標籤
    const headerName = document.getElementById('header-pname');
    if (headerName && !headerName.querySelector('.badge')) {
        const badge = document.createElement('span');
        badge.className = 'badge bg-success ms-2';
        badge.innerText = '正式研究（分類已固定）';
        headerName.appendChild(badge);
    }

    // 6. Round 3 review a M4：正式研究的下一步是找文獻；給明確的去處，不讓使用者停在這頁。
    showFormalNextStep();
}

/** 正式研究頂部的「下一步：找文獻」提示（只建立一次；剛轉正時多一句說明）。 */
function showFormalNextStep() {
    if (!currentPid || document.getElementById('paq-next-step')) return;
    const workspace = document.getElementById('workspace-container');
    if (!workspace || !workspace.parentNode) return;
    const justPromoted = new URLSearchParams(window.location.search).get('promoted') === '1';
    const box = document.createElement('div');
    box.id = 'paq-next-step';
    box.className = 'alert alert-success d-flex flex-wrap align-items-center gap-2 py-2 px-3 mb-2 small';
    box.setAttribute('role', 'status');
    const text = document.createElement('span');
    text.textContent = justPromoted
        ? '已轉成正式研究，三個分類軸已固定。下一步：用這些分類去找文獻。'
        : '這是正式研究，三個分類軸已固定。下一步：找文獻。';
    const link = document.createElement('a');
    link.className = 'btn btn-success btn-sm ms-auto';
    link.href = `/literature?pid=${encodeURIComponent(currentPid)}`;
    link.textContent = '前往找文獻 →';
    box.appendChild(text);
    box.appendChild(link);
    workspace.parentNode.insertBefore(box, workspace);
}

/**
 * viewer（唯讀成員）：連送出都不給，因為後端 POST 需要 editor。
 *
 * NOTE(NOTE-027): 這是**呈現**，不是防線。使用者在 console 把 disabled 拿掉
 * 仍然只會拿到 403 —— 真正的門檻是 enforce_project_ownership。
 * 之所以還是要鎖，是因為讓人打完一整段話才被 403 是更差的體驗。
 */
function lockInterfaceForViewer() {
    ['chat-input', 'btn-tax-fresh', 'btn-tax-refine', 'btn-tax-save', 'btn-run-cube'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.disabled = true;
    });
    const chatInput = document.getElementById('chat-input');
    if (chatInput) chatInput.placeholder = '唯讀權限：無法送出訊息';
}

// ==================================================================================
// 8. 專案管理 (Promotion & Modals)
// ==================================================================================

/**
 * Fix 8（審查 r3e M1）：轉正前列出還缺什麼。規則與文字和後端 app/core_pro/paq/promote_readiness.py 一致：
 * 三個分類軸都要有名稱、每軸至少一個分類標籤；有還沒儲存的修改也要先存（轉正只用已儲存的版本）。
 * 純函式，test/js/test_paq_promote_missing.cjs 直接測。
 * @returns {Array<{axis: string, field: string, text: string}>}
 */
function promoteMissingItems(taxonomy, dirty) {
    const names = {x: 'X 軸', y: 'Y 軸', z: 'Z 軸'};
    const labels = (taxonomy && typeof taxonomy.axis_labels === 'object' && taxonomy.axis_labels) || {};
    const tags = (taxonomy && typeof taxonomy.axis_tags === 'object' && taxonomy.axis_tags) || {};
    const missing = [];
    ['x', 'y', 'z'].forEach(axis => {
        if (!String(labels[axis] || '').trim()) {
            missing.push({axis, field: 'label', text: `${names[axis]}還沒有名稱`});
        }
        const list = tags[axis];
        if (!Array.isArray(list) || !list.some(t => String(t || '').trim())) {
            missing.push({axis, field: 'tags', text: `${names[axis]}還沒有任何分類標籤`});
        }
    });
    if (dirty) {
        missing.push({axis: '', field: 'unsaved', text: '分類軸有還沒儲存的修改：先按「儲存分類軸」（或 Ctrl+S）再轉正（轉正只會用已儲存的版本）'});
    }
    return missing;
}

let _promoteFirstMissing = null;

/** 把缺少的項目畫進確認框；有缺就鎖住「定案」鈕、顯示「回去補分類軸」。 */
function renderPromoteMissing(missing) {
    const box = document.getElementById('promote-missing');
    const list = document.getElementById('promote-missing-list');
    const back = document.getElementById('btn-promote-back');
    const confirmBtn = document.getElementById('btn-promote-confirm');
    const blocked = Array.isArray(missing) && missing.length > 0;
    _promoteFirstMissing = blocked ? missing[0] : null;
    if (list) {
        list.innerHTML = '';
        (missing || []).forEach(item => {
            const li = document.createElement('li');
            li.textContent = String(item.text || '');
            list.appendChild(li);
        });
    }
    if (box) box.hidden = !blocked;
    if (back) back.hidden = !blocked;
    if (confirmBtn) {
        confirmBtn.disabled = blocked;
        confirmBtn.setAttribute('aria-disabled', blocked ? 'true' : 'false');
    }
    // 缺分類軸時「還沒有立方體」的提醒沒有意義（根本還不能生成）。
    const noCube = document.getElementById('promote-no-cube');
    if (noCube && blocked) noCube.hidden = true;
}

/** 「回去補分類軸」：關掉確認框，把焦點放到第一個缺的地方。 */
function backToFixTaxonomy() {
    const modalEl = document.getElementById('promoteModal');
    const target = _promoteFirstMissing;
    const focusTarget = () => {
        let el = null;
        if (target && target.field === 'label') el = document.getElementById(`label-${target.axis}`);
        else if (target && target.field === 'tags') {
            const listEl = document.getElementById(`list-${target.axis}`);
            el = listEl ? (listEl.querySelector('input, button') || document.getElementById(`label-${target.axis}`)) : null;
        } else if (target && target.field === 'unsaved') el = document.getElementById('btn-tax-save');  // Fix 9 r3f H1
        if (el) {
            el.scrollIntoView({block: 'center'});
            el.focus();
        }
    };
    if (modalEl && typeof bootstrap !== 'undefined') {
        modalEl.addEventListener('hidden.bs.modal', focusTarget, {once: true});
        bootstrap.Modal.getOrCreateInstance(modalEl).hide();
    } else {
        focusTarget();
    }
}

/**
 * 開啟轉正 Modal
 */
function openPromoteModal() {
    const modalEl = document.getElementById('promoteModal');
    // R3b M1：還沒有立方體就轉正時先提醒（轉正後仍可用固定的分類軸補生成，但最好先在這裡看過結果）。
    const noCube = document.getElementById('promote-no-cube');
    if (noCube) noCube.hidden = !!paqProjectState.hasCube;
    const tax = (typeof collectCurrentData === 'function') ? collectCurrentData()
        : (typeof localTaxonomy !== 'undefined' ? localTaxonomy : null);
    renderPromoteMissing(promoteMissingItems(tax, typeof taxonomyDirty !== 'undefined' && taxonomyDirty));
    if(modalEl) {
        // Bootstrap 5 Modal
        bootstrap.Modal.getOrCreateInstance(modalEl).show();
    }
}

/**
 * 提交轉正請求
 */
async function submitPromote() {
    const finalTopic = document.getElementById('modal-final-topic').value;
    
    // 確認由 #promoteModal 本身負責（它已寫明會固定三個軸向）；不再疊第二個確認框。

    try {
        const res = await fetch('/api/paq/promote', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ pid: currentPid, final_topic: finalTopic })
        });
        const result = await res.json();
        
        if (result.success) {
            // Round 3 review a M4：轉正後直接帶到新的正式研究（原本重新整理後停在唯讀快照，找不到新研究）。
            const formalPid = result.formal_pid || `${currentPid}-p`;
            RtUI.notify('已轉成正式研究，正在開啟…');
            window.location.assign(`/paq/${encodeURIComponent(formalPid)}?promoted=1`);
        } else if (result.code === 'incomplete' && Array.isArray(result.missing)) {
            // 伺服器存的分類軸不完整（例如瀏覽器上的修改還沒存）：把缺的項目留在確認框裡，不是一閃而過的提示。
            renderPromoteMissing(result.missing);
        } else {
            RtUI.notify('沒有轉成正式研究：' + (result.message || '請稍後再試。'));
        }
    } catch (e) {
        RtUI.notify('連不上伺服器，沒有轉成正式研究。請確認網路後再試。');
    }
}

if (typeof module !== 'undefined' && module.exports) {
    module.exports = { isPaqPrincipalInvestigator };
    module.exports.promoteMissingItems = promoteMissingItems;  // Fix 8 r3e M1（test/js/test_paq_promote_missing.cjs）
}
