<!--
  檔案路徑: docs/commercial-grade/UX_TASKS.md
  建立時間: 2026-12-12 +08:00；版本: v1.0（Round 3 U1／U3／U5／U7）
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
- **本機拍的（WebKitGTK）**：審查資料夾 `root-review/ux/roothinks/local-webkit-nocdn/`（repo 外）。這台機器連不到 CDN，
  Bootstrap 的 CSS／JS 都沒載入，所以畫面沒有樣式、Bootstrap 的對話框與分頁不會動；只能拿來核對文字與狀態，不能當版面證據。
  WebKitGTK 的視窗最窄只能到 447px，所以檔名的 `390` 在本機實際是 447×844。
- 截圖不進 repo。

## 任務總表

| # | 任務 | 誰 | 步驟數 | 成功畫面 | e2e 測試 |
|---|---|---|---|---|---|
| T1 | 登入 | 所有人 | 3（Email、密碼、登入） | 我的研究（Dashboard） | 每個 e2e 測試都先登入（`browser.login`） |
| T2 | 建立研究構想 | 研究者 | 3–4（新增研究構想、填名稱、〔選填背景〕、儲存） | 清單出現新構想 | 截圖腳本；空狀態：`test_empty_dashboard_offers_next_step` |
| T3 | 定題目：讓 AI 產生三個分類軸，比較後採用 | 研究者 | 3（進入 PAQ、AI 全新生成、採用）；反悔再 1（復原） | 三個軸換成新版，提示條可復原 | `test_paq_fresh_generation_previews_before_replacing` |
| T4 | 篩選候選文獻 | 研究者 | 每篇 1 鍵（I 納入／E 排除），錯了 1 鍵（Z）；批次：每篇 1 鍵（X）＋1 次點擊 | 篩選決定寫入、顯示「已篩 n/N」 | `test_literature_fast_screening_with_keys_undo_and_batch` |
| T5 | 停止進行中的解析／翻譯 | 研究者 | 2（停止處理、確認） | 提示已停止，已完成的結果保留 | `test_literature_processing_can_be_stopped`（狀態是合成的，見下） |
| T6 | 比較多篇文獻 | 研究者 | 4（文獻選取、勾第 1 篇、勾第 2 篇、生成比較矩陣）；停止再 1 | 矩陣：列＝維度、欄＝論文，每格有 `[n]` 來源編號 | `test_study_compare_from_the_sidebar_on_the_real_backend`、`test_study_compare_stop_reaches_the_real_backend` |
| T7 | 投稿前檢查並匯出 Word | 研究者 | 2（投稿、匯出 Word） | 檢查清單＋前往稿件頁的 Word 匯出 | `test_submit_page_points_to_the_real_export` |
| T8 | 設定模型連線 | 系統管理者 | 見下（只驗了頁面能開、一般使用者看到說明頁） | 設定頁 | `test_non_admin_setup_is_a_readable_page` |

所有主要頁面另外在兩種寬度檢查：沒有左右捲動、沒有 JS 錯誤、axe-core 沒有 critical／serious、畫面沒有內部用語
（`test_page_is_usable_at_both_widths`，8 頁 × 2 寬度），導覽列五個步驟都有文字並標出目前步驟（`test_navbar_shows_labelled_steps_and_progress`）。

## T1 登入

1. 開網站，未登入會到登入頁。
2. 填 Email、密碼，按「登入」。

| 狀態 | 截圖 |
|---|---|
| 登入頁 | `00-login-default-1280.png`、`00-login-default-390.png` |
| 密碼錯誤：留在登入頁說明「Email 或密碼錯誤」，Email 保留、游標在密碼欄（`test_login_keeps_input.py`） | `00-login-error-1280.png`、`00-login-error-390.png` |

## T2 建立研究構想（Dashboard）

1. 「我的研究」按「新增研究構想」。
2. 填「專案名稱」（必填）；「研究背景與動機」選填（AI 產生分類軸時會用）。
3. 按「儲存專案」。沒填名稱時，錯誤訊息出現在表單內，已填的內容保留。

| 狀態 | 截圖 |
|---|---|
| 有資料的清單 | `01-dashboard-default-*.png` |
| 空狀態：說明下一步，附「新增第一個研究構想」按鈕 | `01-dashboard-empty-*.png` |
| 新增表單 | `01-dashboard-createform-*.png` |
| 錯誤：沒填名稱 | `01-dashboard-createerror-*.png` |
| 成功：清單出現新構想 | `01-dashboard-created-*.png` |

本機 WebKitGTK（沒有 Bootstrap JS）時，建立後對話框不會關，`created` 那張只有 CI 有。

## T3 定題目（PAQ）

1. 在研究構想卡片按「進入 PAQ 工作檯」（或導覽列「1 定題目」）。
2. 按「AI 全新生成」。產生期間顯示進行中；**不會直接覆蓋**你寫的軸向。
3. 預覽「目前 vs AI 新版」，選「採用 AI 新版」「捨棄」或「再試一次」。
4. 採用後提示條有「復原」，按了回到原本的內容。

| 狀態 | 截圖 |
|---|---|
| 預設 | `02-paq-default-*.png` |
| 產生中（假模型等 6 秒） | `02-paq-generating-*.png` |
| 預覽：目前 vs AI 新版 | `02-paq-preview-*.png` |
| 採用後可復原 | `02-paq-accepted-undo-*.png` |

沒有驗到的：生成研究立方體、轉成正式研究（不可逆的鎖定）這兩步沒有截圖與 e2e。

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
3. 按「生成比較矩陣」。進行中顯示篇數、維度、已經過時間與「停止比較」。
4. 完成後顯示矩陣：每格描述後有 `[n]`，對應下方原文引文；系統檢查說明找到／排除幾段引文。
5. 中途按「停止比較」：後端進行中的模型呼叫會被取消，畫面回到原本的內容，不保存半份結果。

| 狀態 | 截圖 |
|---|---|
| 還沒比較：說明下一步 | `04-study-default-*.png` |
| 比較中 | `04-study-progress-*.png` |
| 停止後 | `04-study-stopped-*.png` |
| 完成的矩陣 | `04-study-matrix-*.png` |

## T7 投稿前檢查並匯出（Submit）

1. 導覽列「5 投稿」：看檢查清單（每項說明是否完成）。
2. 按「匯出 Word」前往稿件頁的 Word 匯出。

| 狀態 | 截圖 |
|---|---|
| 檢查清單 | `06-submit-default-*.png` |
| 稿件工作區（匯出所在頁） | `05-manuscript-default-*.png` |

沒有驗到的：撰寫章節、AI 起草、插入引用、實際下載 Word 檔（e2e 只確認連結指向稿件頁）。

## T8 設定模型連線（系統管理者）

管理者在「模型設定」（`/setup`）建立連線、測試、綁定到各功能。這一輪只驗了：管理者打得開設定頁；一般使用者打開時看到白話說明頁（不是 JSON），並有回首頁的連結。真實供應商的金鑰設定不在 e2e 範圍（不連真的供應商）。

| 狀態 | 截圖 |
|---|---|
| 管理者 | `07-setup-admin-*.png` |
| 一般使用者 | `07-setup-nonadmin-*.png` |
| 找不到頁面（白話錯誤頁） | `08-error-notfound-*.png` |

## U7：要不要開終端機

主要任務 T1–T7 都在網頁內完成。需要終端機或設定檔的只有營運設定：部署、`.env` 金鑰、資料目錄（見 repo 的部署文件）；
模型連線由管理者在 `/setup` 網頁設定。
