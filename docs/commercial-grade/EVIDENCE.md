# Roothinks 修正的證據與論證（EVIDENCE）

- **為什麼有這份檔**：Owner 規則（2026-12-22，由主聊天室轉述，專案外 `root-phases/evidence-rule.md`）：每個問題與修法都要有多個去重的來源和論證，不准亂修，程式要讓人看得懂。審查者重現過的 bug 本身算證據；「為什麼是問題、怎樣才對」要有至少 2 個獨立來源，資安項目至少 3 個。同一來源的轉載只算一次。
- **範圍**：Fix 9（`424e91e` 之後到 `3824ad1`）的每一個修正。發現的來源是專案外的 Round 3 程式審查 f（`root-phases/reviews/roothinks-r3f.md`）與 SAI 稽核 r6（`root-phases/reviews/sai-roothinks-r6.md`）。
- **做法**：每個發現一節：問題（含審查者記錄的重現）、來源（標題、發布者、網址、讀取日期）、論證、為什麼選這個修法。來源只用公開的標準、官方文件與知名參考；搜尋只用一般技術詞。
- **讀取日期**：下面所有來源都是 2026-12-22（UTC）讀的。
- **結果總表**（狀態「已修，等獨立審查」：修正者自己不能宣稱已驗證）：

| 發現 | 來源數 | 判定 | 這次的調整 |
|---|---|---|---|
| RT-R3F-H1 PAQ 手寫分類軸沒有真正的存檔 | 10 | 有來源支持 | 離開提醒改成只在有未儲存的修改時掛上（照 MDN 與 Chrome 的建議）；存檔鈕的 inline `onclick` 改成 `addEventListener`（照 MDN、web.dev、OWASP 的 CSP 建議），見該節 |
| RT-R3F-M1 /setup 把遮罩的 API key 存回去（資安） | 5 | 有來源支持 | 只改可讀性（註解、拆開一個 `Object.assign`） |
| RT-R3F-M2 沒有建立帳號與第一個管理者的方法（資安） | 6 | 有來源支持 | 只加一句「為什麼」的註解；另有一項請 Owner 看（密碼長度） |
| RT-R3F-L1（部分）上傳後「已上傳的檔案」沒更新 | 3 | 有來源支持 | 無 |
| RT-R3F-L2（部分）協作卡片顯示原始代碼與 UTC 時間 | 4 | 有來源支持 | 只改可讀性（一行拆成多行，加註解） |
| RT-R3F-L3（部分）「負責人 未填寫負責人」與「尚未開啟」 | 3 | 有來源支持 | 無 |
| RT-R3F-L5 UX_TASKS.md 過時 | 2 | 有來源支持 | 無 |
| RT-SAI6-M1 PA-08 檢查的 [verified] 句子不對 | 3 | 有來源支持 | 無 |
| RT-SAI6-L1 PA-08 列前的空行讓表格斷掉 | 2 | 有來源支持 | 無 |
| RT-SAI6-L2 v1.2.0 §16 需求對照沒更新 | 2 | 有來源支持 | 無 |
| RT-SAI6-L3 PROJECT_STATE 過時句 | 2 | 有來源支持 | 無 |
| RT-SAI6-L4 驗收矩陣 G8 列簡寫指錯檔、缺反引號 | 2 | 有來源支持 | 無 |
| RT-SAI6-L5 SAI 寫死會偏移的行號 | 2 | 有來源支持 | 無 |
| RT-SAI6-I1 驗收條件原檔 sha256 要重量 | 2 | 有來源支持 | 無 |
| EV-READ 可讀性（README 程式碼區塊沒關好等） | 2 | 有來源支持 | README 修正，其餘見該節 |

沒有任何 Fix 9 的修正因為找不到來源而被還原（「unsupported, reverted」為 0 項）。也沒有放寬任何安全收緊。

---

## RT-R3F-H1：PAQ 手寫分類軸沒有真正的存檔，唯一的「存檔」標成 AI 動作，看不到未儲存，離開就不見

**問題與重現**（審查 f 記錄，`roothinks-r3f.md` H1）：新構想 → 手寫 X／Y／Z 軸名與各一個標籤 → 按「轉成正式研究」，確認框說「有還沒儲存的修改」 → 按「回去補分類軸」，焦點落在「AI 依我的修改優化」 → 按下去，假 LLM 的紀錄只有 `task_2cubegen`（產生立方體），沒有分類軸的呼叫，畫面也沒有「已儲存」。另一次手寫後從導覽列離開再回來，全部空白（截圖 `r3-f/A06`～`A13`）。程式原因：按鈕被攔截成「存檔＋自動跑立方體」（`paq_interact.js` 舊版 49-56、174-215 行）；未儲存的「*」找 `#panel-tax .panel-header span`，但標題是 `<h2>`，從來沒顯示；沒有 `beforeunload`。

**Fix 9 的修法**（`d006bd6`）：白話的「儲存分類軸」按鈕（只存檔，不呼叫模型、不自動跑立方體）與 Ctrl+S／Cmd+S；標題裡的「未儲存」徽章與 `role=status` 狀態行（「已儲存（HH:MM）」）；離開提醒；「AI 依我的修改優化」改回真的 AI 補強（帶使用者寫的內容），和「AI 全新生成」一樣先預覽、按採用才存；確認框的未儲存那行說怎麼存，「回去補分類軸」焦點到存檔鈕。

**來源**：
1. *Understanding SC 2.4.6: Headings and Labels (Level AA)*，W3C WAI，https://www.w3.org/WAI/WCAG21/Understanding/headings-and-labels ：「Headings and labels describe topic or purpose.」
2. *Understanding SC 4.1.3: Status Messages (Level AA)*，W3C WAI，https://www.w3.org/WAI/WCAG21/Understanding/status-messages ：狀態訊息要能被程式判讀（role 或屬性）；範例是「Saved in 'Wedding' album」的提示；技巧 ARIA22「Using role=status to present status messages」、G199「Providing success feedback when data is submitted successfully」。
3. *10 Usability Heuristics for User Interface Design*，Nielsen Norman Group（1994 發表，2024-01-30 複審），https://www.nngroup.com/articles/ten-usability-heuristics/ ：#1 系統狀態可見（「keep users informed about what is going on」）、#2 用使用者的話、#3 使用者的控制與自由、#5 預防錯誤。
4. *Window: beforeunload event*，MDN Web Docs（Mozilla），https://developer.mozilla.org/en-US/docs/Web/API/Window/beforeunload_event ：主要用途是「help prevent loss of unsaved data」；最佳做法是呼叫 `preventDefault()`，另外設 `returnValue` 給舊瀏覽器；「We recommend that you listen for `beforeunload` only when users have unsaved changes … and that you remove the listener when it's no longer needed.」
5. *Page Lifecycle API*，Chrome for Developers（Google），https://developer.chrome.com/docs/web-platform/page-lifecycle-api ：`beforeunload`「should only be used to alert the user of unsaved changes」；「Only add it when a user has unsaved work, and remove it as soon as that work has been saved.」
6. *Keyboards*（Human Interface Guidelines），Apple，https://developer.apple.com/design/human-interface-guidelines/keyboards ：「Respect standard keyboard shortcuts」；標準快捷鍵表 Command-S＝「Save a new document or save a version of a document」。
7. *Keyboard shortcuts for the File menu in Microsoft 365 for Windows*，Microsoft Support，https://support.microsoft.com/en-us/topic/keyboard-shortcuts-for-the-file-menu-in-office-for-windows-1c4b07af-be2e-4c19-8d33-c600a8904043 ：「To quickly save a file, press Ctrl+S.」

**論證**：
- 按鈕寫「AI 依我的修改優化」，實際做的是存檔＋跑立方體：標籤沒有說出它的用途（來源 1），也不是使用者的話（來源 3 #2）。按下去多跑一次模型、又沒有「已儲存」，使用者不知道發生了什麼（來源 3 #1），也無法拒絕那次模型呼叫（來源 3 #3）。所以要有一個只存檔、標成「儲存分類軸」的按鈕，AI 按鈕只做 AI 的事。
- 「已儲存／未儲存」是狀態訊息，要讓螢幕閱讀器也讀得到：用 `role=status`（來源 2 的 ARIA22、G199）。原本的「*」因為選擇器找錯元素從沒顯示，等於沒有狀態（來源 3 #1）。
- 手寫內容離開就不見是資料遺失。離開提醒正是 `beforeunload` 的用途（來源 4、5），屬於預防錯誤（來源 3 #5）。
- Ctrl+S／Cmd+S 是兩大平台的標準「存檔」快捷鍵（來源 6、7），使用者預期它存檔；不接手的話瀏覽器會打開「另存網頁」，和使用者的意思不同。只在存檔鈕看得到、可以按的時候接手，其他頁面與唯讀狀態不受影響。
- AI 補強先預覽、按採用才存：和「AI 全新生成」一致，結果不合意可以捨棄（來源 3 #3、#5）。

**為什麼選這個修法、不選別的**：
- 不選「自動存檔」：審查者列為「可選」。自動存檔要處理衝突與失敗重試，改動大；一個明確的存檔鈕＋狀態行＋離開提醒已經解決資料遺失，且每一步都有來源支持。
- 不選「只改按鈕名稱」：名稱改了，按下去仍會偷跑模型，違反來源 3 #3。
- **證據檢查時的調整**：Fix 9 把 `beforeunload` 監聽在頁面載入時就一直掛著、在函式裡才判斷有沒有未儲存。來源 4、5 都明確建議「只在有未儲存的修改時掛上，存好就拿掉」。所以改成由 `setDirty()` 掛上與拿掉同一個函式 `warnBeforeLeavingUnsavedAxes`（`app/static/js/paq_initial.js`），`paq_interact.js` 不再自己掛。行為對使用者一樣（有未儲存才提醒），只是照文件的建議做。
  - 先紅：在 `3824ad1` 上，新的 `test/js/test_paq_leave_guard_only_while_unsaved.cjs` 失敗：「手寫了分類軸還沒存，卻沒有掛上離開提醒（0 !== 1）」；改完後通過。既有的 `test/e2e/test_e2e_paq_manual_save.py`（手寫後離開要被問）照樣要通過。
- **證據檢查時的第二個調整**：Fix 9 的「儲存分類軸」按鈕用了 inline `onclick="saveManualTaxonomy()"`。PROJECT_STATE §10 已把「拿掉 CSP 的 `'unsafe-inline'`」列為 Approved for implementation，SAI 稽核 r7 L1 也指出 Fix 9 在這個方向上又加了 inline handler。下面三個來源都說 inline 事件處理會被嚴格的 CSP 擋下，應改成在外部 JS 裡 `addEventListener`：
  8. *Content-Security-Policy: script-src directive*，MDN Web Docs，https://developer.mozilla.org/docs/Web/HTTP/Headers/Content-Security-Policy/script-src ：「Note that inline event handlers are blocked as well … You should replace them with `addEventListener` calls」；「Allowing all inline scripts is considered a security risk」。
  9. *Content security policy*，web.dev（Google），https://web.dev/articles/csp ：「This ban includes not only scripts embedded directly in script tags, but also inline event handlers」；把 `onclick` 換成 `addEventListener()`。
  10. *Content Security Policy Cheat Sheet — Refactoring inline code*，OWASP Cheat Sheet Series，https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html ：「The inline code restriction also applies to inline event handlers」。
  所以把這一顆按鈕改成在 `paq_interact.js` 的 `DOMContentLoaded` 裡 `addEventListener('click', saveManualTaxonomy)`（只改 Fix 9 自己加的這一顆；其他既有的 inline handler 照 §10 的計畫另外處理，不在這次範圍）。點擊行為不變。先紅：新的 `test/unit/test_paq_save_button_no_inline_handler.py` 在 `3824ad1` 上 2 個失敗（「『儲存分類軸』按鈕用了 inline 事件處理」「paq_interact.js 沒有用 addEventListener 把『儲存分類軸』接到 saveManualTaxonomy」），改完後通過；按鈕真的能存檔仍由 `test_e2e_paq_manual_save.py` 驗證。
- 獨立觀察（reported，不是來源）：Round 3 審查 g（`roothinks-r3g.md` §3 T3）在真畫面上走過「手寫 → 未儲存 → Ctrl+S → 已儲存 → AI 全新生成先預覽 → 採用 → 復原」，沒有回報 Fix 9 的這些行為有問題。

**檔案**：`app/templates/paq.html`、`app/static/js/paq_initial.js`（`setDirty`、`warnBeforeLeavingUnsavedAxes`、`setTaxSaveStatus`）、`app/static/js/paq_interact.js`（`saveManualTaxonomy`、`runTaxonomyTask('refine')`、Ctrl+S、存檔鈕的 `addEventListener`）、`app/static/js/paq_project.js`；測試 `test/e2e/test_e2e_paq_manual_save.py`、`test/js/test_paq_leave_guard_only_while_unsaved.cjs`、`test/unit/test_paq_save_button_no_inline_handler.py`。

---

## RT-R3F-M1：/setup 把遮罩過的 API key 原封不動送回去，換供應商或模型時真正的 key 被星號取代（資安）

**問題與重現**（審查 f，`roothinks-r3f.md` M1）：`lava_setup.js` 把 `/connection/list` 回的遮罩值（`****…abcd`）放進 key 輸入框，換供應商、模型或按「測試」時又把它送回去；`llm_routes.py` 收到什麼就存什麼。審查者的拋棄式測試印出 `page shows: ****…abcd`、`stored key now: ****…abcd`；真實畫面上換供應商 google→openai 之後畫面看起來一樣，但所有 AI 功能都會在 provider 那邊失敗（截圖 `C03`、`C04`）。Fix 9 的先紅：`test/unit/test_setup_masked_key.py` 在 `424e91e` 上 7 個失敗（例如「換供應商後，存著的 API key 被換成頁面上的遮罩文字」）。

**Fix 9 的修法**（`0b5abea`）：輸入框永遠是空的，旁邊顯示「已設定（…abcd）」或「還沒設定 key」，輸入框 `autocomplete="new-password"`；只有使用者真的輸入新 key 才送 `api_key`。伺服器端：`/connection/update` 收到空白或遮罩值時保留原本的 key（供應商、模型、狀態照改）；`/connection/test` 與 `/connection/fetch_models` 收到空白或遮罩值時，用 `conn_id` 找存著的 key，沒有就回 400，遮罩文字永遠不會被存起來或送去 provider。

**來源**：
1. Django `django.forms.widgets.PasswordInput` 原始碼（官方文件站），Django Software Foundation，https://docs.djangoproject.com/en/5.0/_modules/django/forms/widgets/ ：`PasswordInput(attrs=None, render_value=False)`；`get_context` 在 `render_value` 為 False 時把值換成 `None`，密碼不會被寫回表單。（該頁註明 5.0 已不支援；這個預設值在各版都相同，只用來說明慣例。）
2. *REST API endpoints for GitHub Actions secrets*，GitHub Docs，https://docs.github.com/en/rest/actions/secrets ：「Gets a single repository secret without revealing its encrypted value.」——秘密只能寫入、讀取時只給中繼資料。
3. *API keys*，Stripe Docs，https://docs.stripe.com/keys ：live 模式的 secret key「Stripe displays it one time before you save it … you can't reveal it later」；建立後「you can't view the token again later without rotating your key」。
4. *HTML attribute: autocomplete*，MDN Web Docs，https://developer.mozilla.org/en-US/docs/Web/HTML/Attributes/autocomplete ：`new-password`「may be used by the browser … to avoid accidentally filling in an existing password」。
5. *API3:2019 Excessive Data Exposure*，OWASP API Security Project，https://api-security.owasp.org/editions/2019/en/0xa3-excessive-data-exposure/ ：「Never rely on the client side to filter sensitive data.」

**論證**：
- 成熟的框架與平台都把秘密當「只寫不讀」：表單不把密碼放回輸入框（來源 1），API 不回秘密的值（來源 2），控制台只在建立時顯示一次（來源 3）。原本的頁面把遮罩值放進輸入框，等於把「顯示用的假值」當成「使用者輸入的值」，再送回去就毀掉真正的 key。所以輸入框只用來輸入新的 key，已設定的 key 只顯示末 4 碼。
- 只改前端不夠：任何舊頁面、快取的 JS 或直接呼叫 API 的程式都可能再送遮罩值。來源 5 說不能靠前端過濾敏感資料；同樣地，不能只靠前端「不送」，伺服器要自己認出遮罩值並保留原本的 key，`/test` 與 `/fetch_models` 也要改用存著的 key，遮罩文字才永遠不會被存或送到 provider。
- `autocomplete="new-password"` 讓瀏覽器不要把已存的密碼自動填進這個「輸入新 key」的欄位（來源 4），避免另一種意外覆蓋。

**為什麼選這個修法、不選別的**：
- 不選「把明文 key 傳給頁面」：會把秘密暴露給瀏覽器，違反來源 2、3、5 的做法，也比原本更不安全。
- 不選「只在伺服器比對遮罩」：使用者仍會在畫面上看到假的值，以為那是 key；而且「測試」按鈕在重新整理後會送遮罩值。前後端都改，才同時解決資料完整性與畫面誤導。
- 遮罩的判斷用 `LLMModel._mask_secret` 的輸出格式（一串 `*` 加最後至多 4 個字元）；真的 provider key 不會以 `*` 開頭。這是安全的方向：誤判只會讓「保留舊 key」，不會把任何東西送出去。
- **證據檢查時的調整**：只改可讀性（`lava_setup.js` 的請求內容不再用 `Object.assign(…, 條件 ? {...} : {})`，改成先組物件、有輸入才加 `api_key`；`llm_routes.py` 的兩個小函式加一行說明）。行為不變。沒有放寬任何安全收緊。

**檔案**：`app/llm_service/llm_routes.py`（`_is_masked_key`、`_conn_id_from`、`_effective_api_key`、`update_connection`、`fetch_models`、`test_connection`）、`app/static/js/lava_setup.js`、`app/templates/lava_setup.html`；測試 `test/unit/test_setup_masked_key.py`、`test/e2e/test_e2e_setup_key.py`。

---

## RT-R3F-M2：邀請制／關閉註冊時沒有方法建立帳號與第一個管理者，關閉頁卻說「請管理者建立」（資安）

**問題與重現**（審查 f，`roothinks-r3f.md` M2）：正式 compose 預設邀請制且邀請碼空白（＝不開放）；`/setup` 需要 `system_role=admin`；關閉頁與 HANDOFF 說帳號由管理者建立，但沒有任何頁面、指令或腳本做這件事（`grep set_password` 只找到種子與驗證腳本）。Fix 9 的先紅：`test/unit/test_create_user_cli.py` 在 `424e91e` 上 6 個失敗（例如「Error: No such command 'create-user'.」）。

**Fix 9 的修法**（`27f45c8`）：`flask create-user EMAIL [--admin] [--password-stdin]`（`app/auth/cli.py`）。規則和網頁註冊相同（Email 格式、密碼至少 8 字、Email 不分大小寫唯一）；已有帳號加 `--admin`＝升成管理者（不改密碼），不加就拒絕；密碼預設互動輸入兩次且不顯示，或從標準輸入讀一行，**不能**當命令列參數；不印密碼；失敗時什麼都不寫、exit code 1。關閉頁改成只說「帳號由管理者建立」（關閉模式不收邀請碼）；README 與 HANDOFF 寫第一次部署的步驟。

**來源**：
1. *Command Line Interface — Custom Commands*，Flask（Pallets），https://flask.palletsprojects.com/cli/ ：官方範例就是 `@app.cli.command("create-user")`；用 `app.cli.add_command` 加入的 Click 指令可加 `with_appcontext` 取得應用程式環境。
2. *Options Shortcut Decorators — Password Option*，Click（Pallets），https://click.palletsprojects.com/option-decorators/ ：「Click supports hidden prompts and asking for confirmation. This is useful for password input.」（`hide_input=True`、`confirmation_prompt=True`）。
3. *docker login*，Docker Docs，https://docs.docker.com/reference/cli/docker/login/ ：`--password-stdin`：「Using STDIN prevents the password from ending up in the shell's history, or log-files.」
4. *CWE-214: Invocation of Process Using Visible Sensitive Information*，MITRE，https://cwe.mitre.org/data/definitions/214 ：用敏感的命令列參數啟動程序是弱點；實例 CVE-2001-1565「username/password on command line allows local users to view via "ps"」。
5. *Authentication Cheat Sheet*，OWASP Cheat Sheet Series，https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html ：密碼長度（有 MFA 時短於 8 字算弱；沒有 MFA 時短於 15 字算弱）；註冊時已有帳號要用一般訊息，避免列舉帳號。
6. *Secrets Management Cheat Sheet*，OWASP Cheat Sheet Series，https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html ：§2.7 環境變數等管道「risk exposure through process listing … crash dumps」；§8.3 秘密「Never be logged」。

**論證**：
- 「第一個管理者」無法從網頁產生（網頁需要先有管理者），所以要一個只有能進入伺服器的人才能用的維運指令。Flask 官方的自訂指令範例本身就是 `create-user`（來源 1），這是框架內建的做法，不用另寫腳本。
- 密碼不能放命令列參數：命令列參數會出現在程序列表（`ps`）與 shell 歷史（來源 3、4）。互動時隱藏輸入並要求再輸入一次（來源 2）；給腳本用的 `--password-stdin` 與 Docker 的同名選項同一個理由（來源 3）。指令不印密碼（來源 6 §8.3）。
- 規則和網頁註冊共用一份，才不會一邊比另一邊鬆。CLI 已有帳號時明確說「已經有帳號了」：這是只有能進伺服器的管理者才看得到的維運訊息，不是對外的註冊頁，所以來源 5 的「避免列舉帳號」不適用；網頁註冊仍是一般訊息（審查 f 已確認）。
- 關閉頁的文字改成和實際一致：關閉模式不收邀請碼，叫人「索取邀請碼」會誤導（RT-R3F-L3 同一個原則：說使用者能做的事）。

**為什麼選這個修法、不選別的**：
- 不選「網頁的使用者管理頁」：仍然需要先有第一個管理者，問題沒解決；而且多一個要保護的對外介面。審查者給的兩個選項中，CLI 對外暴露最少。
- 不選「用環境變數給第一個管理者的密碼」：來源 6 §2.7 建議能避免就不用環境變數傳秘密（會出現在程序環境與傾印裡）。
- **請 Owner 看（不是這次改的，只報告）**：CLI 照網頁註冊的「至少 8 字」。來源 5 說沒有 MFA 時短於 15 字算弱；Roothinks 目前沒有 MFA。要不要把網頁與 CLI 一起提高到 15 字，是產品決定（會影響既有使用者註冊），這次不自行更改，記在 PROJECT_STATE 的待決與待辦。這不是放寬：Fix 9 沒有改動長度規則。
- **先紅證據的說明**（Round 3 審查 g L13 要求寫明）：`test_create_user_cli.py` 在 `424e91e` 上的紅是「No such command 'create-user'」，也就是功能不存在。這個發現本身就是「缺少建立帳號的方法」，所以「指令不存在」正是要證明的行為缺陷；同一檔裡另外有「HANDOFF 沒有寫怎麼建立帳號與第一個管理者」這種文件行為的紅。「密碼不能放命令列參數」那一條在 `424e91e` 上是因為指令不存在才通過，Fix 9 的 commit 訊息已寫明，不算先紅。
- **證據檢查時的調整**：`cli.py` 加一句註解說明為什麼共用網頁的規則與為什麼不收命令列密碼。行為不變。

**檔案**：`app/auth/cli.py`、`app/__init__.py`（`register_cli`）、`app/templates/auth/register.html`、`README.md`、`docs/commercial-grade/HANDOFF.md`；測試 `test/unit/test_create_user_cli.py`。

---

## RT-R3F-L1（部分）：上傳成功後，步驟 3 的「已上傳的檔案」仍說「還沒有上傳檔案」

**問題與重現**（審查 f，L1 第一點，截圖 `B06`）：提示說已上傳，但步驟 3 清單要重新整理頁面才出現。原因：`literature_app.js` 上傳成功後只重新載入處理表與文獻庫。Fix 9 先紅：`node test/js/test_literature_upload_refreshes_file_list.cjs` 在 `424e91e` 上失敗（「上傳成功後『已上傳的檔案』清單沒有重新載入」）。

**Fix 9 的修法**（`b33707b`）：上傳成功後也呼叫 `window.literatureOrigins?.loadFileList()`。

**來源**：
1. *10 Usability Heuristics*，Nielsen Norman Group，https://www.nngroup.com/articles/ten-usability-heuristics/ ：#1 系統狀態可見。
2. *Feedback*（Human Interface Guidelines），Apple，https://developer.apple.com/design/human-interface-guidelines/feedback ：回饋要讓人知道「The current status of something」與「The success or failure of an important task」；「Consider integrating status feedback into your interface … near the items it describes」。
3. *Understanding SC 4.1.3: Status Messages*，W3C WAI，https://www.w3.org/WAI/WCAG21/Understanding/status-messages ：G199「Providing success feedback when data is submitted successfully」。

**論證**：同一個畫面上，提示說「已上傳」，清單卻說「還沒有上傳檔案」，兩個狀態互相矛盾，使用者會以為上傳失敗而重傳。成功的狀態要反映在它所描述的項目旁（來源 2），系統狀態要一致可見（來源 1、3）。

**為什麼選這個修法**：一行、沿用頁面已有的載入函式，不另寫刷新邏輯；`?.` 讓沒有這個區塊的頁面不出錯。L1 的第二點（預設對應建立重複候選）要改資料流程，不是一兩行，進待辦（PROJECT_STATE §10）。

**檔案**：`app/static/js/literature_app.js`；測試 `test/js/test_literature_upload_refreshes_file_list.cjs`。

---

## RT-R3F-L2（部分）：協作卡片顯示原始角色代碼、事件代碼與帶微秒的 UTC 時間

**問題與重現**（審查 f，L2 第一點，截圖 `D02`、`D04`、`D06`）：卡片顯示「editor」與「created 2026-12-19T15:27:04.004928 → accepted …」。Fix 9 先紅：`node test/js/test_collaboration_words.cjs` 在 `424e91e` 上失敗（「邀請卡片顯示原始代碼 editor」）。伺服器把時間存成 UTC（`app/models.py` 的 `datetime.now(timezone.utc)`），`isoformat()` 輸出沒有時區後綴。

**Fix 9 的修法**（`b33707b`）：角色與事件換成中文（檢視者／編輯者／共同作者、建立／接受／婉拒／撤銷）；時間在沒有時區時補 `Z` 當成 UTC，再用 `toLocaleString('zh-TW', …)` 顯示成使用者的當地時間，到分鐘。

**來源**：
1. *10 Usability Heuristics*，Nielsen Norman Group，https://www.nngroup.com/articles/ten-usability-heuristics/ ：#2「Use words, phrases, and concepts familiar to the user, rather than internal jargon.」
2. *Clear language*（Writing to GOV.UK standards），GOV.UK（Government Digital Service），https://guidance.publishing.service.gov.uk/writing-to-gov-uk-standards/writing-guidelines/clear-language/ ：「Plain English is mandatory」；避免行話，專門用語第一次出現要解釋。
3. *Date.parse()*，MDN Web Docs，https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Date/parse ：只有日期的字串當 UTC；「does not specify a time zone, will be set to … in the local timezone of the system, because it has both date and time」。
4. *Date.prototype.toLocaleString()*，MDN Web Docs，https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Date/toLocaleString ：回傳「a language-sensitive representation of this date in the local timezone」，委派給 `Intl.DateTimeFormat`。

**論證**：
- `editor`、`created` 是程式內部代碼，不是使用者的話（來源 1、2）。
- 時間的正確性有來源可證：伺服器的字串有日期也有時間但沒有時區，JavaScript 會把它當成瀏覽器的當地時間（來源 3），台灣的使用者會看到慢了 8 小時的時間。補上 `Z` 才是伺服器原本的意思（UTC），再用 `toLocaleString` 轉成使用者的當地時間與語言格式（來源 4）。微秒對使用者沒有意義，顯示到分鐘。

**為什麼選這個修法**：只改顯示，不改 API 與資料格式（其他呼叫者不受影響）；看不懂的值退回「去掉 T、到分鐘」的原字串，不會整張卡片出錯。L2 的其他兩點（儀表板提示待接受的邀請、接受後的連結）要加新流程，進待辦。
- **證據檢查時的調整**：只改可讀性：原本兩個對照表與時間函式擠在兩行、一行多個陳述式，拆成每行一件事，`hasTimeZone` 取名，並寫明為什麼要補 `Z`（引來源 3）。正規表示式與輸出完全不變；`test_collaboration_words.cjs` 照樣通過。

**檔案**：`app/static/js/collaboration.js`；測試 `test/js/test_collaboration_words.cjs`。

---

## RT-R3F-L3（部分）：新研究頁首「負責人 未填寫負責人」、Study 徽章「尚未開啟」

**問題與重現**（審查 f，L3，截圖 `A11`、`B07`）：頁首的標籤已經是「負責人」，值又寫「未填寫負責人」；Study 的徽章「尚未開啟」沒說是什麼沒開啟。Fix 9 先紅：`test_ui_copy_user_words.py::test_new_study_header_and_study_badge_use_plain_words` 在 `424e91e` 上失敗（「PAQ 頁首顯示『負責人 未填寫負責人』」）。

**Fix 9 的修法**（`b33707b`）：值改成「未填寫」；徽章改成「還沒打開文獻或比較」。

**來源**：
1. *10 Usability Heuristics*，Nielsen Norman Group，https://www.nngroup.com/articles/ten-usability-heuristics/ ：#2 用使用者的話。
2. *Clear language*，GOV.UK，https://guidance.publishing.service.gov.uk/writing-to-gov-uk-standards/writing-guidelines/clear-language/ ：用使用者熟悉的字、短而簡單的字，避免行話。
3. *Understanding SC 2.4.6: Headings and Labels*，W3C WAI，https://www.w3.org/WAI/WCAG21/Understanding/headings-and-labels ：「Descriptive labels help users identify specific components within the content.」

**論證**：重複的詞讓頁首讀起來像錯誤；「尚未開啟」沒有說主詞，使用者不知道要開什麼（來源 3）。改成說明具體狀態的白話（來源 1、2）。

**為什麼選這個修法**：只改字串，不改邏輯。L3 其餘兩點（Literature／Manuscript 顯示研究名稱、Study 空狀態指向 Literature 步驟 4）要改資料來源與版面，進待辦。

**檔案**：`app/static/js/paq_project.js`、`app/static/js/study_view.js`、`app/templates/study.html`；測試 `test/unit/test_ui_copy_user_words.py`。

---

## RT-R3F-L5：UX_TASKS.md 在 Fix 8 之後過時

**問題**（審查 f，L5）：UX_TASKS 說最新本機截圖在 `fix7/`，PROJECT_STATE 說 `fix8/`；沒有 Fix 8 的狀態（轉正缺項、匯入選擇、關閉／邀請註冊）；T3 沒提不完整的構想不能轉正。審查者以檔案內容對照確認，屬於文件與事實不符。

**Fix 9 的修法**（`6954d6e`）：UX_TASKS v1.3：`fix9/` 資料夾、T3 手寫分類軸與轉正擋下、T8 key 的處理、U7 第一個管理者、Fix 8 的狀態。

**來源**：
1. *Timeless documentation*，Google developer documentation style guide，https://developers.google.com/style/timeless-documentation ：「Words like now, new, and currently can render such documentation inaccurate, outdated, or unmeaningful.」
2. *SWE-052 Bidirectional Traceability*，NASA Software Engineering Handbook，https://swehb.nasa.gov/display/SWEHBVB/SWE-052+-+Bidirectional+Traceability+Between+Higher+Level+Requirements+and+Software+Requirements ：「Keep the matrix maintained throughout the life of the project」；用文件或試算表追蹤時「It is very important that the project be diligent about keeping such traces up to date」，因為它們不會自動更新。

**論證**：UX_TASKS 是任務到截圖與測試的對照，下一位審查者照它驗收；任務或狀態改了而文件沒改，追蹤就斷（來源 2）。寫「最新」「目前」這種會過時的字，正是它過時的原因（來源 1）。

**為什麼選這個修法**：補上缺的任務與狀態、資料夾指向明確的 `fix9/`，不重寫已通過的段落。

**檔案**：`docs/commercial-grade/UX_TASKS.md`。

---

## RT-SAI6-M1：PA-08 檢查的 [verified] 句子不對，且照字面會要求改寫已推送的歷史

**問題與重現**（SAI 稽核 r6 M1）：PROJECT_STATE 檔頭與 v1.2.0 §19.3 都寫 `git log origin/main..HEAD --format='%an %ae %cn %ce %B' | grep -iE 'co-authored|generated with|anthropic|claude'`「只有機器路徑」。稽核者照原樣跑，結果是一行、不是機器路徑：`055ab1a` 的訊息「Two jobs, triggered on push to claude/** and on pull_request:」（CI 觸發分支的萬用字元）。284 個 commit 的作者與提交者都是 Owner 帳號，沒有署名 trailer。PA-08 寫「有結果就先修」、例外只有機器路徑，照字面做就要改寫已推送的歷史。

**Fix 9 的修法**（`6954d6e`）：兩處 [verified] 改成實際結果；PA-08 的例外寫明「機器路徑與已推送歷史 commit 訊息裡的 CI 分支萬用字元不算，不為此改寫已推送的歷史；作者、提交者、Co-Authored-By、Generated with 的命中沒有例外」（v1.2.0 §13 第 14 條、SAI.md §8、PROJECT_STATE §13；修訂 6 有第 7 節欄位）。

**來源**：
1. *git-interpret-trailers*，Git 官方文件，https://git-scm.com/docs/git-interpret-trailers ：trailer 是「key-value pair with a colon」，「The trailer block is by definition at the end of the commit message」。
2. *Creating a commit with multiple authors*，GitHub Docs，https://docs.github.com/en/pull-requests/committing-changes-to-your-project/creating-and-editing-commits/creating-a-commit-with-multiple-authors ：「Add one or more `Co-authored-by` trailers to a commit message to attribute a commit to multiple authors.」
3. *Git Branching — Rebasing（The Perils of Rebasing）*，Pro Git（git-scm.com），https://git-scm.com/book/en/v2/Git-Branching-Rebasing ：「Do not rebase commits that exist outside your repository and that people may have based work on.」

**論證**：
- 在 Git 與 GitHub 上，「署名」是作者／提交者欄位與 `Co-authored-by` 這類訊息末端的 trailer（來源 1、2）。訊息內文裡一個分支萬用字元 `claude/**` 不是署名；把它當署名是誤判，所以 [verified] 句子要照實寫，例外要寫清楚。
- 為了這種誤判去改寫已推送的歷史，違反 Git 的基本規則（來源 3），而且會讓 SHA 對照表與所有 CI 紀錄再失效一次。所以例外明寫「不為此改寫已推送的歷史」；真正的署名（作者、提交者、trailer）仍然沒有例外，規則沒有放寬。

**為什麼選這個修法、不選別的**：稽核者給兩個選項（寫例外，或把指令改成只看作者／提交者欄位加 trailer 關鍵字）。選「寫例外」：保留協調者規則檔（專案外 `root-phases/fix10-rules.md` 的推送前檢查）指定的同一條指令，不讓 repo 的寫法和協調者的規則分岔。

**檔案**：`PROJECT_STATE.md`（檔頭、§13）、`docs/SAI.md` §8、`docs/spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md`（§13 第 14 條、§19.3、§19.5）。

---

## RT-SAI6-L1：SAI.md §8 的 PA-08 列前有空行，表格在 GitHub 上斷掉

**問題與重現**（SAI 稽核 r6 L1）：`docs/SAI.md:268` 是空行，第 269 行的 PA-08 列因此不在表格裡，渲染後的提議登錄表少了 PA-08。

**Fix 9 的修法**（`6954d6e`）：刪掉空行，檔頭補一句修改紀錄（只改格式）。

**來源**：
1. *GitHub Flavored Markdown Spec — Tables (extension)*，GitHub，https://github.github.com/gfm/ ：「The table is broken at the first empty line, or beginning of another block-level structure.」
2. *Organizing information with tables*，GitHub Docs，https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/organizing-information-with-tables ：表格用 `|` 與 `-` 建立；表格前要有空行才會正確渲染。

**論證**：GFM 規格明定表格在第一個空行結束（來源 1）；所以表格中間的空行把 PA-08 切到表格外。表格前要空行、表格內不能有空行（來源 2）。

**為什麼選這個修法**：刪一個空行就符合規格，不動任何內容。

**檔案**：`docs/SAI.md`。

---

## RT-SAI6-L2：v1.2.0 §16 需求對照沒有隨修訂 5 更新

**問題**（SAI 稽核 r6 L2）：修訂 5 加了 OD-17、OD-18 與 PA-08，但 §16 沒有 PA-08 列，Owner 決策列停在 14 個，數量段落停在修訂 3。

**Fix 9 的修法**（`6954d6e`）：§16 加 PA-08 列，Owner 決策列改成 OD-15～OD-19（17 個），數量段落加修訂 5、6 的行。

**來源**：
1. *SWE-052 Bidirectional Traceability*，NASA Software Engineering Handbook，https://swehb.nasa.gov/display/SWEHBVB/SWE-052+-+Bidirectional+Traceability+Between+Higher+Level+Requirements+and+Software+Requirements ：雙向追蹤確保「all requirements are addressed」，「Keep the matrix maintained throughout the life of the project」。
2. *Traceability matrix*，Wikipedia，https://en.wikipedia.org/wiki/Traceability_matrix ：追蹤矩陣是「a document, usually in the form of a table, used to assist in determining the completeness of a relationship」。

**論證**：§16 是規格條款到位置與狀態的對照；新條款沒有列進去，就無法從對照表確認它被處理（來源 1、2）。

**為什麼選這個修法**：只補缺的列與數字，不改其他列。

**檔案**：`docs/spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md` §16。

---

## RT-SAI6-L3：PROJECT_STATE 有幾處過時句

**問題**（SAI 稽核 r6 L3）：§4「本次」指的是 2026-12-12 的 SAI 修正卻讀起來像 Fix 8；改到的提議漏了 PA-08；§6 依賴段指向 Fix 6 的 run；§7 截圖寫到 `fix7/`；§10 兩項「待審查 e」而審查 e 已完成。

**Fix 9 的修法**（`6954d6e`）：「本次」改成具體的日期與代理；補 PA-08；§6 指向最新的 dependency-audit job；§7 改成到 `fix8/`；§10 兩項依審查結果改分類。

**來源**：
1. *Timeless documentation*，Google developer documentation style guide，https://developers.google.com/style/timeless-documentation ：避免「currently」「now」「new」「latest」這類會讓文件過時的字。
2. *Getting permanent links to files*，GitHub Docs，https://docs.github.com/en/repositories/working-with-files/using-files/getting-permanent-links-to-files ：「The version of a file at the head of branch can change as new commits are made」；要固定就用 commit SHA。

**論證**：「本次」「最新」在下一次修改後就指錯對象（來源 1）；指向「目前的」run 或資料夾的句子也一樣，要寫明確的 SHA、run id 或日期（來源 2 的同一個原則）。PROJECT_STATE 是唯一的進度入口（OD-12），過時句會誤導接手的人。

**為什麼選這個修法**：逐句換成明確的日期、代理、run id 與資料夾名，不刪歷史紀錄。

**檔案**：`PROJECT_STATE.md`。

---

## RT-SAI6-L4：驗收矩陣 G8 列的 `::` 簡寫指錯檔，Fix 8 的參照沒有反引號

**問題**（SAI 稽核 r6 L4）：G8 列限制欄的 `::test_real_compose_config_matches_model` 原本承接 `test_deploy_entries_safe.py`，Fix 8 在它前面插了 `test_registration_switch.py::…` 之後，讀起來像那個檔的函式（該檔沒有這個函式）。U3、U6、F3、F4、F7 列的 Fix 8 參照沒有反引號。

**Fix 9 的修法**（`6954d6e`）：限制欄寫完整的 `test_deploy_entries_safe.py::test_real_compose_config_matches_model`；Fix 8 的參照補反引號；登錄 Fix 9 的測試。

**來源**：
1. *Code in text*，Google developer documentation style guide，https://developers.google.cn/style/code-in-text ：檔名、函式名等用程式碼字型；「In Markdown, use backticks」。
2. *GitHub Flavored Markdown Spec — Code spans*，GitHub，https://github.github.com/gfm/ ：「A code span begins with a backtick string and ends with a backtick string of equal length.」

**論證**：矩陣是「需求→測試函式」的證據登錄，參照要能被人與程式準確對到檔案；靠前一項省略檔名的簡寫，在中間插入新項後就指錯（RT-SAI6-L2 的追蹤原則）。統一用反引號標程式碼（來源 1、2），也讓稽核者能用程式抓出所有參照核對。

**為什麼選這個修法**：寫完整路徑、補格式，不改任何測試。

**檔案**：`docs/ACCEPTANCE_MATRIX.md`。

---

## RT-SAI6-L5：v1.2.0 §3 把會偏移的行號寫成現況

**問題**（SAI 稽核 r6 L5）：`MODULE_ORDER` 寫在 `workflow_status.py:18`，HEAD 是第 19 行。

**Fix 9 的修法**（`6954d6e`）：§3 改用常數名，註明 `:18` 是 `ff2a0bf` 時的位置。

**來源**：
1. *Getting permanent links to files*，GitHub Docs，https://docs.github.com/en/repositories/working-with-files/using-files/getting-permanent-links-to-files ：分支上的檔案會隨新 commit 改變；固定的參照要用 commit SHA。
2. *Timeless documentation*，Google developer documentation style guide，https://developers.google.com/style/timeless-documentation ：寫法要讓文件不因產品變動而失準。

**論證**：沒有釘 SHA 的行號會隨每次改檔偏移（來源 1）；用名稱，或把行號和它所屬的 SHA 一起寫，文件才不會過時（來源 2）。

**為什麼選這個修法**：名稱在搬動程式時不變；保留原行號並標 SHA，歷史對照不丟。

**檔案**：`docs/spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md` §3。

---

## RT-SAI6-I1：專案外驗收條件原檔被加註，§17.1 記的 sha256 不再相符

**問題與重現**（SAI 稽核 r6 I1，資訊項）：專案外 `root-phases/acceptance-criteria.md` 在 2026-12-19 15:08Z（晚於當時 HEAD）加了 G7 的一句註，sha256 變成 `153944d0…`，不是 §17.1 記的 `4d62ed02…`。

**Fix 9 的修法**（`6954d6e`）：重量 §17.1（保留舊值），repo 的 ACCEPTANCE_CRITERIA 逐字補上同一句註（只加註，條件不變），去掉 HTML 註解後和原檔 `diff` 沒有差異。

**來源**：
1. *Secure Hash Standard (SHS), FIPS 180-4*，NIST，https://www.nist.gov/publications/secure-hash-standard-shs?pub_id=910977 ：「The digests are used to detect whether messages have been changed since the digests were generated.」
2. *sha256sum(1)*，Linux man-pages（GNU coreutils），https://man7.org/linux/man-pages/man1/sha256sum.1.html ：「compute and check SHA256 message digest」；`-c, --check`：「read checksums from the FILEs and check them」。

**論證**：§17.1 記 sha256 的目的，就是讓人能確認有約束力的專案外檔案沒有被改過（來源 1）。檔案合法地被加註後，記錄的雜湊必須重量，否則下一位核對者用 `sha256sum -c` 會得到「不符」（來源 2），無法分辨是合法加註還是被竄改。保留舊值讓變更可追溯。

**為什麼選這個修法**：重量並保留舊值，同步的那一句是逐字複製，不改任何條件（SAI §4 的例外允許逐字同步）。

**檔案**：`docs/spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md` §17.1、`docs/commercial-grade/ACCEPTANCE_CRITERIA.md`、`PROJECT_STATE.md` §1。

---

## EV-READ：Fix 9 程式差異的可讀性檢查（證據檢查時做的小修，不改行為）

**問題**：
- `README.md`：Fix 9 加的 Docker 範例，結尾寫成「```` ``` The current Dockerfile ````」，關閉的圍欄後面接了文字。依 GFM 規格這不是關閉圍欄，程式碼區塊會一直延續到下一個 ```` ``` ````，後面整段說明在 GitHub 上會被當成程式碼（下一個區塊的開頭反而變成結尾）。
- `app/static/js/collaboration.js`：兩個對照表與時間轉換擠在兩行，一行裡有多個陳述式，看不出為什麼要補 `Z`。
- `app/static/js/lava_setup.js`：請求內容用 `Object.assign({...}, 條件 ? {api_key} : {})` 條件式合併，要停下來想才看得懂。
- `app/llm_service/llm_routes.py`、`app/auth/cli.py`：兩個小函式沒有說明；CLI 共用網頁規則的原因沒寫。

**來源**：
1. *GitHub Flavored Markdown Spec — Fenced code blocks*，GitHub，https://github.github.com/gfm/ ：「The closing code fence may be indented up to three spaces, and may be followed only by spaces, which are ignored.」「Closing code fences cannot have info strings」。
2. *What to look for in a code review*，Google Engineering Practices，https://google.github.io/eng-practices/review/reviewer/looking-for.html ：「Too complex」通常是「can't be understood quickly by code readers」；好名字要「long enough to fully communicate what the item is or does」；註解要「explain why」。

**論證與修法**：README 的關閉圍欄違反來源 1，是渲染錯誤，把文字移到下一行。其餘依來源 2：一行一件事、給判斷式取名（`hasTimeZone`）、先組請求物件再有條件地加 `api_key`、註解寫「為什麼」並指向本檔的節。全部不改行為：`test_collaboration_words.cjs`、`test_setup_masked_key.py`、`test_e2e_setup_key.py`、`test_create_user_cli.py` 照樣通過。

**沒有改的**：Fix 9 其他新增的程式名稱清楚（`saveManualTaxonomy`、`setTaxSaveStatus`、`_effective_api_key`、`create_user_command`），每個改動處都有註明審查發現的註解；不為了改而改。
