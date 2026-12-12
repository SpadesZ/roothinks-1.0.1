# Cloud primary 接手文件

> 文件權威：**歷史**（R7 時點的接手文件），不再更新。現行規格看 `docs/SAI.md`，目前狀態看 `PROJECT_STATE.md`。（2026-12-12 標註）

溝通及實作報告用繁體中文。**每完成一步就更新本文件。** 目前狀態：**R7 開發候選**（多篇比較矩陣、雙語閱讀、日誌出處、遷移演練、端到端驗收，`codex/study-r7-20261101`）；安全熱修最新 `8fd515f`（H1–H10）待 Owner；整合分支 `codex/integration-hotfix-r7-20261102`。都未合併、未部署、未輪替憑證。規格與整體狀態以 [`docs/SAI.md`](../SAI.md) 為唯一入口。

最後完整驗證點：R7 `8831f8b`，1,819 通過／50 略過／0 失敗；驗收 69＋89＋33＋7 項全過；遷移演練 13／13。之前：R6 `da27392`，1,777 通過／50 略過／0 失敗；瀏覽器 69／69。之前：R5 `bf5716e`，1,736 通過／50 略過／0 失敗；熱修 `8fd515f` 在 3.10 是 1,153 通過＋1 個 main 既有失敗。之前：R4 `457d887`，1,705 通過／50 略過／0 失敗（見下方 R4 段）；更早的 `aa8ff3e`（R2 資料防護）為 1,553 通過／50 略過／0 失敗。
已推送個人倉庫（`7c905b5` 起）；推送前後核對，main、整合分支與其他所有分支的遠端 SHA 都沒變。

## 角色與邊界

- 你是 RootThinks v1.0.1 的**主要實作工程師**。Owner 與 ChatGPT 是獨立稽核與決策層。本機 agent 不再主導實作，
  除非需要只有本機才有的資源，否則不要委派給它。
- 只推個人倉庫 `SpadesZ/roothinks-1.0.1` 的 `codex/` 分支。不 merge main、不部署、不碰 LAVA-Cowork、
  不讀正式秘密或 sealed holdout、不弱化測試或科學門檻、不宣稱沒做的外部驗證已通過。
- 擴大網路／模型存取、引入重大新架構或授權風險之前，先問 Owner。
- 研究者自主：UNKNOWN 或任何科學建議都不能阻擋寫作、保存、匯出。

## 從哪裡接手

- 線性堆疊：整合 `29e87c6` → `codex/py312-cloud-primary-20261026`（R1、R2 資料防護）→ `codex/study-coresearch-20261026`（Study R1）
  → `codex/study-coresearch-r2-20261026`（Study R2，**最新**）。先 fetch 並核對遠端 SHA；以上都不在 `main`。
- 先讀 `docs/SAI.md`（唯一入口；§8 提議修訂待 Owner 核准）。
- 必讀：`CLOUD_PRIMARY_R1_DELIVERY_2026-10-26.md`、`CLOUD_PRIMARY_R1_EVIDENCE_2026-10-26.json`、
  `PY312_LOCAL_FIRST_DELIVERY_2026-10-26.md`、`PY312_DEPENDENCY_RECONCILIATION.md`、`GATE_D_PROTOCOL_DRAFT_2026-10-26.md`、
  `SCI_HEADROOM_RESULT_2026-10-26.json`。

## 雲端 3.12 開發環境（可重現）

```sh
/usr/bin/python3.12 -m venv <venv>
# 去掉 torch／torchvision 兩個 URL 項目（PyTorch index 在雲端 403），其餘照 hash 安裝
awk '/^[A-Za-z0-9]/{skip=/^(torch|torchvision) @/} !skip' requirements-py312.lock > <lock-no-torch>
<venv>/bin/pip install --require-hashes --no-deps --only-binary=:all: -r <lock-no-torch>
<venv>/bin/pip install --require-hashes --no-deps -r requirements-test.lock
env -u DATABASE_URL -u SECRET_KEY -u FERNET_KEY -u NLTK_DATA APP_ENV=test \
  <venv>/bin/python -m pytest test/unit tests test/integration_e2e test/integration_smoke -q -p no:cacheprovider
```

預期：0 失敗、50 略過（34 NLTK、13 WordNet、2 Windows、1 正式 DB）。`pip check` 只會報 easyocr 缺 torch／torchvision。
**根目錄 `conftest.py` 三層防護**：`data/` 有檔案、是 symlink、或 `DATABASE_URL`／`DATA_ROOT` 指向非暫存真實資料時拒跑（exit 4）；
寫入 `data/` 的動作在發生前丟 `PermissionError`；事後比對仍在。看到這些訊息要找出寫入來源，不要繞過。
Flow B debug 輸出在 `DATA_ROOT` 不可用時不再寫到 repo `data/`（`FlowBDataRootUnavailable`，只記 warning）。

## 不可誤讀

- deep-translator 已移除；Google 翻譯改走 `literature_quick_google.py`。線上 Google 在雲端 403，沒有實測。
- 天花板分析是**診斷**：149／188 的瓶頸在語意比對。它不代表 Gate D 會成功。
- Gate D **尚未核准**。不要下載 spaCy 或模型；協議草案已寫好，核准後照協議執行，不事後調參。
- 本輪沒有重建 Docker 映像；正式映像需要在可連網環境重建一次（鎖定檔少了 3 個套件）。

## R2 進度（2026-10-26）

| 項目 | 狀態 |
|---|---|
| R2-1 事前阻擋＋執行前拒跑 | 完成，`aa8ff3e`；負向測試 `test/unit/test_data_safety_guard.py`（24） |
| R2-2 Flow B debug fail closed | 完成，`aa8ff3e`；`test/unit/test_flowb_debug_data_root.py`（5） |
| R2-3 Gate D spaCy 隔離實驗 | **暫停**（Owner 中斷）；尚未下載任何東西 |
| R2-4 Google 失敗行為＋證據矩陣 | **暫停** |
| 翻譯逆向研究（Immersive／BabelDOC／REA） | **暫停**；沒有安裝 REA、沒有改 agent 設定 |

## Study 共研升級（2026-10-26，停在 Owner Gate）

- 分支 `codex/study-coresearch-20261026`（從 `27f5862` 開出）。交付報告：`STUDY_CORESEARCH_DELIVERY_2026-10-26.md`；
  設計與驗收標準：`STUDY_CORESEARCH_DESIGN_2026-10-26.md`（先於程式碼 commit）。證據截圖：`study_coresearch_evidence/before|after/`。
- 後端：`app/core_pro/study/study_anchors.py`（錨點與引文核對）、`study_evidence_notes.py`、`/api/study/evidence_notes/*`、
  `/api/study/chat` 的 `mode`＋`selection`、`/api/mentor/mentees/<id>/study-reviews/<pid>`、`security.mutate_versioned_json`。
- 前端：`study_view.js`（錨點屬性、頁碼順序、選字動作列、`revealAnchor`）、`study_chat.js`（`askAboutSelection`、`appendStructured`）、
  `study_evidence.js`（草稿、接受、清單、留言、審閱、匯出）、`mentor.js`（Study 審閱請求區塊）。
- 測試：`test_study_anchors.py`、`test_study_evidence_notes.py`；瀏覽器：`study_coresearch_fixture.py`（port 8894）＋
  `STUDY_PHASE=before|after NODE_PATH=/opt/node-tools/node_modules I12_VENDOR_DIR=<vendor> node --require ./test/integration_e2e/vendor-route.cjs test/integration_e2e/study_coresearch_browser.cjs`。
  每次跑 after 前要重啟 fixture（after 預設伺服器上沒有證據筆記）。vendor 目錄是 npm 發佈的 bootstrap／katex 等真品（I12 下載，不在 repo）。
- 重要限制：教授是 viewer，既有 Study ACL 讓 viewer 讀整個 Study；「只看已請求審閱」是導師介面範圍，不是存取控制（要改需 Owner 核准）。
  沒有用真模型量測品質（只用模型替身證明假引文會被擋）。

## Study R2（2026-10-26，停在 Owner Gate）

- 分支 `codex/study-coresearch-r2-20261026`（從 R1 `1e06c9f` 開出）。交付：`STUDY_R2_DELIVERY_2026-10-26.md`；設計：`STUDY_R2_DESIGN_2026-10-26.md`；
  評估協議：`STUDY_R2_EVAL_PROTOCOL_2026-10-26.md`；證據：`study_r2_evidence/`。
- 權限：`security.is_review_scoped`（viewer＋已接受的教授邀請）。Study 白名單 `_REVIEW_SCOPE_ENDPOINTS`；**新增 Study 端點預設不開放給審閱身分**，需要時要明確加入並補測試。
- 語意：不要再用 verified 描述引文比對；`TEXT_FOUND`（含 `ambiguous_in_block`）可作原文事實，`LOCATED` 才有 start／end。
- 所有權：只有作者 `update`／`review`；其他人用 `suggest`，作者 `suggestion` accept／decline（需 `base_rev`）。
- 探針：`python test/integration_e2e/study_r2_probe.py <out.json>`（真邀請流程，前後對照）。
- 評估：`python scripts/study_r2_eval.py --dry-run|--simulate faithful|adversarial --out x.json`；真模型需要產品憑證與 `--live --confirm-spend`（**未執行**）。
  `--live` 會用 `create_app()` 的正式設定，**不要在 repo 測試環境跑**。
- 待 Owner：PA-01／02／03（`docs/SAI.md` §8）、模型憑證與預算、舊 MentorLink 教授是否收窄、Literature／PAQ 的教授範圍。
- 最終狀態：程式凍結 `4fb65e9`（完整回歸 1,620／50／0）；瀏覽器 40／40 於 `c100ac3`；驗證結果文件 `b70599f` 已推送並核對遠端，
  其後只有本接手文件的更新 commit。main、R1、py312 分支遠端 SHA 未變。

## R7（2026-11-02，最新）

- 分支 `codex/study-r7-20261101`（從 R6 `d5382c5`）；整合分支 `codex/integration-hotfix-r7-20261102`（R7＋熱修 `8fd515f`）。SAI §3.5。證據：`study_r7_evidence/`。
- **比較矩陣**：
  - 後端 `study_matrix.py`，紀錄格式 `roothinks.study.matrix/2`。比較器 `task_6comp.py` 的 prompt 要求逐字引文、狀態與可比性，不准排名。
  - 每篇的字數預算由 `STUDY_MATRIX_PAPER_CHAR_BUDGET` 設定，預設 9,000。
  - 前端 `study_matrix_view.js`；`study_view.renderMatrix` 只是轉呼叫。`study_core.runTask6` 會呼叫 `studyMatrixView.runFromSidebar`。
  - 合成資料：`matrix_fixture_papers.py`，專案 `STUDYMX-p`，4 篇論文、舊紀錄、比較器替身。
- **閱讀介面**：`study_view.js` 的閱讀器部分加上 `study.css` 的 R7 段。合成論文 `reading_ui_fixture_paper.py`（`synthetic_r7_reading`）；瀏覽器檢查 `reading_ui_r7_browser.cjs`。
- **日誌出處**：
  - `log_provenance.py`：`adopt_process_pid`、`global_scope`、`read_tail_lines`；只認行首的標記。
  - `llm_usage.run_in_context`；Flow B 子程序要帶 `--pid`，而且要和環境變數一致才會採用。
  - 熱修 H10：`literature_debug_routes._runtime_log_for_caller`，一般成員只拿行數。整合分支保留這條規則。
- **遷移演練**：`scripts/repro/migration_rehearsal.py --main-tree <main checkout>`，約 3 分鐘，結果應是 13/13。不會在任何 checkout 建立 `data/`。
- **端到端驗收**：
  - `PY=<python> VENDOR=<vendor> NODE_PATH=<playwright> test/integration_e2e/r7_acceptance.sh <輸出目錄>`，約 6 分鐘，四段都要 exit 0。
  - fixture 會用到兩個掛鉤：矩陣、閱讀論文。少了任何一個，相關的檢查都會失敗。
- **整合分支**：H10 的衝突保留 R 堆疊的 `literature_bflow.py`。熱修測試的日誌夾具改成帶出處欄位的格式。成員看日誌採 H10 規則，所以 `test_acl_cross_module.py` 的 Flow B 測試改成管理員檢查。完整回歸 `ea7772d` 是 1,848／50／0。
- **注意**：
  - 截圖（`*.png`）被 `.gitignore` 排除，只存 JSON 與 aria 快照。
  - 同時跑多個助手會很快用完用量上限；這輪中斷過兩次，都從中斷點接續完成。

## R6（2026-11-01）

- 分支 `codex/study-r6-20261101`（從 R5 `81789fc`）。SAI §3.3／§3.4。證據：`study_r6_evidence/`。發佈：`RELEASE_READINESS_R6_2026-11-01.md`。
- **段落出處位置**：`paragraph_provenance.layout()／make_anchor()／locate()／derive_legacy_anchor()／locations_for()`。
  - 新連結存 `anchor`（occurrence、前後文、段落雜湊）。`coverage()` 只算 `location.status == matched`，ambiguous 列在 `ambiguous_links`。
  - 新增連結：可帶 `paragraph_index`（加上 `s_ver`）或 `context_before`／`context_after`。文字出現多處又沒有提示時回 409。
  - 舊連結：讀取時用連結當時的 S.Ver 推導，不寫回。
- **引文**：`provenance_routes._current_anchors()` 用目前原文重新核對；`_quote_choices()` 給 `insertable`／`blocked_reason`／`machine_translation`。
  - 連結帶 `quote_anchor_index` 時，伺服器自己算 `quote_current`（用戶端送的會被丟掉），存成 `link.quote`。
- **隱藏規則**：教授審閱身分看到的是 `review_shared` 的目前版本（`revised_since_link`）。筆記被隱藏時，`quote` 也一起隱藏。
- **錨點狀態**：`_anchor_status()` 現在給 `{stored, status, version_changed}`。`source_changed` 只在原文改版或核對結果變差時出現。
- **Study**：`export_evidence_notes` 會重新核對原文；`used_in(..., locations)` 帶 `location`。單一損壞的錨點只會標成 unavailable。
- **Manuscript**：`save_sections` 需要 editor 以上（H9）；教授看不到閱讀筆記（段落脈絡、引用決定、導師工作台）；`cmd_save_block` 回傳 `save_error`；coauthor 的修訂紀錄修好了。
- **Socket 矩陣**：多了 `outsider-indirect` 角色（用自己的專案連線，再帶別專案的 pid）。
- **熱修**：`b3b935e` 加了 H9。在整合工作樹（scratchpad/integ）跑完整回歸時，`test_data_safety_guard` 會因為路徑在 /tmp 底下而失敗，這是環境造成的。
- **熱修瀏覽器**：`hotfix_token_browser.cjs` 要用 R 堆疊的 `vendor-route.cjs`（熱修分支沒有這個檔）。

## R5（2026-11-01）

- 分支 `codex/study-r5-20261101`（從 R4 後續 `00558b8`）。SAI §3.2。證據：`study_r5_evidence/`。
- 段落覆蓋：`paragraph_provenance.coverage()`、`split_paragraphs()`；面板 `#ppCoverage`、`[data-coverage-state]`、`[data-coverage-pick]`。
- Study 篩選：`study_evidence.js` 的 `_filterBar`／`_matches`／`_renderCards`（重新渲染只換卡片區，搜尋框不失焦）。
- 文獻庫直達：`?read=<paper_id>`（`study_core._openRequestedPaper`）；舊的 `?paper_id=` 行為不變。
- 寫入矩陣：攻擊角色加 coauthor（目標是未指派的 discussion 章），payload 帶 `section`。新的寫入路由請確認是讀權還是寫權。
- fixture 新增文獻庫條目。
- Socket 矩陣：`python test/integration_e2e/socket_acl_matrix.py <out.json>`（14 個指令 × 7 個角色；owner／editor 是正向控制）。
  修了 `cmd_load_chat`：coauthor 讀未指派章節、教授審閱身分讀寫作 AI 對話。熱修分支只帶章節檢查（H8）。
  刻意不送 `chat_message`（會啟動模型，不得花費）。
- 引文插入：`paragraph_provenance.js` 的 `insertQuote` → 保存後 `save_ack` 觸發 `completePending` 自動建立連結。
  只給伺服器在原文找得到的引文（`TEXT_FOUND`）。
- 寫入修補：`scientific_assess` 改用 `_section(..., write=True)`（viewer 不可建立科學建議報告）。
- 最終：瀏覽器旅程 66／66；完整回歸 `bf5716e` 1,736／50／0；分支頭 `68a7cf1` 之後只改文件。
- 未做（需要 Owner）：合併、部署、token 輪替、`API_QUERY_TOKEN_ALLOWED=0`、正式資料清理、PA-01–04、真實模型評估、Gate D。

## 安全第三輪：發佈準備（2026-10-31）

- 兩條分支都加了：票證 cookie 的 `Secure` 跟隨 `SESSION_COOKIE_SECURE`、`API_QUERY_TOKEN_ALLOWED` 接上環境變數（含 Socket）、
  `deploy_preflight.py` 新檢查、`query_token_shutoff_check.py`、`manuscript_credential_cleanup.py`、兩份 runbook、調查工具 `coverage`。
- 本專案**沒有 ProxyFix**：任何依賴 `request.is_secure` 或 `request.scheme` 的新程式碼，在正式環境的反向代理後面都會看到 HTTP。
- 真瀏覽器的正式環境 cookie 模式：fixture 加 `HOTFIX_SECURE=1`。
- 清理工具只能在 Owner 授權後、維護窗口中對正式資料執行；備份目錄含 token 原文。

## 安全第二輪（2026-10-31）

- 交付：`SECURITY_ROUND2_DELIVERY_2026-10-31.md`。熱修分支 `b80b94e`（從 main）；後續分支 `codex/study-r4-followup-20261028`（從 R4）。
- 熱修第二輪改了 `app/security.py`（網址憑證去除、圖片票證）、`manuscript_io.py`（存取時去除 token）、`manuscript_routes.py`
  （`/manuscript/api/image_session`、圖片路由）、三個 Manuscript JS、`app/gunicorn_logging.py`、Dockerfile CMD。
- 移植到 R4 時 `security.py` 會有衝突：R4 已有 `require_system_admin`，**只保留一份**；`check_and_save_json` 路徑要先去除 token。
- 真瀏覽器 token 測試：`HOTFIX_MODE=token|session python test/integration_e2e/hotfix_token_fixture.py`，再跑 `hotfix_token_browser.cjs`（兩條分支都可跑）。
- GET 矩陣現在有 7 個角色（加 coauthor），探測網址帶 `section=introduction`；新的稿件端點如果回傳 Study 內容，要用 `can_access_module(uid, pid, "study")` 擋。
- 背景跑 pytest 時要給絕對路徑；`cd && …` 在背景指令裡曾經沒有生效（找不到 test/unit，exit 4）。

## R4（2026-10-27）

- 交付：`STUDY_R4_DELIVERY_2026-10-27.md`；證據：`study_r4_evidence/`。
- 最終狀態：R4 完整回歸 `457d887` **1,705／50／0**；瀏覽器 58／58；熱修 `323ca0b`（3.10 與 3.12 都只有 main 既有的 1 個失敗）。兩條分支都已推送並核對；main `9655546` 未變。
- **A 熱修** `codex/security-hotfix-log-isolation-20261027`（從 `main`）：只含 H1／H2 修補、`test_security_log_isolation.py`、
  `test_log_exposure_audit.py`、`scripts/security/log_exposure_audit.py`、熱修文件。**不要**把 R1–R4 的任何東西 cherry-pick 進去。
  在 3.10 驗證：`uv python install 3.10`，venv 裝 `requirements.txt`（去掉 easyocr）＋`requirements-dev.txt`。
  注意：main 沒有 R2-1 的資料防護，在 main 的工作樹跑測試會在工作樹寫入 `data/`（已被 gitignore）。
- **B 整合** `codex/study-coresearch-r4-20261027`（從 R3 `69da559`）：
  - 寫入矩陣 `python test/integration_e2e/acl_write_matrix.py <out.json>`（約 100 秒）。新寫入路由如果是設計上允許的寫入，
    要加進 `EXPECTED` 並寫理由；否則測試會失敗。
  - 日誌：`app/log_provenance.py`；新藍圖如果不經 `enforce_project_ownership`，要在授權成功後呼叫 `bind_request_pid`（Manuscript 已加）。
  - 段落出處：`paragraph_provenance.py`、`provenance_routes.py`、`paragraph_provenance.js`。資料在 `data/<pid>/manuscript/provenance/`。
  - 可重現：`scripts/repro/offline_evidence_bundle.py --out|--verify`；就緒檢查 `scripts/repro/data_readiness.py`（只在副本上跑）。
  - fixture 新增 Introduction 章節與一段故意錯的機器翻譯；瀏覽器旅程 58 項。
- 小心：直接 `create_app()` 跑一次性腳本會在 repo 建立 `data/`（llm_match.db、runtime.log），之後 pytest 的資料防護會拒跑。
  一次性腳本要像 acl_route_matrix 一樣設 `LLMModel.get_db_path`、`LECTURE_SYSTEM_LOG_FILE`、`DATA_ROOT` 到暫存目錄。
- 結束 fixture 用 `ps -eo pid,args | grep "[s]tudy_coresearch_fixture.py"` 找 PID 再 kill；不要用 `pgrep -f`（會殺到自己的 shell）。

## Study R3（2026-10-26）

- 分支 `codex/study-coresearch-r3-20261026`（從 R2 `ae8faa6` 開出）。交付：`STUDY_R3_DELIVERY_2026-10-26.md`；證據：`study_r3_evidence/`。
- 權限矩陣：`python test/integration_e2e/acl_route_matrix.py <out.json>`（90 GET 路由 × 6 角色，埋哨兵）。新路由上線前先跑；
  `test_acl_cross_module.py` 鎖定「唯一剩下的發現是教授＋文獻庫閱讀筆記」，新增洩漏會讓測試失敗。
- 舊導師：`REVIEW_SCOPE_LEGACY_MENTORS=keep|review_scope`（預設 keep）；改之前跑 `scripts/review_scope_legacy_report.py`（唯讀）。
- 翻譯保護層：`app/core_pro/literature/translation_guard.py`；`TRANSLATION_GUARD_EXTENDED=1` 才開擴充保護（未在真 NLLB 量測前不要預設開）。
  量測：`python scripts/translation_guard_benchmark.py`（模擬）。
- 評估 v2：`scripts/study_r2_eval.py --negative-controls|--rescore|--kappa`；`--live` 未執行。
- 環境重建：容器重啟後 venv 與 vendor 會消失。venv 照上面「雲端 3.12 開發環境」；vendor 用
  `npm pack bootstrap@5.3.0 bootstrap-icons@1.11.1 katex@0.16.9 mermaid@10.9.8 socket.io-client@4.7.2 split.js@1.6.0 plotly.js-dist-min@2.27.0`，
  解到 `<vendor>/ex/<name>-<version>/`（plotly 目錄名是 `plotly_js-dist-min-2.27.0`）。fixture 可用 `STUDY_FIXTURE_PORT` 換埠，避免和回歸測試撞埠。
- 最終狀態：完整回歸 `8808665` **1,683／50／0**；瀏覽器 48／48。已推送並核對遠端；main `9655546` 未變。
- 注意：權限矩陣會建立延遲初始化的服務單例；在 pytest 裡跑要像 `test_route_matrix_conclusions_are_locked` 一樣還原，否則污染後面的測試。
- 待 Owner：PA-01 擴充（文獻庫閱讀筆記）、舊導師政策、NLLB 非商業授權、AGPL／外部傳輸、模型憑證與預算。

## 下一步（依 Owner 決定）

1. 若 Gate D 核准：照 `GATE_D_PROTOCOL_DRAFT_2026-10-26.md` 執行；先記錄 wheel／模型 sha256 與 `meta.json` 授權。
2. 若 Gate D 不核准：考慮檢索（28 個沒檢索到）或維持保守引擎；兩者都要先寫協議。
3. 工程待辦：`google.generativeai` → `google-genai`（新相依，需核准）；`datetime.utcnow()` 清理；可連網的 staging 重建。
4. Study：PA-01／02／03 核准後才可列入合併候選；真模型評估等憑證；之後 `localStorage` 標記遷移、Reflow／圖表錨點、證據筆記接手稿出處。
5. 翻譯比較研究已完成（R3）。暫停中：Google 失敗行為證據矩陣。
6. 工程建議（不需新授權）：證據筆記接到 Manuscript 段落出處；`localStorage` 標記遷移；權限矩陣擴充到 POST 路由。

## 執行環境注意

- 瀏覽器：Node `/opt/node22/bin/node`、Chromium `/opt/pw-browsers/chromium-1243/chrome-linux64/chrome`。不要跑 `playwright install`。
  資產導流用 `test/integration_e2e/vendor-route.cjs`。fixture 啟動後印一行 JSON，`root` 即 `SAI_SYNTHETIC_ROOT`。
- 結束背景程序時用 PID，不要用 `pkill -f <含本指令字串的樣式>`（會把自己的 shell 一起殺掉）。
- 不可達：PyTorch CPU index（403）、Debian snapshot、HuggingFace、translate.google.com（403）、api.osv.dev（403）。
  可達：PyPI、npm registry、GitHub releases、raw.githubusercontent.com、Docker Hub、archive.ubuntu.com。
