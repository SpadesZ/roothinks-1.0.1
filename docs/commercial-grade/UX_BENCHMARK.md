<!--
  檔案路徑: docs/commercial-grade/UX_BENCHMARK.md
  建立時間: 2026-12-12 +08:00；版本: v1.0（Round 3 U2）
  模組定位: Roothinks 的同類產品對標：看了哪些產品、要採用哪些做法、為什麼、目前做到哪裡。
  來源: 研究代理 2026-12-11 的對標研究（產品說明頁與通用 UX 規範）。下表的網址全部照抄那份研究，
        本檔沒有新增任何來源；研究裡「沒讀到」的頁面也照樣不引用。
  維護提醒: 「狀態」欄以 2026-12-12 分支 commercial-grade-20261211（當時的分支名稱是 claude/commercial-grade-20261211；2026-12-19 改名，OD-18）的程式碼與 e2e 測試為準；改了功能要一起改這欄。
-->
# Roothinks UX 對標（UX Benchmark）

Roothinks 的使用者是做文獻回顧、寫論文的研究者。主要流程：定題目（PAQ）→ 找文獻 → 篩選 → 讀文獻與比較（Study）→ 寫論文（Manuscript）→ 投稿前檢查（Submit）。
下面先列對標的產品與規範，再列要採用的做法和目前的實作狀態。

## 1. 對標的產品

| 產品 | 來源（研究時實際讀過的頁面） | 做什麼 | 值得學的做法 |
|---|---|---|---|
| Elicit | https://elicit.com/blog/systematic-review ；https://support.elicit.com/en/articles/4267649 | AI 輔助系統性回顧 | 研究問題帶動篩選條件；先在小樣本試跑；每格附支持引文、原文並排；可推翻 AI；長任務可離開頁面繼續跑 |
| Consensus | https://consensus.app/home/blog/how-consensus-works/ ；https://consensus.app/home/blog/consensus-meter/ | 以論文為依據回答問題 | 先檢索再讓 AI 上場、每句附引用；找不到證據就直說；公開限制；誤判回報 |
| Covidence | https://support.covidence.org/help/screening-by-title-and-abstract ；https://support.covidence.org/help/resolving-conflicts-at-screening-stage ；https://www.covidence.org/release-notes-may-2023-quick-undo/ | 系統性回顧的篩選管理 | Yes／Maybe／No 三鍵投票；關鍵字綠紅高亮；投票後立即可復原（quick undo）；衝突另頁處理 |
| Rayyan | https://help.rayyan.ai/hc/en-us/articles/25772642741905-How-to-Use-Hotkeys-in-Rayyan ；https://libguides.galter.northwestern.edu/rayyan/screen | 篩選協作 | 單鍵快捷鍵（i 納入、e 排除、m 待定）、上下鍵換篇、排除理由快捷鍵 |
| Zotero | https://www.zotero.org/support/connector ；https://www.zotero.org/support/word_processor_plugin_usage | 收集文獻、寫作時插入引用 | 一鍵收集並立即回饋；鍵盤就能完成的引用搜尋列；參考文獻自動更新 |
| Overleaf | https://docs.overleaf.com/writing-and-editing/history-and-versioning ；https://docs.overleaf.com/collaborating/track-changes | 協作撰寫 | 版本可命名、任選兩版比對、只還原單一檔案、追蹤修訂逐條接受／拒絕 |
| Scite | https://scite.ai/features | 引用脈絡 | 引用分支持／反駁／提及；Reference Check 標出撤稿與反駁 |
| SciSpace | https://docs.api.scispace.com/guides/grounded-answers | 以來源為依據的回答 | 行內 `[n]` 編號連到來源；沒有來源的句子另外標示 |
| Paperpal | https://paperpal.com/blog/news-updates/product-updates/paperpal-prime-now-includes-free-unlimited-manuscript-submission-readiness-checks | 投稿前檢查 | 投稿就緒檢查報告；修改以追蹤修訂呈現 |
| Writefull | https://help.writefull.com/writefull-for-overleaf--user-guide | 學術英文建議 | 建議標在原文上；逐條接受／拒絕；「別再建議這類修改」 |
| Notion AI | https://www.notion.com/help/guides/notion-ai-for-docs ；https://www.microsoft.com/en-us/haxtoolkit/example/notion-9b-support-efficient-correction/ | 文件內 AI 編修 | AI 輸出先預覽，由人選採用／捨棄／再試一次 |

通用規範：

| 來源 | 網址 | 對 Roothinks 的重點 |
|---|---|---|
| NN/g 十大可用性原則 | https://www.nngroup.com/articles/ten-usability-heuristics/ | 看得到系統狀態、可掌控可復原、預防錯誤、熟手捷徑、白話錯誤訊息 |
| NN/g 進度指示 | https://nngroup.com/articles/progress-indicators | 10 秒以上的工作要有進度、步驟與取消 |
| NN/g 錯誤訊息 | https://www.nngroup.com/articles/error-message-guidelines/ | 錯誤顯示在出錯處、說原因與下一步、保留輸入 |
| W3C WCAG 2.2 新增條款 | https://w3.org/WAI/standards-guidelines/wcag/new-in-22/ | 焦點不被遮蔽、點擊目標 24×24、拖曳有替代 |
| Canva 空狀態規範 | https://www.canva.dev/docs/apps/design-guidelines/empty-states | 空狀態要有標題、說明、一個主要按鈕 |
| Microsoft HAX 準則 | https://www.microsoft.com/en-us/haxtoolkit/ai-guidelines/ | AI 功能在初次接觸、互動中、出錯時、長期使用的檢查框架 |

研究時沒讀到、因此不引用的頁面：NN/g 空狀態文章（抓取被限流）、SAP Fiori 空狀態頁（網站錯誤）、Elicit 一篇已搬移的舊說明頁。

## 2. 要採用的做法與目前狀態

狀態：**已做**＝程式已改並有測試或截圖；**部分**＝只做了一部分模組；**未做**＝還沒開始。
「證據」欄的測試在 `test/e2e/`（瀏覽器）與 `test/js/`（Node）；截圖檔名見 [UX_TASKS.md](UX_TASKS.md)。

| # | 優先 | 做法 | 依據 | 狀態 | 證據／說明 |
|---|---|---|---|---|---|
| 1 | P0 | 長時間 AI 任務有進度面板與取消 | NN/g 進度指示、Elicit | 部分 | Study 比較：進度面板（篇數、維度、已經過時間）＋「停止比較」，停止會取消後端的模型呼叫（`test_study_compare_stop_reaches_the_real_backend`）。文獻解析／翻譯：顯示件數＋「停止處理」（`test_literature_processing_can_be_stopped`）。沒有百分比與剩餘時間；PAQ 生成只有轉圈；離開頁面後回來不會恢復進度畫面。 |
| 2 | P0 | 用非阻塞提示與可復原取代 `alert()`／`confirm()` | NN/g 錯誤訊息、Covidence quick undo | 已做 | `static/js` 裡已沒有原生 alert／confirm／prompt 呼叫（只剩註解）；共用 `RtUI.notify`／`RtUI.confirm`（鍵盤可操作、焦點鎖在框內、關閉後焦點回原處：`test_confirm_dialog_is_keyboard_operable`）。 |
| 3 | P0 | 破壞性 AI 動作先預覽、可退回 | Notion AI、HAX 9B、Writefull | 部分 | PAQ「AI 全新生成」先顯示「目前 vs AI 新版」，採用／捨棄／再試一次，採用後可復原（`test_paq_fresh_generation_previews_before_replacing`）。Manuscript 草稿與 Study 筆記還沒有這個流程。 |
| 4 | P0 | AI 結論看得到出處（`[n]` 行內引用） | Elicit、SciSpace、Consensus | 部分 | Study 比較矩陣每格描述後接 `[n]`，對應原文引文，點了開閱讀器（`test_study_cite_numbers.cjs`、`test_study_compare_from_the_sidebar_on_the_real_backend`）。家教回答與 Manuscript 草稿還沒有逐句標來源。 |
| 5 | P0 | 證據不足要明說 | Consensus | 部分 | 矩陣「未報告」的格子不比較、不排名，系統檢查列出找到／排除的引文數；AI 找文獻只收能查證的文獻。沒有統一的「查無依據」畫面。 |
| 6 | P0 | 專案流程導引（步驟條＋進度） | NN/g #1 #6、Elicit、Covidence | 已做 | 導覽列五個有文字的步驟（定題目、找文獻、讀文獻、寫論文、投稿），標出目前步驟並顯示進度（`test_navbar_shows_labelled_steps_and_progress`，兩種寬度）。 |
| 7 | P1 | 鍵盤篩選 | Rayyan、Covidence | 已做（部分快捷鍵） | 文獻庫列：I 納入、E 排除、C 改回候選、↑↓／J K 換篇、X 勾選、Z 復原；勾選後批次納入／排除；顯示篩選進度（`test_literature_fast_screening_with_keys_undo_and_batch`、`test_literature_fast_screening.cjs`）。沒有「待定」鍵、排除理由快捷鍵與一次一篇的檢視。 |
| 8 | P1 | 篩選條件與關鍵字高亮 | Elicit、Covidence | 未做 | — |
| 9 | P1 | 空狀態都有下一步 | Canva 空狀態 | 部分 | Dashboard 兩個清單的空狀態有說明與按鈕（`test_empty_dashboard_offers_next_step`，截圖 `01-dashboard-empty-*`）。其他頁還沒逐一檢查。 |
| 10 | P1 | 引用插入改成搜尋列 | Zotero | 未做 | — |
| 11 | P1 | 版本可命名、比對、單章還原 | Overleaf | 未做 | — |
| 12 | P1 | 用使用者的話取代內部代號 | NN/g #2 #4 | 部分 | 導覽列、Literature 各區、Study、Submit、PAQ 已改成白話；頁面測試檢查畫面上不出現 Flow A／Flow B／F12／「Exporter 待接線」。Dashboard 表單仍中英並列；Manuscript 程式與註解仍用 2A/2B/2C（畫面按鈕已用「全文」等字）。 |
| 13 | P1 | AI 修改逐條審閱 | Writefull、Paperpal、Overleaf | 未做 | — |
| 14 | P1 | 看得懂的錯誤畫面 | NN/g 錯誤訊息 | 已做 | 白話錯誤頁（截圖 `08-error-notfound-*`）；一般使用者開 `/setup` 看到說明頁而不是 JSON（`test_non_admin_setup_is_a_readable_page`）；Study 比較「結果已回來但畫面顯示失敗」不再誤報成連不上伺服器（`test_study_compare_render_failure_is_not_called_a_network_error`）。登入失敗保留已輸入的 Email（`test_login_keeps_input.py`）。 |
| 15 | P1 | Submit 改成真的投稿就緒檢查 | Paperpal、Scite | 部分 | 投稿頁有真實的檢查清單與「匯出 Word」入口（`test_submit_page_points_to_the_real_export`）。沒有期刊模板、撤稿檢查。 |
| 16 | P2 | 引用脈絡標籤 | Scite | 未做 | — |
| 17 | P2 | 新手導覽與範例專案 | Notion AI、HAX、Canva | 未做 | — |
| 18 | P2 | 快捷鍵說明與命令列 | NN/g #7 | 未做 | — |
| 19 | P2 | WCAG 2.2 AA 基本檢查 | WCAG 2.2 | 部分 | axe-core 4.14.1 在 8 個主要頁面、1280 與 390 兩種寬度沒有 critical／serious（CI 的 Chrome；`test_page_is_usable_at_both_widths`）。24×24 點擊目標、拖曳替代沒有逐一量測。 |
| 20 | P2 | AI 誤判回報 | Consensus、HAX | 未做 | — |

## 3. 沒有採用的做法與理由

- 雙人盲審與衝突頁（Covidence、Rayyan）：Roothinks 目前是個人或小組研究工具，沒有雙審流程；先做單人快速篩選。
- 行動版離線篩選（Rayyan）：超出這一輪範圍。
- 引用分類與撤稿資料（Scite）：需要外部資料來源，這一輪不接新的外部服務。
