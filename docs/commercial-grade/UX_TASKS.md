<!--
  檔案路徑: docs/commercial-grade/UX_TASKS.md
  建立時間: 2026-12-12 +08:00；版本: v1.3（Fix 9，審查 r3f L5／H1／M1／M2：截圖資料夾 `fix9/`；T3 加手寫分類軸（儲存分類軸、未儲存狀態、離開提醒、AI 優化先預覽）與空構想轉正被擋；T8 加 key 不放進輸入框；T9 加「插在游標處／取代」截圖；U7 加第一個管理者的指令；Fix 8 的狀態補上）v1.2（Fix 7，審查 r3d H1：T7／T9 寫明匯出前要「放進全文」、匯出前的過時提醒與只用鍵盤的匯出測試；截圖資料夾 `fix7/`；v1.1 Round 3 review a 修正：T2 表單、T3 立方體與轉正、T6 手機寬度、新增 T9 寫作；拿掉「沒有內部用語」的過度宣稱；v1.0 Round 3 U1／U3／U5／U7）
  模組定位: Roothinks 使用者的主要任務：步驟數、會看到的畫面與狀態、對應的截圖與 e2e 測試。
  截圖怎麼來: test/e2e/take_screenshots.py 對合成站（真的 Flask app 與路由、真的登入與 CSRF、假的 LLM、暫存資料）
    走下面的任務，每個狀態拍 1280×800 與 390×844 兩張，檔名 <nn>-<task>-<state>-<width>.png。
  維護提醒: 改了任務的步驟或畫面，要一起改這份、take_screenshots.py 與對應的 e2e 測試。
-->
# Roothinks 主要使用者任務（UX Tasks）

使用者：做文獻回顧與寫論文的研究者（一般使用者），以及設定模型連線的系統管理者。
「步驟」＝一次有意義的操作（點一下、按一個鍵、送出）；打字本身不算，但「填一個欄位」算一步。

## 截圖在哪裡

- **CI 拍的（有 Bootstrap 樣式，驗收以這份為準）**：GitHub Actions `ci` workflow 的 `e2e` job，artifact `roothinks-ux-screenshots`
  （Chrome headless；可視區剛好 1280×800 與 390×844；每張的網址、可視區與 JS 錯誤數在同一個 artifact 的 `manifest.json`）。
- **本機拍的（WebKitGTK）**：審查資料夾 `root-review/ux/roothinks/` 下依修正輪次分資料夾（repo 外）：最新是 `fix9/`（Fix 9 修正後），較早的 `fix8/`、`fix7/`（含 `axe-fix7.json`）、`fix6/`、`fix5/`、`fix4/` 是當時的畫面。這台機器連不到 CDN，
  拍照時用一個只在本機跑的代理，把同版本的 Bootstrap／Socket.IO 等檔案從本機副本送出（repo 的載入方式沒改），所以有樣式、對話框會動。
  WebKitGTK 的視窗最窄只能到 447px：檔名 `390` 的那張，視窗是 447×844，拍照前把 `<html>` 限制在 390px 寬（`browser.emulate_width`），
  所以版面是 390px 的版面，但截圖右邊會多出約 57px 空白。`manifest.json` 記的可視區是視窗大小（447）。
  舊的 `local-webkit-nocdn/` 是 Round 3 沒有樣式的版本，已過時。
- 截圖不進 repo。

## 任務總表

| # | 任務 | 誰 | 步驟數 | 成功畫面 | e2e 測試 |
|---|---|---|---|---|---|
| T1 | 登入 | 所有人 | 3（Email、密碼、登入） | 我的研究（Dashboard） | 每個 e2e 測試都先登入（`browser.login`） |
| T2 | 建立研究構想 | 研究者 | 3–4（新增研究構想、填名稱、〔選填背景〕、建立專案） | 清單出現新構想 | `test_create_form_error_is_next_to_the_field_and_focused`；空狀態：`test_empty_dashboard_offers_next_step`；建立成功只有截圖 |
| T3 | 定題目：讓 AI 產生三個分類軸，比較後採用（或自己寫、按「儲存分類軸」）；生成研究立方體；轉成正式研究 | 研究者 | 3（進入 PAQ、AI 全新生成、採用）；反悔再 1（復原）；自己寫：填三個軸名與標籤＋1（儲存分類軸，或 Ctrl+S）；立方體 1；轉正 2（定案並轉成正式研究、確認） | 三個軸換成新版或你寫的版本（已儲存）；立方體；轉正後直接開啟正式研究並提示下一步；分類軸不完整或沒存時轉正被擋並說缺什麼 | `test_paq_fresh_generation_previews_before_replacing`、`test_typed_axes_have_a_plain_save_an_unsaved_state_and_a_leave_guard`、`test_promote_dialog_unsaved_line_leads_to_the_save_button_and_ctrl_s_saves`、`test_ai_refine_button_really_asks_the_model_and_previews_before_saving`、`test_empty_idea_promote_dialog_lists_what_is_missing_and_blocks`、`test_cube_generation_and_model_format_error_message`、`test_promote_opens_the_formal_project_with_next_step` |
| T4 | 篩選候選文獻 | 研究者 | 每篇 1 鍵（I 納入／E 排除），錯了 1 鍵（Z）；批次：每篇 1 鍵（X）＋1 次點擊 | 篩選決定寫入、顯示「已篩 n/N」 | `test_literature_fast_screening_with_keys_undo_and_batch` |
| T5 | 停止進行中的解析／翻譯 | 研究者 | 2（停止處理、確認） | 提示已停止，已完成的結果保留 | `test_literature_processing_can_be_stopped`（狀態是合成的，見下） |
| T6 | 比較多篇文獻 | 研究者 | 4（文獻選取、勾第 1 篇、勾第 2 篇、生成比較矩陣）；停止再 1 | 矩陣：列＝維度、欄＝論文，每格有 `[n]` 來源編號 | `test_study_compare_from_the_sidebar_on_the_real_backend`、`test_study_compare_stop_reaches_the_real_backend`、`test_study_compare_at_phone_width` |
| T7 | 投稿前檢查並匯出 Word | 研究者 | 3（投稿、前往稿件頁、放進全文後匯出 Word） | 檢查清單＋前往稿件頁的 Word 匯出；全文比章節舊時匯出前會提醒 | `test_submit_page_points_to_the_real_export`；`test_keyboard_only_write_save_push_export_puts_the_new_text_in_the_docx`（檢查 docx 內容）；`test_export_warns_when_a_section_is_newer_than_the_full_text_and_can_merge_first` |
| T9 | 寫論文：AI 起草、放進章節、存成新版、加引用 | 研究者 | 5（送出起草要求、放進章節編輯、存成新版、引用、採用） | 章節版本 V0.1；引用建議採用後只記錄、不改正文 | `test_writing_task_draft_import_save_and_cite`；XSS：`test_drafter_chat_is_text_live_after_reload_and_for_another_member`、`test_stored_section_and_paper_html_is_not_executed` |
| T8 | 設定模型連線 | 系統管理者 | 見下（驗了頁面能開、一般使用者看到說明頁、key 不放進輸入框也不被送回） | 設定頁 | `test_non_admin_setup_is_a_readable_page`、`test_setup_never_puts_the_key_in_the_input_and_never_sends_the_mask_back` |

所有主要頁面（我的研究、PAQ 正式／暫存、文獻、Study、稿件、投稿、設定，共 8 頁）另外檢查：
- 兩種寬度沒有左右捲動、沒有 JS 錯誤、axe-core 沒有 critical／serious（`test_page_is_usable_at_both_widths`，8 頁 × 2 寬度）。
- 畫面文字裡沒有一份**固定清單**上的字（29 個，例如 `Traceback`、`HTTP 500`、`Unknown`、`Generate Cube`、`Table 3`），
  也沒有拿 `task_…`／`ptsc_t1` 內部代碼當功能名稱（設定頁可以把代碼當「內部代碼 …」小字附註）。
  這只抓清單上的字，不是「整個介面沒有英文或內部用語」：隱藏的對話框、AI 回覆內容、管理者頁的模型名稱與少數英文術語（例如 APA、OCR）不在檢查範圍。
- 390px 寬時每頁的主要按鈕與輸入框在畫面寬度內、沒有被外層裁掉、中心點沒被別的東西蓋住（`test_key_controls_are_reachable_at_phone_width`）。
- 導覽列五個步驟都有文字並標出目前步驟（`test_navbar_shows_labelled_steps_and_progress`）；1280 寬時導覽列只有一行（`test_navbar_is_one_line_at_desktop_width`）；
  第一個 Tab 停在「跳到主要內容」（`test_skip_link_is_the_first_tab_stop`）。

## T1 登入

1. 開網站，未登入會到登入頁。
2. 填 Email、密碼，按「登入」。

| 狀態 | 截圖 |
|---|---|
| 登入頁 | `00-login-default-1280.png`、`00-login-default-390.png` |
| 密碼錯誤：留在登入頁說明「Email 或密碼錯誤」，Email 保留、游標在密碼欄（`test_login_keeps_input.py`） | `00-login-error-1280.png`、`00-login-error-390.png` |

## T2 建立研究構想（Dashboard）

1. 「我的研究」按「新增研究構想」。表單打開時游標在「專案名稱」。
2. 填「專案名稱」（必填）；「研究背景與動機」選填（AI 產生分類軸時會用）。
3. 按「建立專案」。沒填名稱時，錯誤訊息出現在「專案名稱」欄位正下方，欄位標成有錯（`aria-invalid`，報讀軟體會念出錯誤），
   游標移回該欄位，已填的內容保留。

| 狀態 | 截圖 |
|---|---|
| 有資料的清單 | `01-dashboard-default-*.png` |
| 空狀態：說明下一步，附「新增第一個研究構想」按鈕 | `01-dashboard-empty-*.png` |
| 新增表單 | `01-dashboard-createform-*.png` |
| 錯誤：沒填名稱 | `01-dashboard-createerror-*.png` |
| 成功：清單出現新構想 | `01-dashboard-created-*.png` |

建立成功（`created`）目前只有截圖，沒有 e2e 斷言。

## T3 定題目（PAQ）

1. 在研究構想卡片按「進入 PAQ 工作檯」（或導覽列「1 定題目」）。
2. 按「AI 全新生成」。產生期間顯示進行中；**不會直接覆蓋**你寫的軸向。
3. 預覽「目前 vs AI 新版」，選「採用 AI 新版」「捨棄」或「再試一次」。
4. 採用後提示條（左下角，不會蓋住右邊的按鈕）有「復原」，按了回到原本的內容。
5. 按「生成研究立方體」。模型回了不能用的格式時，立方體區塊內用白話說明（例如「AI 這次回傳的內容格式不對，請再試一次」），
   不顯示 HTTP 代碼；供應商連線失敗、資料不完整、伺服器錯誤各有自己的說明。
6. 按「定案並轉成正式研究」→ 確認。轉正後**直接開啟新的正式研究**（三個分類軸固定），上方提示下一步，附「前往找文獻」。
   原本的研究構想變成唯讀快照，頂端有「開啟正式研究 →」。
   分類軸不完整（三個軸都要有名稱與至少一個標籤）或有沒存的修改時，確認框列出缺什麼、「定案」鈕鎖住，「回去補分類軸」把游標放到第一個缺的地方（Fix 8）；
   有沒存的修改時是「儲存分類軸」按鈕（Fix 9）。後端也擋：只看已儲存的分類軸。

**自己寫分類軸（不用 AI，Fix 9）**：在 X／Y／Z 填軸名、每軸按「新增項目」加標籤。一改就在標題旁顯示「未儲存」，存檔列寫「有未儲存的修改」；
這時離開頁面（導覽列、重新整理、關分頁）瀏覽器會先問。按「儲存分類軸」（或 Ctrl+S）**只存檔**：不呼叫模型、不自動生成立方體，存檔列寫「已儲存（時間）」。
「AI 依我的修改優化」是真的 AI：帶你寫的內容去補強，和全新生成一樣先預覽，按「採用」才取代。

| 狀態 | 截圖 |
|---|---|
| 預設 | `02-paq-default-*.png` |
| 空構想按轉正：列出缺什麼、定案鈕鎖住（Fix 8） | `02-paq-promote-missing-*.png` |
| 手寫分類軸：「未儲存」（Fix 9） | `02-paq-manual-unsaved-*.png` |
| 按「儲存分類軸」後：「已儲存」，沒有呼叫模型（Fix 9） | `02-paq-manual-saved-*.png` |
| 產生中（假模型等 6 秒） | `02-paq-generating-*.png` |
| 預覽：目前 vs AI 新版 | `02-paq-preview-*.png` |
| 採用後可復原 | `02-paq-accepted-undo-*.png` |
| 立方體：模型格式錯誤的說明 | `02-paq-cube-error-*.png` |
| 研究立方體 | `02-paq-cube-*.png` |
| 轉正前確認 | `02-paq-promote-confirm-*.png` |
| 轉正後：正式研究與下一步 | `02-paq-promoted-*.png` |
| 原研究構想：唯讀快照與「開啟正式研究」 | `02-paq-snapshot-*.png` |

沒有驗到的：轉正中途取消（確認框按取消）只驗了焦點回到按鈕；離開提醒是用可取消的 `beforeunload` 事件驗（瀏覽器真的跳出的對話框在 WebDriver 裡無法一致地驗）；PAQ 的 AI 生成（10–30 秒）不能取消。

## T4 篩選候選文獻（Literature 步驟 2）

1. 導覽列「2 找文獻」。文獻庫每一列是一篇。
2. 選一列（Tab 或點一下），按 **I** 納入、**E** 排除、**C** 改回待篩選；決定後焦點自動移到下一篇。**↑↓** 或 **J／K** 換篇。
3. 按錯了：按 **Z** 或提示條的「復原」。
4. 批次：**X** 勾選多篇，按「勾選的全部納入／排除」，一次復原。

| 狀態 | 截圖 |
|---|---|
| 頁面頂端 | `03-literature-default-*.png` |
| 文獻庫（含一筆惡意標題，照原樣顯示，不會執行） | `03-literature-library-*.png` |
| 按 I 之後：提示條可復原 | `03-literature-screened-undo-*.png` |
| X 勾選兩篇：批次按鈕可按、顯示篩選進度 | `03-literature-batch-selected-*.png` |

沒有驗到的：「AI 找文獻」（會連外部學術資料庫，e2e 不連外）與上傳 PDF。

## T5 停止解析／翻譯（Literature 步驟 4）

1. 有文件在解析或翻譯時，步驟 4 標題旁顯示「處理中 n 篇」與「停止處理」。
2. 按「停止處理」→ 確認框（預設焦點在「繼續處理」）→ 按「停止處理」。
3. 提示已要求停止；正在跑的那一步做完就停，已完成的結果保留。

| 狀態 | 截圖 |
|---|---|
| 處理中 | `03-literature-processing-*.png` |
| 停止前確認 | `03-literature-stop-confirm-*.png` |

限制：合成站沒有真的跑 OCR／翻譯，「處理中」是測試把頁面狀態設成處理中；停止的 API 是真的。

## T6 比較多篇文獻（Study）

1. 導覽列「3 讀文獻」。
2. 按左側「文獻選取」，勾至少 2 篇已解析的文獻（勾選順序＝欄位順序，第一篇是基準）。
   手機寬度（小於 768px）時側欄蓋滿整個畫面寬度，勾選框與按鈕都在畫面內。
3. 按「生成比較矩陣」。進行中顯示篇數、維度、已經過時間與「停止比較」。手機寬度時側欄自動收起，看得到矩陣。
4. 完成後顯示矩陣：每格描述後有 `[n]`，對應下方原文引文；系統檢查說明找到／排除幾段引文。
5. 中途按「停止比較」：後端進行中的模型呼叫會被取消，畫面回到原本的內容，不保存半份結果。

| 狀態 | 截圖 |
|---|---|
| 還沒比較：說明下一步 | `04-study-default-*.png` |
| 比較中 | `04-study-progress-*.png` |
| 停止後 | `04-study-stopped-*.png` |
| 完成的矩陣 | `04-study-matrix-*.png` |
| 文獻選取（側欄） | `04-study-select-*.png` |
| 從側欄開始比較後 | `04-study-matrix-from-sidebar-*.png` |
| 沒有研究的新帳號開「讀文獻」：回到「我的研究」（空清單），不會開到別人的研究 | `04-study-noproject-member-*.png` |

## T7 投稿前檢查並匯出（Submit）

1. 導覽列「5 投稿」：看檢查清單（每項說明是否完成）。
2. 按「匯出 Word」前往稿件頁的 Word 匯出。
3. **Word 匯出的是右側「全文」的內容，不是中間的章節編輯。** 先按工具列的「放進全文」（或章節卡片上一直看得到的「推送到全文」），再按「匯出 Word」。
   如果有章節比全文新（還開著沒放進去，或存過更新的版本），匯出前會跳出「全文不是最新的」，列出哪幾章，可以選「先放進全文再匯出」或「照目前全文匯出」。

| 狀態 | 截圖 |
|---|---|
| 檢查清單 | `06-submit-default-*.png` |
| 稿件工作區（匯出所在頁） | `05-manuscript-default-*.png` |

寫作見 T9。Fix 7 起 e2e 只用鍵盤走「寫→存→放進全文→匯出」並打開下載的 docx 檢查剛寫的字在裡面（`test_keyboard_only_write_save_push_export_puts_the_new_text_in_the_docx`）。

## T8 設定模型連線（系統管理者）

管理者在「模型設定」（`/setup`）建立連線、測試、綁定到各功能。驗了：管理者打得開設定頁；一般使用者打開時看到白話說明頁（不是 JSON），並有回首頁的連結；
已設定的 API key 不放進輸入框（只在旁邊寫「已設定（…最後 4 碼）」），換供應商或模型時不把遮罩送回伺服器（Fix 9，`test_e2e_setup_key.py`；伺服器端也把空白或遮罩當成「保留原本的 key」，`test_setup_masked_key.py`）。
真實供應商的「取得模型」「測試」不在 e2e 範圍（不連真的供應商）。

| 狀態 | 截圖 |
|---|---|
| 管理者 | `07-setup-admin-*.png` |
| 一般使用者 | `07-setup-nonadmin-*.png` |
| 找不到頁面（白話錯誤頁） | `08-error-notfound-*.png` |
| 不存在的研究代碼：找不到（404），不會說你是限定編輯 | `08-error-unknown-project-*.png` |
| 別人的研究：說明你不是這個研究的成員 | `08-error-not-member-*.png` |

## T9 寫論文（Manuscript）

1. 導覽列「4 寫論文」。
2. 在 AI 起草對話選目標章節，打要求、按 Enter。回覆是一張草稿卡（不是原始 JSON），你打的字與模型的字都照原樣顯示成文字，不會執行。
3. 按草稿卡左邊的箭頭按鈕（「把這段草稿放進章節編輯」），草稿出現在中間的章節編輯。
4. 按「存成新版」，章節版本出現 V0.1，狀態列寫「已存成章節版本 V0.1」。
5. 點一段正文，按「引用」→「取得建議」→ 在建議卡按「採用」：只記錄你的決定，不自動改正文。
6. 章節卡片上的「推送到全文」「儲存這段」「引用到 AI 對話」一直看得到，用 Tab 也到得了（Fix 7 之前只在滑鼠移上去時出現）；工具列另有「放進全文」，把開著的章節都放進全文。
7. 把 AI 草稿放進一個已經有字的章節時，會先問「插在游標處」或「取代目前內容」，取代後的提示有「復原」（Fix 7 之前會直接蓋掉沒存的字）。

| 狀態 | 截圖 |
|---|---|
| AI 起草：對話與草稿卡 | `05-manuscript-drafted-*.png` |
| 放進章節編輯 | `05-manuscript-imported-*.png` |
| 放進有字的章節：先問「插在游標處／取代」（Fix 8） | `05-manuscript-import-choice-*.png` |
| 存成新版 V0.1 | `05-manuscript-saved-*.png` |
| 引用建議 | `05-manuscript-cite-*.png` |
| 採用後（只記錄） | `05-manuscript-cite-accepted-*.png` |
| 沒有研究的新帳號開「寫論文」：說明頁 | `05-manuscript-noproject-member-*.png` |

沒有驗到的：把引用真的插進正文。全文（2C）合併與匯出 Word 檔的內容見 T7。

## U7：要不要開終端機

主要任務 T1–T7 與 T9 都在網頁內完成。需要終端機或設定檔的只有營運設定：部署、`.env` 金鑰、資料目錄（見 repo 的部署文件），
以及註冊是邀請制或關閉時建立帳號與第一個系統管理者：`flask create-user EMAIL --admin`（Fix 9；README、HANDOFF §4）。邀請制時使用者用邀請碼在註冊頁自己註冊（Fix 8，`ROOTHINKS_REGISTRATION`）。
模型連線由管理者在 `/setup` 網頁設定。
