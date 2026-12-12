# Roothinks 專案狀態（PROJECT_STATE）

> 這是 Roothinks **唯一的動態進度入口**（Owner 治理規則 OD-12，2026-12-12）。規格不寫在這裡：規格看 [docs/SAI.md](docs/SAI.md)。
> 每次重大的實作、研究、審查、整合或 Owner 決策之後都要更新本檔。
>
> 標記：**[verified]** 本次親自核對（附指令或證據）；**[reported]** 來自報告（註明哪份）；**[assumed]** 推定；**[proposed]** 提議；**[unknown]** 不知道。
> 沒有證據不寫 PASS。測試數字不手抄，連到 CI 紀錄或報告。
>
> 為什麼選本檔、不用 SAI.md §3：SAI.md §3 停在 R7（2026-11-02），而且規格和進度混在同一檔，每次更新進度都會改到規格檔的 SHA。
> 現在規格（SAI.md）與進度（本檔）分開，SAI.md §3 留作 R7 時點紀錄，並在檔頭指向這裡。只有一個進度入口。
>
> 本版（2026-12-12 下午）由 SAI 修正代理更新：記錄 Fix 4、Round 3 審查 a、SAI 審查 r1 與其修正。本節以下凡標 [verified] 的，都是這次在完整歷史的 clone 上重跑過的。

## 1. 有效 SAI 版本、啟用狀態與規格 SHA

- **有效規格**：SAI v1.1.0（凍結）＋ v1.1.1 ＋ v1.1.2（已核准），入口 [docs/SAI.md](docs/SAI.md) §0 [verified：讀 SAI.md §0]。
- **規格 SHA（可重現的定義）**：有效條款檔（v1.1.0 的 md 與 pdf、v1.1.1、v1.1.2）最後一次改動在 **`900394e`**（2026-10-24）[verified]。重跑：
  ```
  git rev-parse --is-shallow-repository      # 必須是 false；淺層 clone 先 git fetch --unshallow origin claude/commercial-grade-20261211
  git log -1 --format=%h -- docs/spec/roothinks_SAI_v1.1.0_2026-10-23.md docs/spec/roothinks_SAI_v1.1.0_2026-10-23.pdf \
      docs/spec/roothinks_SAI_v1.1.1_2026-10-24.md docs/spec/roothinks_SAI_v1.1.2_2026-10-24.md     # → 900394e
  ```
  舊記錄寫的 `a0f0c32` 是在淺層 clone 上量的（clone 邊界的合併 commit），重跑不出來，已更正（SAI 審查 r1 RT-SAI-01）。
- **條款檔 blob**（`git rev-parse HEAD:<路徑>`）[verified]：v1.1.0 md `0650fc3307133df081184b9f73cc1e7aee598026`、v1.1.0 pdf `f7caf683fda3c890557d7539fb96788b31ecebee`、
  v1.1.1 `46c4b75d98bc4c0203cecc49f8eb81f9c228f7bc`、v1.1.2 `75b9e319508062b97e69101410890bfba9d69a85`。
- **入口與登錄表 `docs/SAI.md`**：最後改動在 `00f726a`（2026-12-12，SAI 審查 r1 修正；只加入口說明與 §8.1 修訂紀錄，不改條款），blob `fefea6c4488b4f048aff2a86ad0f133f4f3940a3`
  [verified：`git log -1 --format=%h -- docs/SAI.md`；`git rev-parse HEAD:docs/SAI.md`]。之後再改 SAI.md 時，這兩個值要跟著更新。
- **提議中**：v1.2.0 商用等級修訂 [docs/spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md](docs/spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md)（SAI.md §8 PA-05）——**未啟用，等 Owner Gate**；
  最後改動 `5efcb78`，blob `c2c77e4aad8f3301630bd1880c015a9ab3e4297a` [verified]。
- **PA-01～PA-04**：仍是提議 [verified：SAI.md §8]，但**程式已在本分支執行**（起點 `a0f0c32` 帶進來）；各自的修訂紀錄（影響的介面、測試函式、相容、回退方式）在 SAI.md §8.1。合併前必須由 Owner 逐一決定（§8）。
- **實驗性科學候選**：NOUS PTSC Track 1 / EXP-PTSC-T1-001，未啟用（只有模擬）[verified：`experiments/EXP-PTSC-T1-001/prereg.md` 檔頭]。Track 2 與 NOUS Core：HOLD。

## 2. 目前階段、里程碑、分支與實作 SHA

- **階段**：商用等級 Round 3（前端與 UX）評分循環中。Round 3 **審查 a 已完成（72 分）**，Fix 4 已處理它的發現；**SAI 文件審查 r1 已完成（85 分）**，本次已修正。
  下一步是**全新的 Round 3 審查 b** 與**全新的 SAI 審查 r2**（§5）[reported：協調者的 SAI 修正規則（專案外 `root-phases/sai-fix-r1-rules.md`）]。
- **工作分支**：`claude/commercial-grade-20261211`（origin＝`SpadesZ/roothinks-1.0.1`）。**實作 HEAD**：看該分支的 `git log -1`；
  最後記錄：`5efcb78`（推送於 2026-12-12T12:07Z），CI run 48972324422 全部成功 [verified：`git ls-remote origin claude/commercial-grade-20261211`；`gh api .../actions/runs/48972324422/jobs`]。
  本檔自己的 commit 在那之後（只改本檔）；它的 CI 用 §13 的指令查。
- **最後一個改程式的 commit**：`a8eba27`（F3 後端驗證）；之後 `b63103d` 只加測試斷言，`6ff0690`、`00f726a`、`5efcb78` 只改文件 [verified：`git show --stat`]。
- **分支起點**：`codex/integration-hotfix-r7-20261102` @ `a0f0c32`（R7＋熱修 H1–H10 的整合候選）[reported：前一版本檔以 `git merge-base` 核對]。
- **main**：`9655546`，沒有包含任何 SAI v1.1.x 或商用等級工作；**沒有任何功能是 RELEASED** [verified：`git ls-remote origin refs/heads/main`；SAI.md §3]。
- **SAI 候選的位置**：SAI 候選（`0f1b6e6`）與前一版本檔（`f55fc73`）**已在工作分支上**（`git branch -r --contains 0f1b6e6` → `origin/claude/commercial-grade-20261211`）；
  origin 沒有 `sai/rt-candidate` 或任何 `sai/*` 分支 [verified：`git ls-remote origin 'refs/heads/sai/*'` 沒有輸出]。前一版說「在本機分支等 cherry-pick」已過時（RT-SAI-02）。

## 3. 已完成的工作與已驗證的交付

| 範圍 | 內容 | 狀態與證據 |
|---|---|---|
| SAI v1.1.x 與 R1–R7 | 研究流程、證據錨點、審閱範圍、出處、多篇比較矩陣、雙語閱讀、權限矩陣、熱修 H1–H10 | 已實作並測於隔離分支，未合併 [reported：SAI.md §3、ACCEPTANCE_MATRIX] |
| CG Phase 0、Phase 1、Round 2 | R0-1、R0-2；R1-1～R1-7；G6–G11、R2-1～R2-7 | Round 2 第二位審查者 94 分（舊標準）[reported：專案外 `reviews/roothinks-r2.md`]；Round 3 審查 a 判 Round 1／2 條件達成（依 CI 與抽查）[reported：`reviews/roothinks-r3a.md`] |
| CG Round 3 第一批（Fix 3） | 非阻塞提示與確認框、PAQ 先預覽、導覽列與進度、白話錯誤頁、Study 比較進度與停止、解析／翻譯可停止、快速篩選、`[n]` 出處、上傳檔名 XSS、登入保留輸入、UX_TASKS／UX_BENCHMARK | 審查 a 評過（見 §7） |
| **Fix 4**（`f55fc73..ff2a0bf`，17 個 commit） | 處理 Round 3 審查 a 的 H1、H2、M1～M6、L1～L7（逐項見下表） | 已推送；`ff2a0bf` 的 CI run 48969969274 五個 job 都成功 [verified：gh api]；**待審查 b 評分** |
| **SAI 審查 r1 的修正**（本次） | RT-SAI-01～14 的文件修正；對照 F3 時找到的後端缺陷（`a8eba27`）；R1-2 測試加斷言（`b63103d`） | 已推送；CI 見 §7 [verified]；**待 SAI 審查 r2** |

**Fix 4 逐項**（每列的 commit 訊息都有先紅紀錄 [reported]；標 [verified] 的是這次親自核對）：

| 審查 a 發現 | Fix 4 做了什麼 | 核對 |
|---|---|---|
| H1 Manuscript AI 起草對話的儲存型 XSS | `manuscript_soed.js` 的對話泡泡、草稿卡、系統訊息改成文字節點（`RtSafeHtml.appendText`），按鈕改 `addEventListener`；章節／全文 HTML 經 `RtSafeHtml.sanitize`（新檔 `app/static/js/safe_html.js`）；兩位使用者的 e2e | **部分**。渲染點修好 [verified：讀 `manuscript_soed.js` 的 `addBubble`／`addDraftCard`；`test/js/test_manuscript_chat_escaping.cjs` 在 `f55fc73` 的程式上紅（「使用者訊息泡泡：不可信文字被寫進 innerHTML」），在 HEAD 綠]。**審查要求的「拿掉 `'unsafe-inline'`」沒有做**：`script-src` 仍有 `'unsafe-inline'`（`app/__init__.py:656`），模板仍有約 99 個 inline `onclick` [verified：`grep -rn 'onclick=' app/templates \| wc -l`] |
| H2 Study 比較在手機寬度不能開始 | `study.html` 小於 768px 時側欄蓋滿畫面寬；`test_e2e_flows.py::test_study_compare_at_phone_width`；F4 測試改查主要控制項的位置 | 程式有 `@media (max-width: 767.98px)`（`app/templates/study.html:119`）[verified]；e2e 在 CI 綠 [verified：run 48969969274 e2e job]；本機缺 CDN 跳過 |
| M1 PAQ 三欄在窄螢幕不堆疊 | `paq.css` 小於 992px 時堆疊 | `app/static/css/paq.css:192` 有 media query [verified]；`test_key_controls_are_reachable_at_phone_width[paq-*]` 在 CI 綠 [reported：CI 通過，沒逐項看 log] |
| M2 沒帶 pid 時落到別人的專案、權限頁編造角色 | 只落在自己的專案，否則回 Dashboard；不存在的專案 404；不是成員就說不是成員 | `test/unit/test_own_project_fallback.py` 在 `f55fc73` 上 **5 failed**、HEAD 全過 [verified：2026-12-12 在 `f55fc73` 的 worktree 重跑] |
| M3 內部代碼與英文標籤 | 翻譯剩下的標籤；e2e 固定禁字清單擴到 29 個；`/setup` 功能名稱改白話（`test_setup_task_labels.py`） | 清單只抓清單上的字（UX_TASKS 已寫明不是「沒有內部用語」）[verified：讀 `test/e2e/test_e2e_pages.py` 的 `LEAKED_TERMS`] |
| M4 轉正是死路、立方體錯誤訊息誤導 | 轉正後開正式研究並提示「前往找文獻」；立方體失敗依原因說明、不顯示 HTTP 代碼（`paq_routes._cube_failure`） | `app/core_pro/paq/paq_routes.py:364` [verified]；`test_paq_cube_errors.py`、`test_e2e_paq.py` 在 CI 綠 [reported：CI] |
| M5 文件誇大或過時 | REPORT、HANDOFF、UX_TASKS 更正（`0a18a6e`） | REPORT 不再說「在本機、未推送」[verified：`git show 0a18a6e`] |
| M6 寫作任務沒有驗證 | UX_TASKS 加 T9；`test_e2e_manuscript.py::test_writing_task_draft_import_save_and_cite`；正確的起草假 LLM | 測試存在 [verified：grep]；CI 綠 [reported：CI] |
| L1～L5 | 表單錯誤在欄位旁、跳到主要內容、提示不擋按鈕、導覽列一行、HTML 不帶開發註解 | 跳到主要內容的連結在 `app/templates/_navbar.html:17` [verified]；其餘 [reported：`1b6bfb5` 訊息] |
| L6 CSP connect-src 太寬 | 只放行本站與 Google API | `test/unit/test_csp_connect_src.py` [verified：本機 unit 全過] |
| L7 卡片顯示 Unknown | 顯示「未填寫負責人」 | `app/static/js/dashboard.js:274` [verified] |
| L8 PAQ 生成不能取消 | **沒做** | 仍是待辦（§6、§10） |

## 4. 目前的工作、負責 agent 與寫入權

- **現在沒有 agent 在改 Roothinks**：Fix 4 已結束；SAI 修正代理（本次）推完本檔就結束 [verified：本次工作]。
- **Round 3 審查 b、SAI 審查 r2**：還沒開始，由協調者派全新獨立的 agent（OD-07）。
- **寫入權**：

| 檔案 | 擁有者 |
|---|---|
| 程式、測試、`.github/` | 協調者指派的修正代理（目前沒有） |
| docs/SAI.md、docs/spec/*、PROJECT_STATE.md、docs/ACCEPTANCE_MATRIX.md | SAI 維護者（協調者指派；目前沒有） |
| docs/commercial-grade/REPORT.md、HANDOFF.md | SAI 維護者；**例外**：修正代理可以更正審查點名的 Roothinks 過時句子或標為歷史（協調者的 Fix 4 規則，專案外 `root-phases/round3-fix4-rules.md`「Docs」節）[verified：讀該檔] |
| docs/commercial-grade/ACCEPTANCE_CRITERIA.md、PHASE_RESULTS.md、AUDIT_PROMPT.md | 協調者（條件只能加嚴，不能放寬）。**例外**：SAI 維護者可以把專案外條件原檔**逐字、只加不改**地同步進來 |
| docs/commercial-grade/UX_TASKS.md、UX_BENCHMARK.md | Round 3 修正代理 |
| 合併、分支保護、部署、憑證、刪 GitHub 分支 | **只有 Owner** |

- **ACCEPTANCE_CRITERIA.md 在 `0f1b6e6` 被 SAI agent 修改的授權**（SAI 審查 r1 RT-SAI-07）：協調者給 SAI agent 的書面規則（專案外 `root-phases/sai/sai-agent-rules.md`「What to produce」第 1 點）寫：
  “If the repo's docs/commercial-grade/ACCEPTANCE_CRITERIA.md lacks the Round 3 criteria … bring the missing parts into the repo (one place only)” [verified：讀該檔]。
  SAI 審查 r1 核對過搬入的內容與原檔一字不差、沒有刪除 [reported：`reviews/sai-roothinks-r1.md`「放寬條件比對」]。這是協調者的授權，不是 Owner 的；上表把它寫成 SAI 維護者的例外權限。
- **本次（SAI 修正代理）改了程式**：`app/project_portfolio/project_routes.py`（F3 後端驗證）與兩個測試檔，依據是協調者的 SAI 修正規則「code is the defect … change the code and tests to match the spec (with a red-first test)」[verified：讀 `root-phases/sai-fix-r1-rules.md`]。

## 5. 待辦與優先順序

1. **Round 3 審查 b**（全新獨立審查者，依 ACCEPTANCE_CRITERIA Round 3 評分，要跑真畫面截圖）與 **SAI 審查 r2**（全新獨立審查者）。**這是下一個已授權的工作**，由協調者派出 [reported：`root-phases/sai-fix-r1-rules.md`]。
   通過條件：連續兩位全新審查者都 >90 且無 Critical／High；每 repo 最多 5 輪（OD-08 與協調者的操作規則）。審查 a 是第 1 輪。
2. **Owner Gate**：v1.2.0 提議（PA-05）是否啟用、啟用哪些部分；PA-01～PA-04 逐一決定（§8）[proposed]。
3. Owner 把 `e2e`（與其他 job）設為 `main` 的必要狀態檢查 [reported：Fix 3 報告；前一版本檔以 `gh api .../branches/main/protection` 得到 404，本次未重查]。
4. 依審查 b 的結果修 §6 的缺口；其中 CSP `'unsafe-inline'`（審查 a H1 的一部分）與 PAQ 生成取消（L8）是已知未做。
5. 評分循環通過後：Owner 外部 audit → Owner 決定合併方式（v1.2.0 提議 §18 C-01、C-02）。

## 6. 已知缺陷、未解風險與外部阻礙

**前端與 UX（審查 a 之後仍開著）**
- CSP `script-src` 仍允許 `'unsafe-inline'`，模板約 99 個 inline `onclick`；沒有測試擋 `'unsafe-inline'`（F7 部分；審查 a H1 的修正建議之一）[verified：`app/__init__.py:656`；grep]。
- PAQ AI 生成（10–30 秒）沒有取消（U5；審查 a L8）[reported：Fix 4 沒有處理]；翻譯只在篇與篇之間停（UI 有說明）。
- F5「焦點可見」沒有自動測試；沒有「只用鍵盤走完整個主要任務」的 e2e [verified：驗收矩陣逐條表]。
- F3 只有「建立研究構想」表單有欄位旁錯誤的 e2e；登入、註冊、成員、設定頁沒有 [verified：同上]。
- 沒有 e2e：AI 找文獻、真 PDF 上傳與解析（Literature 處理狀態是合成的）、真 Word 下載內容、`/setup` 新增連線流程、轉正確認框按取消 [reported：UX_TASKS v1.1]。
- 對標做法：20 項中 8 項未做、8 項部分 [reported：UX_BENCHMARK §2]。
- 註冊頁出錯後不保留輸入 [reported：Fix 3 報告；本次未重查]。
- `a730263` 加的鍵盤焦點測試沒有在舊程式上證明先紅 [reported：Fix 3 報告]。
- 有樣式的權威截圖只在 CI artifact `roothinks-ux-screenshots`（保存 30 天）；Fix 4 的本機截圖在專案外 `root-review/ux/roothinks/fix4/`，拍照時用了只在本機的代理送出 SRI 相同的 Bootstrap 等檔案（repo 的載入方式沒改）[reported：UX_TASKS v1.1]。這個做法和「不繞過被擋主機」（v1.2.0 提議 §13 第 8 條）的界線待 Owner 確認（§8）。

**依賴**：`ff2a0bf` 的 dependency-audit job 兩次 pip-audit 都是 “No known vulnerabilities found” [verified：run 48969969274 job 150618302838 的 log]。沒有未處理的已知漏洞。
`google-generativeai==0.8.6` 停止支援（AUD-F9，延後；不是 pip-audit 的漏洞）。

**文件缺陷**
- D-1（REPORT／HANDOFF 過時）：**已由 Fix 4 `0a18a6e` 更正** [verified：`git show 0a18a6e`]。
- D-2：README 寫 Python 3.10+、依據「SAI v1.1.0」，與 3.12 基線和 v1.1.2 不一致 [verified：README 第 17、31 行]。

**延續的風險（SAI.md §4 仍有效，不重抄）**：科學推論品質未通過、Study 與翻譯品質 NOT MEASURED、歷史暴露未知、Python 3.12 正式遷移 NO-GO、NLLB 非商業授權 [reported：SAI.md §4]。
**其他**：Study 取消登錄表每個 process 一份，多 worker 時可能無效；這台工作機下載不到 torch，torch 相關程式沒在本機跑過；runtime lock 只改三個套件的版本，沒有整份用 uv 重建 [reported：REPORT §5、§7]。
`test/integration_e2e/`（含 PA-04 的寫入矩陣測試）不在 CI [verified：`.github/workflows/ci.yml` 只跑 `tests`、`test/unit`、`test/e2e`、`test/js`]。

**外部阻礙**：沒有產品模型憑證（Study 真模型評估 BLOCKED）；pytorch 下載主機被擋；本機 CDN 被擋（本機 e2e 有一部分依 CDN 的檢查會說明原因並跳過，CI 用 `ROOTHINKS_REQUIRE_E2E=1` 嚴格跑）[reported：SAI.md §4、Fix 4 commit `4fd3681`]。
本機 `test_data_safety_guard.py::test_symlinked_data_and_real_databases_are_refused` 在某些工作目錄會因環境失敗（審查 a 說在 `f55fc73` 與 `a0f0c32` 都失敗、CI 通過）；本次在 `/home/claude/roothinks-1.0.1` 的完整 unit 跑是通過的 [reported：roothinks-r3a；verified：本次本機 unit 2245 passed、0 failed]。

## 7. 最新測試結果、CI、審查分數與證據連結

- **CI run 48972324422**（`5efcb78`，2026-12-12T12:07Z 開始，12:15Z 完成）：security-regressions、unit、e2e、frontend-js、dependency-audit 五個 job 都是 success（job id 150625737285／150625737125／150625737270／150625736915／150625737183）；unit 的 log 含新的 `test_project_name_server_validation.py`；dependency-audit 兩次 pip-audit 都是 “No known vulnerabilities found” [verified：`gh api repos/SpadesZ/roothinks-1.0.1/actions/runs/48972324422/jobs`]。測試數量看 unit 與 e2e job 的 log。
- **CI run 48969969274**（`ff2a0bf`，Fix 4 最後一個 commit，2026-12-12T11:41Z）：dependency-audit、frontend-js、security-regressions、unit、e2e 都是 success
  [verified：gh api；job id 150618302838／150618303035／150618303116／150618303160／150618303220]。
- 這個分支較早的 run：48969174962（`4fd3681`）e2e failure（manuscript 頁 axe image-alt 等，`ff2a0bf` 修好）；48957805340（`f55fc73`）success；48955097118（`a730263`）success；48954291404（`4d7508e`）success；48953581297（`c8058bd`）failure [verified：`gh api .../actions/runs?branch=claude/commercial-grade-20261211`]。
- **本機**（本次，Python 3.12 venv）：`pytest tests test/unit` 全過（0 failed），`test/js` 16 個檔全過 [verified：本次執行]。本機 e2e 未跑（CDN 被擋，主要檢查要靠 CI 的 Chrome）。
- **UX 截圖**：CI artifact `roothinks-ux-screenshots`（每次 e2e job，30 天）；Fix 4 的本機截圖在專案外 `root-review/ux/roothinks/fix4/` [reported]；檔名對照 [UX_TASKS.md](docs/commercial-grade/UX_TASKS.md)。
- **需求→測試函式對照**：[ACCEPTANCE_MATRIX.md「商用等級條件逐條對照到測試函式」](docs/ACCEPTANCE_MATRIX.md)（G、R0、R1、R2、U、F 每條一列）。
- **審查紀錄**（分數依 Owner 規則第 4 點第 7 項記在這裡；專案外的報告路徑相對於 `/mnt/project-files/`）：

| 輪 | 審查的 HEAD | 標準 | 分數 | C/H/M/L | 報告（專案外） |
|---|---|---|---|---|---|
| 獨立 audit | `16fd3da` | — | 未打分；Phase 0 部分、Phase 1 不通過 | High 2、Medium 4、Low 6 | `root-review/audit-work/roothinks.md` |
| Round 2 審查 #1 | `74d15e0` | Round 2（舊） | 89 | 0/0/1/5 | `root-phases/reviews/roothinks-r1.md` |
| Round 2 審查 #2 | `83914fb` | Round 2（舊） | 94 | 0/0/0/5 | `root-phases/reviews/roothinks-r2.md` |
| **Round 3 審查 a**（第 1 輪） | `f55fc73` | Round 3 | **72**（有 High，上限 80） | **0/2/6/8** | `root-phases/reviews/roothinks-r3a.md` |
| **SAI 文件審查 r1** | `f55fc73` | SAI 治理（9 項，通過線 90） | **85** | **0/0/5/9** | `root-phases/reviews/sai-roothinks-r1.md` |
| Round 3 審查 b | — | Round 3 | 未開始 | — | — |
| SAI 文件審查 r2 | — | SAI 治理 | 未開始 | — | — |

  Round 2 的 89、94 在 Round 3 標準下不算「連續兩位」[reported：ACCEPTANCE_CRITERIA Round 3「評分」]。
  協調者對「分數要不要寫進本檔」前後有兩種規則：Fix 4 規則說不寫（避免錨定審查者），之後的 SAI 修正規則說要寫（Owner 規則第 4 點第 7 項）。本檔照較新的 SAI 修正規則 [verified：讀兩份規則檔]。

- **SAI 審查 r1 的 14 個發現與處理**：

| ID | 嚴重度 | 處理 | 位置 |
|---|---|---|---|
| RT-SAI-01 規格 SHA 不可重現 | Medium | 已修：改成可重現的定義與指令 | 本檔 §1；v1.2.0 提議 §0 |
| RT-SAI-02 交接資訊過時 | Medium | 已修：HEAD、CI、候選分支說法 | 本檔 §2、§4、§14 |
| RT-SAI-03 需求→測試只到檔案 | Medium | 已修：每條一列到測試函式；找到 F3 後端缺陷並修（`a8eba27`）；R1-2 測試加斷言（`b63103d`） | ACCEPTANCE_MATRIX |
| RT-SAI-04 規範來源在 repo 外 | Medium | 部分：路徑、sha256、決策頁原文、Owner 逐字原話進 repo；NOUS 全文待 Owner（公開 repo） | v1.2.0 提議 §12、§17.1；§8 |
| RT-SAI-05 PA-01～04 缺修訂欄位 | Medium | 已修：SAI.md §8.1；本檔 §8 列為合併前必須決定 | SAI.md §8.1 |
| RT-SAI-06 帳本準確不在不變條件 | Low | 已修：§6 第 9 條（提議文字） | v1.2.0 提議 §6 |
| RT-SAI-07 寫入權矛盾 | Low | 已修：記錄協調者書面授權，列為例外 | 本檔 §4 |
| RT-SAI-08 缺 OD-13 | Low | 已修 | v1.2.0 提議 §12、§13 |
| RT-SAI-09 發佈關卡把只產報告的 job 當關卡 | Low | 已修：五個 job 照跑，另加「報告已審閱」 | v1.2.0 提議 §11 |
| RT-SAI-10 prereg 標「規範」 | Low | 已修 | v1.2.0 提議 §17 |
| RT-SAI-11 HANDOFF:7、SAI.md 檔頭 | Low | 已修 | HANDOFF、SAI.md |
| RT-SAI-12 v1.0.1 PDF 不在 repo | Low | 待 Owner：已記錄「不在 repo、雜湊未知」 | SAI.md §0；§8 |
| RT-SAI-13 待辦沒有 Implemented and verified／Under evaluation | Low | 已修 | 本檔 §10 |
| RT-SAI-14 評分權重重抄 | Low | 已修：§10 只引用 | v1.2.0 提議 §10 |

## 8. 待決與已核准的 Owner 決策

**已核准**：OD-01～OD-10、OD-12、OD-13（對本 repo 有效的部分與 Owner 逐字原話見 SAI v1.2.0 提議 §12）；NOUS PTSC v0.2.1（Track 1 GO、Track 2 與 NOUS Core HOLD）；v1.1.0 凍結、v1.1.1／v1.1.2 核准
[reported：專案外 `root-phases/sai/OWNER_DECISIONS.md`（sha256 `f00d3660…`，全文雜湊見 v1.2.0 提議 §17.1）；SAI.md §0]。
OD-11、OD-14 只關於 ASR 與 Rootmedicals，不適用。

**待決**（合併前必須決定的放前面）：
1. **PA-01～PA-04：程式已在本分支執行但未核准**。合併前逐一核准或排除（各自的回退方式在 SAI.md §8.1；v1.2.0 提議 §18 C-02）。
2. 啟用 v1.2.0 提議（PA-05）——全部或部分。
3. SAI v1.2.0 提議 §18 的 C-01（合併順序和 SAI.md §5 的關係）、C-03（截圖證據放哪裡、保存多久）。
4. 把 `e2e` 等 job 設為 `main` 的必要檢查。
5. NOUS PTSC v0.2.1 全文是否放進 repo（本 repo 是公開的；目前只放決策頁原文與 sha256，見 v1.2.0 提議 §17.1）。
6. 原始基底 v1.0.1 PDF 是否放進 `docs/spec/`，或記錄 sha256 與保存位置（SAI.md §0）。
7. 「SAI 維護者可逐字同步專案外條件進 ACCEPTANCE_CRITERIA.md」的例外權限（§4）——目前是協調者授權，Owner 未表示。
8. 審查者與 Fix 4 為了看樣式，用本機代理送出 SRI 相同的 CDN 檔案（只用於截圖與審查，不在 repo 的測試裡）；這和「不繞過被擋主機」的界線是否要寫成規則（審查 a 建議）。
9. 正式站 VM 何時照 [HANDOFF §5](docs/commercial-grade/HANDOFF.md) 搬遷。
10. 取消發生在 provider 回傳後仍記為取消、token 照記；prereg K4 門檻暫定 0.05；樣本數規則 [reported：REPORT §5]。
11. EXP-PTSC-T1-001 真實 provider run 的 Owner Gate（前置見 SAI v1.2.0 提議 §15）。
12. SAI.md §3.1 發佈前五項 Owner 動作；SAI.md §3.5 的 H10 日誌權限是否在上線後重新開放；Gate D 新模型與相依。
13. **LAVA-Cowork 舊工作分支**：Roothinks 從來不在 LAVA-Cowork 群組，**沒有要刪的分支**。LAVA-Cowork/LAVASR 與 LAVA-Cowork/rootmedicals 的工作分支刪除已由 Owner 核准（OD-11、OD-13），但這台機器不能刪 GitHub 分支，要 Owner 在 GitHub 上刪 [reported：OWNER_DECISIONS.md「Not decided」]。

## 9. 研究結果（含負結果）

| 研究 | 結果 | 證據 |
|---|---|---|
| EXP-PTSC-T1-001 | **沒有任何真實結果**。只用假 provider 跑通框架；輸出帶 `simulation: true`，不代表任何效果 [verified：prereg 檔頭] | prereg.md |
| 科學建議引擎 `advisory-rules-4` | 產品 SUPPORT TP 1、CONTRADICT TP 0、UNKNOWN 299／300；科學品質**未通過** [reported：SAI.md §3] | SAI.md §3 |
| I11 WordNet 語意擴充 | **負結果，不採用**（130 → 130） [reported] | ACCEPTANCE_MATRIX「I11」、`docs/engineering/SAI_I11_SEMANTIC_NEGATIVE_RESULT_2026-10-24.json` |
| I13 Gate A（VerbNet／PropBank 謂詞框架） | **FAILED RESEARCH**：決定性 2／300，未過 G6／G7 [reported] | `docs/engineering/SAI_I13_GATE_A_RESULT_2026-10-25.json` |
| I12 語意資源可行性 | 未整合 [reported] | `docs/engineering/SAI_I12_DELIVERY_2026-10-25.md` |
| 科學天花板分析（Cloud R1） | 188 個主張：結構可救 149、沒檢索到 28、閘門擋下 10、已正確 1；依規則 Gate D 值得做（待 Owner）[reported] | `docs/engineering/SCI_HEADROOM_RESULT_2026-10-26.json` |
| Study 真模型回答品質、翻譯品質 | NOT MEASURED／BLOCKED [reported] | SAI.md §4 |
| 翻譯工具比較（只用公開來源） | 見 §11 [reported] | `docs/engineering/TRANSLATION_RESEARCH_2026-10-26.md` |

## 10. 改進待辦與未解假說

分類用 Owner 的詞：Hypothesis／Proposed／Under evaluation／Validated／Rejected／Deferred／Approved for implementation／Implemented and verified。
「Implemented and verified」在這裡指：已實作，而且有一位不是作者的審查者核對過（附哪份報告）。「Under evaluation」指：已實作，等下一位審查者評分。

| 項目 | 分類 | 來源 |
|---|---|---|
| Round 2 審查 #1 的 M1、L1～L5 修正 | Implemented and verified | 第二位審查者核對 [reported：`reviews/roothinks-r2.md`] |
| 比較矩陣可見的停止按鈕（AUD-F5 剩餘限制） | Implemented and verified | 審查 a：Study 比較可以停止 [reported：`reviews/roothinks-r3a.md`]；e2e `test_study_compare_stop_reaches_the_real_backend` |
| PAQ 先預覽再採用、可復原；文獻快速篩選與復原（U6） | Implemented and verified | 審查 a 判 U6 達成 [reported：roothinks-r3a] |
| Round 2 審查 #2 的 L1～L5 修正 | Under evaluation（審查 a 判 Round 1／2 條件達成，但沒有逐項點名） | commit `dd54f72`、`539040e`、`99c2a94` |
| Fix 4：審查 a 的 H1（渲染點）、H2、M1～M6、L1～L7 | Under evaluation（待 Round 3 審查 b） | §3 Fix 4 表 |
| F3 後端名稱驗證和前端一致 | Under evaluation（待審查 b） | `a8eba27` |
| CSP 拿掉 `'unsafe-inline'`，改掉剩下的 inline onclick（審查 a H1 的一部分） | Proposed | 審查 a；§6 |
| PAQ AI 生成可取消（審查 a L8、U5） | Proposed | 審查 a |
| 「焦點可見」的自動測試；只用鍵盤走完主要任務的 e2e（F5） | Proposed | 驗收矩陣逐條表 |
| 其他表單（登入、註冊、成員、設定）的欄位旁錯誤 e2e（F3） | Proposed | 驗收矩陣逐條表 |
| 補 e2e：AI 找文獻、真 PDF 解析、真 Word 下載內容、`/setup` 新增連線、轉正確認框取消 | Proposed | UX_TASKS v1.1 |
| 對標第 8、10、11、13、16、17、18、20 項（未做）；第 1、3、4、5、9、12、15、19 項（部分） | Proposed | UX_BENCHMARK §2 |
| 註冊頁出錯保留輸入 | Proposed | Fix 3 報告 |
| 為鍵盤焦點測試補先紅證據 | Proposed | Fix 3 報告 |
| 有樣式截圖的長期保存（或在 repo 記雜湊） | Proposed（待 Owner，C-03） | SAI 工作 |
| `test/integration_e2e/`（PA-04 寫入矩陣等）進 CI | Proposed | 本次 SAI 修正（§6） |
| `google-generativeai` → `google-genai`（AUD-F9） | Deferred | REPORT §5 |
| Study 取消在多 worker 下有效 | Deferred | REPORT §5 |
| PTSC E 組「等資源」從等呼叫次數改為等 token；fixture-v2（獨立的錯誤假說標註）；樣本數規則 | Under evaluation | REPORT §5；prereg |
| 沒有斜線的開頭標記只靠同形字表 | Hypothesis（殘餘風險） | REPORT §7 |
| 整份 lock 用 uv 重建、含 torch、重建映像；`validation/python312/requirements.lock` 升級 | Proposed（被下載主機擋） | REPORT §5、§7 |
| NOUS：假說產生器＋LLM 反證檢索器在檢查點交換（EXP-PTSC-T1-001 的產品化方向） | Hypothesis（需 Owner Gate 與 SAI 修訂） | 專案外產品藍圖 2026-12-11 |
| Track 1 控制層接進產品流程 | Hypothesis（需 SAI 修訂） | SAI v1.2.0 提議 §15 |
| Gate D（spaCy／依存剖析） | Deferred（待 Owner 授權新模型與相依） | SAI.md §4、§5 |
| Study 真模型評估（協議 v2 已登記） | Deferred（缺憑證） | SAI.md §5 階段 2 |
| NLLB 授權或換引擎 | Deferred（OD-01） | SAI.md §4 |
| Python 3.12 正式遷移 | Deferred（NO-GO） | SAI.md §4 |

## 11. 被否決的做法與理由

只列報告或證據裡有的；沒有量測的欄位寫「無量測」。

| 做法 | 測試版本與環境 | 原假說 | 評估條件 | 基準 | 結果 | 否決理由 | 剩下的不確定 | 何時值得重評 |
|---|---|---|---|---|---|---|---|---|
| WordNet 擴充謂詞詞表（I11） | `780e1e1`，WordNet 3.0（nltk_data），產品引擎 `advisory-rules-4` | 擴充謂詞能把棄權 130 降到 ≤115 | I11_PROTOCOL 先提交後量測；dev 300 案；四個硬閘門 | 凍結基線 `9deaa94`（130） | 130 → 130，dev 300 案逐案位元相同 | 未達預先固定的效果門檻；瓶頸是謂詞覆蓋與單謂詞紀律互相抵銷 | dev 已曝光；只試了詞表法 | 有真正的句法剖析或語意關係模型（Gate D）且有新預先登記 |
| 謂詞框架規則（I13 Gate A，VerbNet＋PropBank） | `5b02f3c`；協議 `87f7b39` | 框架規則能產生 ≥6 個正確的決定性判定 | 預先登記 G6／G7；dev 300 案；盲稽核抽 40 | 決定性 1／300 | 決定性 2／300；框架 2／2 錯 | 未過 G6（TP 2 < 6）與 G7 | 稽核者是實作者；dev 已曝光 | 依存剖析獲授權、新預先登記、sealed holdout |
| deep-translator 套件 | Cloud R1 `cfd488c`，Python 3.12 | （否決的是相依）有 advisory PYSEC-2022-252 | 差異測試 2,000＋23 案 | 原套件行為 | 自有客戶端 0 差異；pip-audit 1 → 0 | 安全 advisory 與兩個缺陷 | 線上 Google 沒實測（403） | 上游維護並解除 advisory，且有比自有客戶端更好的理由 |
| 引文比對用 NFKC | Study R2 `4fb65e9` | — | 測試 B7–B10 | — | 無量測（設計決定） | 會改變科學記號（PA-02） | 無 | 有不改符號、可逆的正規化方法 |
| 雙語閱讀渲染行內數學 | R7 | — | — | — | 無量測（設計決定） | 渲染會改文字，引文對不上伺服器錨點 | 無 | 有能保留文字位移對照的渲染方式 |
| 翻譯器失敗時換三個 task_id 重打（AUD-F4） | `b0e68bc`，假 provider | — | 先紅測試 | — | 一次翻譯 6 次送出（應 2）；每段 4 次；失敗後 11 次逐塊呼叫 | 重試相乘、帳本失真 | 無 | 新的備援必須先通過單一請求鏈測試 |
| Gemini SDK 內建重試（AUD-F1） | `16fd3da`，gRPC 假 stub 永遠 503 | — | max_retries=1、逾時 6 秒 | 帳本 2 列 | 實際送出 15 次，返回後 12 秒累計 22 次 | 隱藏重試、不落帳 | 只在假 stub 量 | 換 SDK（AUD-F9）時，新 SDK 的重試也要關掉並落帳 |
| 自動載入的 `docker-compose.override.yml`（開發模式）（AUD-F2） | `16fd3da` | — | 讀 compose 與舊 HANDOFF（推測） | — | dev 模式會跳過金鑰檢查、關驗證 | 正式站可能跑在 dev 模式 | 看不到 VM 上的實際檔案 | 不重評；開發設定只能用 `-f` 明確指定 |
| 超限訊號直接丟掉（AUD-F12） | `16fd3da` | — | 讀程式 | — | 同片段第二個有效反例會遺失 | 改為延後並交回 | 無 | 不重評 |
| e2e 把 CDN 改導到本機 npm 副本 | WIP `be86275` | 讓被擋的 CDN 頁面在本機也能測 | — | — | 等於繞過被擋的主機 | 違反「不繞過被擋主機」；已移除並有測試防止回來（`6b2db1d`） | I11 曾在測試裡用本機副本加 SRI 核對，兩種做法的界線沒有寫成規則 | Owner 授權把資產隨產品一起提供（vendoring＋SRI）時 |
| 用 `str.replace("<head>")` 注入 JS 錯誤收集 | WIP `be86275` | — | 在 WIP 伺服器實測 | — | "/" 與 "/submit" 沒裝上，只有 "/literature" 裝上 | 注入到 header 註解裡 | 無 | 不重評 |
| Immersive Translate、REA | 只讀公開來源，沒安裝 | — | 2026-10-26 研究 | — | — | Immersive 會把整份 PDF 上傳給第三方；REA 不安裝，也不逆向專有軟體 | 多數來源只讀到摘要 | 有不外傳文件的自架版本或授權改變時 |
| BabelDOC | 同上 | — | 同上 | — | — | **延後，不是否決**：AGPL-3.0，整合前要授權審查 | 同上 | Owner 處理授權問題時（OD-01） |

## 12. 重新評估被否決做法的條件

見 §11 最後一欄。共通規則：模型能力、硬體、科學知識、相依、價格或可用證據改變，可以成為重評理由；
但**沒有新的假說或改變的條件，不得重跑失敗的實驗**；歷史否決不代表技術永遠較差（Owner 治理規則第 5 點）。

## 13. 交接資訊


**對齊有效 SAI（提議，2026-12-12，等 Owner Gate）**：擁有者核准啟用本 SAI 之後，每一個做實作或審查的代理（含子代理、修正者、審查者）都要先照上面的接手順序讀**有效的** SAI，再開始工作，工作內容要對齊它。發現程式、文件、測試或任務說明和有效 SAI 不一致時，只能二選一：當成缺陷修正（附先紅的測試），或寫成提議的 SAI 修訂交給擁有者；**不得默默改變行為或規格**，也不得放寬條件。啟用前，這條規則和本 SAI 一樣只是提議。擁有者原話（2026-12-12 12:30）：「我同意啟用後其他子代理要對齊sai不要跑偏」。

**接手順序**（Owner 治理規則第 6 點）：
1. 讀 [docs/SAI.md](docs/SAI.md)（§0 有效版本、§4 限制、§8 提議與 §8.1 PA 修訂紀錄）與它引用的規格；提議稿 [v1.2.0](docs/spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md) 只當提議讀。
2. 讀本檔。
3. 核對 repo、分支與 SHA：
   ```
   git remote -v                                               # 必須是 SpadesZ/roothinks-1.0.1（OD-13：不碰 LAVA-Cowork）
   git fetch origin claude/commercial-grade-20261211
   git rev-parse --is-shallow-repository                       # false；否則 git fetch --unshallow，規格 SHA 才量得對（§1）
   git rev-parse origin/claude/commercial-grade-20261211       # 與 §2 的最後記錄比對；之後若只多本檔的 commit 是正常的
   gh api "repos/SpadesZ/roothinks-1.0.1/actions/runs?branch=claude/commercial-grade-20261211&per_page=3"
   ```
   和本檔不同時，先回報差異，再用證據更正本檔。
4. 看 §8 待決的 Owner 決策與 §4 寫入權。
5. 看程式、測試與證據（下面）。
6. 確認下一個授權的工作（§5）。不要把對話摘要當成規格。

**怎麼跑測試**（Python 3.12；細節與環境變數見 [HANDOFF §3](docs/commercial-grade/HANDOFF.md)）：
```
PYTHONPATH=$PWD PYTHON_DOTENV_DISABLED=1 SOCKETIO_ASYNC_MODE=threading HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 EASYOCR_DOWNLOAD_ENABLED=0 \
  python -m pytest tests test/unit -q -p no:cacheprovider --tb=short
for f in test/js/*.cjs test/js/*.js; do node "$f" || echo "FAIL $f"; done
```
瀏覽器 e2e 在 `test/e2e/`（本機用 WebKitGTK＋`xvfb-run -a`；CI 用 Chrome 並設 `ROOTHINKS_REQUIRE_E2E=1`；本機連不到 CDN 時依 Bootstrap／Plotly 的檢查會說明原因並跳過）。
完整 CI 定義在 `.github/workflows/ci.yml`。app 的資料目錄要放在 clone 外面，否則 `data/` 守門測試會讓整次失敗。

**證據在哪裡**：
- CI 紀錄與 artifact：GitHub Actions（run id 見 §7）。
- 需求→測試函式：[docs/ACCEPTANCE_MATRIX.md](docs/ACCEPTANCE_MATRIX.md)「商用等級條件逐條對照到測試函式」；v1.1.x 的證據在同檔其他節與 `docs/engineering/`。
- 商用等級：`docs/commercial-grade/`（條件、報告、UX）；先紅後綠的失敗訊息在各 commit 訊息裡。
- 專案外（審查者與協調者的紀錄，不在 repo；路徑相對於 `/mnt/project-files/`）：`root-phases/`（reviews、規則檔、OWNER_DECISIONS）、`root-review/`（audit、產品藍圖、NOUS PTSC 文件、截圖）。
  有約束力的專案外來源與 sha256 在 v1.2.0 提議 §17.1。

**不能做的事**：見 SAI v1.2.0 提議 §13；最重要的是不合併、不推 `main`、不自行啟用提議、不降低條件、不用真實 provider、不碰 LAVA-Cowork 的 repo。

## 14. 最後核對時間

2026-12-12T12:20Z（UTC），由 SAI 修正代理依上面標 [verified] 的指令核對；當時實作 HEAD 是 `5efcb78`，CI run 48972324422。
前一版：2026-12-12T09:15Z（SAI agent，HEAD `a730263`）。
