# 安全熱修候選：跨專案日誌外洩（只含安全修補）

> 文件權威：**輔助**（熱修 H1–H10 的說明與證據）。與規格衝突時以 `docs/SAI.md` 為準；目前狀態看 `PROJECT_STATE.md`。（2026-12-12 標註）

日期：2026-10-27。分支 `codex/security-hotfix-log-isolation-20261027`，**從 `main`（`9655546`）直接開出**。
只含安全修補與必要測試：H1／H2 跨專案日誌外洩（第一輪）、H6 調查工具安全化與 H7 網址 token（第二輪，§6）。**不含** R1–R4 的任何功能、審閱範圍（PA-01）或其他政策變更。**未合併、未部署。**

## 1. 問題（在 `main` 上重現）

| 編號 | 端點 | 問題 | 誰受影響 |
|---|---|---|---|
| H1 | `GET /api/literature/debug/runtime_log_tail` | 沒有 `pid` 參數，Literature 的專案 ACL（`before_request`）直接放行；回傳**全站** `runtime.log` 尾端最多 400 行，以及伺服器日誌路徑 | session 模式：**任何登入者**（含沒有任何專案的人）；Bearer 模式：任何有效 token |
| H2 | `GET /api/literature/debug/flowb_probe`、`POST /api/literature/debug/recover_flowb` | 快照用通用字（`flow b`、`run_translation` 等）過濾全站日誌，把**其他專案**的 Flow B 行給本專案成員；並回傳伺服器日誌路徑 | 任一專案的 viewer 以上成員（`recover_flowb` 需 editor） |

三個端點自 `32e1949`（2026-06-30，main 初始 commit）就存在。前端（`app/static`、`app/templates`）**沒有呼叫**這三個端點；只有手動送出的請求會觸發。

## 2. 修補

- `app/security.py`：新增 `require_system_admin()`。
  - `AUTH_MODE=session`：未登入回 401。已登入但 `system_role != admin` 回 403。
  - `API_AUTH_ENABLED`（沒有 session）：token 無效回 401。token 有效但 `TOKEN_ACL_MAP` 沒有明確寫 `system_role: admin` 回 403。專案 wildcard `*` **不算**全站權限。
  - 兩種認證都關（只有開發／測試）：放行，行為不變。
- `literature_debug_routes.py`：`runtime_log_tail` 先呼叫 `require_system_admin()`。
- `literature_bflow.py`：快照只保留**明確提到本專案 pid** 的行。
  - pid 允許 `[A-Za-z0-9_-]`，所以字界包含 `_` 與 `-`。`LOGA` 不會命中 `LOGA12-p`、`LOGA-x`、`LOGA_x`、`XLOGA-p`；唯一接受的後綴是同一專案的 `-p` 別名。
  - 不再回傳伺服器日誌路徑。
- 殘餘風險（寫明，不宣稱解決）：如果一行日誌同時提到本專案與其他專案，仍會整行回傳。R4 分支改成結構化 pid 欄位，不再靠子字串比對。

## 3. 驗證

| 項目 | 結果 |
|---|---|
| 新測試 `test_security_log_isolation.py`（13） | 修補後 13／13 通過；**還原修補後 9 個失敗**（紅測試成立） |
| 調查工具測試 `test_log_exposure_audit.py`（2） | 通過 |
| 完整回歸，Python 3.12 | 1,109 通過、1 略過、1 失敗。失敗的是 `test_roothinks_full_user_journey_e2e`，**未修補的 main 上同樣失敗**（測試替身參數數量不符，既有問題，與本修補無關） |
| 完整回歸，Python 3.10（main 正式映像版本，用 uv 取得的 CPython 3.10.20；不含 torch／easyocr） | 見 §7 |

已驗證的認證組合：
- session 模式：owner、viewer、mentor、外人都 403；未登入 401；admin 200。
- Bearer 模式：無 token／錯 token 401；專案 token、wildcard token 403；admin token 200。
- 開發模式：維持 200。
- Flow B 探針：owner／viewer／mentor 只看到本專案的行；外人 403；未登入 401；只限本專案的 token 也只看到本專案的行。
- `recover_flowb` 的快照：同樣過濾。

## 4. 部署設定與相容性（只讀檢查，未修改）

| 設定檔 | 認證模式 | 修補後誰能讀全站日誌 |
|---|---|---|
| `docker-compose.gcp.yml` | `AUTH_MODE=session`、`API_AUTH_ENABLED=0` | 只有 `system_role=admin` 的帳號 |
| `docker-compose.prod.yml`／`env.prod.template` | `FLASK_ENV=production` → 預設 `AUTH_MODE=session`；`API_AUTH_ENABLED=1` | session admin；或 `TOKEN_ACL_MAP_JSON` 中明確 `system_role: admin` 的 token |
| `docker-compose.override.yml`（開發） | 都關 | 不變 |

> 2026-12-11 更正（commercial-grade Round 2，R2-4）：上表是 2026-10-27 的歷史紀錄。開發覆蓋檔已改名為
> `docker-compose.dev.yml`，必須用 `-f` 明確指定，不再被 `docker compose up` 自動載入；開發模式也改為
> `AUTH_MODE=session`、必須有 `SECRET_KEY`／`FERNET_KEY`、只綁 127.0.0.1。見 `docs/commercial-grade/REPORT.md`。

- **部署前要確認**：至少一個維運帳號的 `system_role` 是 `admin`，否則沒有人能用這個除錯端點。這不影響產品功能，因為前端沒有呼叫它。
- **回滾**：沒有資料庫遷移、沒有新設定項、沒有新相依。回滾就是 revert 這個 commit。
- **與隔離開發堆疊的關係**：R3／R4 分支已經有同名的 `require_system_admin`（在 `security.py` 另一個位置）。日後合併時保留一份即可，行為相同。

## 5. 歷史暴露調查（非破壞性；**不能宣稱沒有發生過**）

工程端**沒有、也不應取得**正式日誌。以下是根據原始碼與可取得證據的結論與限制：

1. **暴露期間**：從 main 初始 commit（2026-06-30）到修補部署為止，所有部署版本都有 H1、H2。
2. **能不能知道有沒有人呼叫過**：可以部分知道。
   - 正式環境用 gunicorn，`--access-logfile -` 把每個請求（含路徑與狀態碼）寫到容器 stdout。GCP 部署在 Cloud Logging。
   - 存取日誌**沒有使用者身分**，只有 IP 與時間。保留期以外的資料無法判斷。
   - gunicorn 的 access logger `propagate=False`（已讀 gunicorn 原始碼確認），所以這些行**不會**進 `runtime.log`。
3. **被讀到的會是什麼**：
   - `runtime.log` 由 root logger 以 INFO 寫入，涵蓋所有專案（`app/system_runtime.py`）。
   - 每次呼叫最多拿到當時尾端 400 行。
   - 用合成資料的瀏覽器旅程日誌示範（`security_hotfix_evidence/synthetic-runtime-log-categories.json`）：主要內容是伺服器路徑、主機資訊、pid 與請求路徑。
   - 正式日誌的實際內容（論文標題、錯誤堆疊、提示詞片段）**未知**。程式碼中有提示詞前 15 字（`task_8drafter`）與 API key 解密失敗訊息（不含金鑰本身）的記錄點。
4. **給 Owner／維運的步驟**（只讀）：
   ```sh
   # 1) 匯出部署期間的 gunicorn 存取日誌（GCP: Cloud Logging 依容器篩選）與 runtime.log* 副本
   python scripts/security/log_exposure_audit.py --access access-*.log --runtime runtime.log* --out exposure-report.json
   ```
   報告列出受影響端點的每次 200 回應（時間、IP）、網址帶 token 的行數，以及 runtime 日誌的類別計數。
   **報告不含任何日誌原文**（v2，見 §6 H6）。加上 `--manuscript-data <data 副本>` 可統計已存稿件中帶 token 的網址數。
   **有 200 的呼叫**：對照登入紀錄找出帳號，再依內容類別判斷是否需要通知。
   **沒有找到**：只代表「在涵蓋的時間範圍內沒有紀錄」，要連同涵蓋範圍一起報告。

## 6. 第二輪（2026-10-28）：調查工具與網址中的 token

### H6 調查工具本身會外洩（已修）

- v1 的報告輸出「遮罩後樣本」。但遮罩只處理 email 和部分金鑰格式。
  - 負向控制：用同一組對抗日誌（10 個隨機秘密）測 v1，**洩漏 4 個**：路徑段落、格式錯的 IP 欄位、提示詞、論文標題。
- v2（`roothinks.log_exposure_audit/2`）完全不輸出日誌原文：
  - 存取日誌：只輸出驗證過格式的時間、IP、方法、狀態碼。端點名稱一律輸出程式內建常數，不輸出查詢字串。
  - runtime 日誌：只輸出類別計數。
  - 另外統計「網址帶 token 的行數」，以及「已存稿件中帶 token 的網址數」（只給數量，不給值或專案 id）。
- 對抗測試 `test_log_exposure_audit.py`（4 個）：秘密值每次隨機產生，在報告 JSON 全文搜尋。v2 洩漏 0 個。

### H7 Manuscript 把 token 放進網址（已修）

**影響範圍**
- `manuscript_image.js`、`manuscript_wsui.js` 的 `_withAuthToken` 把 `?access_token=` 接在圖片網址後面。
- 圖片的 `<img src>` 會被**存進稿件 HTML**。所以 token 會出現在：
  - 版本檔、主論文版本、匯出；
  - 協作者的畫面；
  - gunicorn 存取日誌、代理紀錄。
- Word 匯入的網址也帶 token。這一個是多餘的，因為標頭裡已經有 token。
- 只有用 Bearer token 的部署受影響（`API_AUTH_ENABLED=1`，prod compose 是這種）。GCP compose 是純 session 模式，瀏覽器沒有 token，不受影響。

**修補（相容，不改既有認證規則）**

| 層 | 改動 |
|---|---|
| 前端 | 不再組出 token 網址；Word 匯入只用標頭 |
| session 使用者 | 讀圖靠登入 cookie。成員檢查明確寫在圖片路由。說明：main 的全域模組守衛本來就會擋非成員，所以**這不是新發現的漏洞** |
| 只有 token 的用戶端 | 新的 `POST /manuscript/api/image_session` 用標頭 token 換 HttpOnly、SameSite=Strict 的票證 cookie。限定 `/manuscript/image/<pid>/` 路徑，12 小時過期。票證不含 token，只有 HMAC 簽章和 token 指紋；token 從設定移除後立即失效 |
| 已存稿件 | 存檔時去除 `src`／`href` 中的 `access_token`／`token`／`api_key`。讀取舊版本時也去除。**舊檔本身不改寫**，要清理需要 Owner 授權 |
| 存取日誌 | `app.gunicorn_logging.RedactingLogger` 把 token 值換成 `[REDACTED]`。已加進 Dockerfile CMD |
| 相容 | 網址 token 預設仍接受（舊書籤、工具）。使用時記一筆不含 token 的警告。設 `API_QUERY_TOKEN_ALLOWED=0` 可關閉 |

**驗證**
- `test_url_credentials.py`（9 個）：拿掉修補後有 7 個失敗。另外 2 個在舊程式也通過：
  - 成員檢查：main 本來就擋非成員；
  - 前端檢查：第一版正規式太鬆，已加強並重新做紅測試。
- 真瀏覽器 `hotfix_token_browser.cjs`（main 程式碼、合成伺服器）：
  - token 模式：取得票證後，圖片用不帶 token 的網址載入成功，**所有請求網址都不含 token**。
  - session 模式：同樣通過。
  - 負向控制：token 模式在舊程式上，圖片載不出來，也沒有票證。
  - 證據：`security_hotfix_evidence/browser-token.json`、`browser-session.json`。

**仍需 Owner 決定**
- 已存稿件與存取日誌中曾出現的 token，**應視為已暴露**。是否輪替 token 由 Owner 決定，工程端不能自行輪替。
- 先用工具統計範圍：`log_exposure_audit.py --manuscript-data <副本> --access <存取日誌副本>`。
- 舊稿件檔是否清理（改寫既有資料）。
- 何時把 `API_QUERY_TOKEN_ALLOWED` 設為 0。

## 7. Python 3.10 回歸（main 正式映像的 Python 版本）

環境：CPython 3.10.20（uv），`requirements.txt`＋`requirements-dev.txt`，去掉 easyocr（需要 torch，PyTorch 套件來源在雲端 403）。

| 樹 | 結果 | 失敗清單 |
|---|---|---|
| 未修補的 `main`（`9655546`） | 1,096 通過、1 略過、1 失敗 | `test_roothinks_full_user_journey_e2e`（測試替身 lambda 參數數量不符） |
| 熱修分支 | 1,110 通過、1 失敗（新增 13 個測試；調查工具的 2 個測試另外在 3.10 跑過，通過） | **同一個**既有失敗，沒有新增失敗 |

修補前後的失敗清單逐行比對完全相同。略過數 1 → 0，是因為測試在兩個工作樹寫入 `data/` 的先後不同（`main` 沒有 R2-1 的資料防護，這是已知差異），不是本修補造成。

### 第二輪回歸（H6＋H7）

- Python 3.10 與 3.12：都是 1,123 通過、1 失敗。失敗清單與未修補的 `main` **逐行相同**（同一個既有 user journey 失敗）。
- 新增測試：`test_log_exposure_audit.py`（4）、`test_url_credentials.py`（9）。
- 真瀏覽器：token 與 session 兩種模式都通過，舊程式的負向控制失敗。


## 8. 第三輪：發佈準備（2026-10-31）

| 項目 | 結果 |
|---|---|
| 票證 cookie 的 `Secure` | **確認有缺口並已修**。本專案沒有 ProxyFix，TLS 在反向代理終止時 `request.is_secure` 是 False，所以舊版票證 cookie 少了 `Secure`。現在跟隨 `SESSION_COOKIE_SECURE`（正式環境預設 1），直接 HTTPS 時也一定加。紅測試：代理情境在舊程式失敗。真瀏覽器：應用程式看到 HTTP、`SESSION_COOKIE_SECURE=1` 時，cookie 是 `Secure`，圖片仍正常載入（`browser-token-secure.json`） |
| `API_QUERY_TOKEN_ALLOWED` | **確認有缺口並已修**：上一輪只讀 app.config，正式環境的環境變數沒有接上。現在由 `create_app` 讀取環境變數；Socket 連線網址上的 token 也受同一開關控制 |
| 部署前檢查 | `deploy_preflight.py`：token 認證開著但 `SESSION_COOKIE_SECURE=0` → FAIL；`API_QUERY_TOKEN_ALLOWED` 不是 0 → WARN |
| 關閉網址 token 的遷移 | [`RUNBOOK_QUERY_TOKEN_SHUTOFF.md`](RUNBOOK_QUERY_TOKEN_SHUTOFF.md)：盤點用戶端 → 重疊輪替 → 切換 → 金絲雀驗證上游日誌 → 回滾。驗證腳本 `query_token_shutoff_check.py` 在切換前（1）與切換後（0）都測過；預期與實際不符時會失敗 |
| 舊稿件清理 | [`RUNBOOK_MANUSCRIPT_CREDENTIAL_CLEANUP.md`](RUNBOOK_MANUSCRIPT_CREDENTIAL_CLEANUP.md)＋`manuscript_credential_cleanup.py`：預設只演練；套用時先備份再改；以檔案為單位、可還原。**只在合成資料上執行過** |
| 調查工具涵蓋範圍 | 報告新增 `coverage` 段：每種輸入是否提供、時間範圍、是否能下結論、缺少哪些輸入。新增 `query_token_warning` 計數，以及稿件檔的檔數、時間範圍、無法讀取的檔數。對抗測試仍是 0 洩漏 |

### 第三輪回歸

- Python 3.10 與 3.12：都是 1,137 通過、1 失敗。失敗清單與未修補的 `main` **逐行相同**。
- 真瀏覽器全部通過：token、session、正式 cookie 模式（`HOTFIX_SECURE=1`）。

## 9. 第四輪：寫作 AI 對話的章節隔離（H8，2026-11-01）

- **發現**：R5 的 Socket 權限矩陣（整合分支）發現 `cmd_load_chat` 只檢查專案成員資格。限定編輯（coauthor）只要指定別章的 section，就能讀到別章的寫作 AI 對話。
  - 同一個讀取路徑上，`cmd_load_block` 早就有章節檢查，這裡漏了。
  - `main` 也有同樣問題，屬於既有章節隔離政策的漏洞，**不是新政策**。
- **修補**：在讀取之前加上章節讀取檢查（`_socket_can_read_section`）。editor 與 viewer 可以讀全部章節，行為不變。
  - 教授審閱身分的部分依賴 PA-01（提議中），**不放進熱修**。
- **驗證**：
  - `test_manuscript_chat_section_scope.py`（3 個）：拿掉修補後 1 個失敗。
  - Python 3.10 完整回歸：1,140 通過、1 失敗，失敗清單與未修補的 `main` 逐行相同。

## 10. 第五輪：章節結構只有 editor 以上能改（H9，2026-11-01）

- **發現**：R6 的流程稽核發現 `POST /manuscript/api/sections/<pid>`（`save_sections`）只檢查專案成員資格。
  - viewer、限定編輯（coauthor）、教授審閱身分都能送出新的章節清單。
  - 伺服器會先刪掉全部章節設定再重建。所以這些角色能刪除或改名整份稿件的章節，包括別人被指派的章節。
  - 章節檔案還留在磁碟上，但會從介面、全篇總裝和 AI 脈絡中消失。
  - `main` 也有這個問題。R4／R5 的寫入矩陣沒發現它，因為通用探測內容沒有 `sections` 欄位，請求在格式檢查就被拒絕了。
- **修補**：在任何資料庫變更之前先檢查 `_socket_can_write`（editor 以上）。讀取章節清單（GET）的行為不變。
  - 這是既有角色政策（viewer 唯讀、coauthor 只寫被指派的章節）的漏洞，**不是新政策**。
- **驗證**：
  - `test_manuscript_sections_acl.py`（3 個）：修補前 viewer 與 coauthor 兩個測試失敗，修補後全過（3.12 與 3.10）。
  - 整合分支的寫入矩陣已補上真實的 `sections` 探測內容。

## 11. 第六輪：Flow B 診斷快照的混合專案日誌（H10，2026-11-02）

- **問題**：§2 寫明的殘餘風險「一行同時提到本專案與其他專案，仍會整行回傳」確認可利用，而且不只混合行。
  - `main` 的全站日誌沒有結構化出處，快照只能用「文字提到本專案 pid（嚴格字界）＋ Flow B 關鍵字」挑行。文字無法證明一行屬於哪個專案。
  - 紅測試（`test_flowb_log_r7_hotfix.py`，修補前 6 個失敗）證明以下四種**別的專案**的行都會給本專案的 owner／viewer／mentor 與專案 token：
    1. 別的專案的輸出路徑中有一段等於本專案 pid（`/…/OTHER-p/literature/LOGA/…`）；
    2. 同時列出兩個專案的佇列狀態行；
    3. 別的專案的 traceback 續行，例外訊息提到本專案；
    4. 別的專案把論文 id 取成本專案的 pid（paper_id 允許 `[A-Za-z0-9_.-]`，`LOGA-p` 是合法的論文 id）。
  - 另外，快照的 `events_tail`（輸出檔路徑、子程序結果的 input/output 路徑）與 `process_log`（例外訊息）含**伺服器絕對路徑**。第一輪已因同一理由移除 `runtime_log.path`，這裡是漏網的同類資料。事件檔本身是每篇論文一個檔，**沒有**混入別的專案的事件。
- **修補（選最小、最安全的做法）**：
  - `literature_debug_routes.py`：`flowb_probe` 與 `recover_flowb` 回傳前呼叫 `require_system_admin()`。不是系統管理員 → `runtime_log` 只剩 `tail_hits: []`、`withheld_lines`（挑中的行數）與說明（完整日誌請管理員用 `runtime_log_tail`）。
  - 系統管理員（session admin 或明確 `system_role: admin` 的 token）與開發模式（兩種認證都關）行為不變，仍拿到 pid 過濾後的行。管理員本來就能讀全站日誌，不擴大權限。
  - `literature_bflow.py`：快照的 `tail_hits`、`events_tail`、`process_log` 中的伺服器絕對路徑縮成 `…/檔名`。
  - **為什麼不改成更聰明的文字比對**：任何文字規則都能被路徑、論文 id 或混合行繞過；只有結構化出處（R 堆疊的 `[pid=…]`）能證明出處。熱修不帶入那套機制，所以一般成員一律不給原文。
- **對研究者的影響**：無。三個除錯端點前端都沒有呼叫（§1）；`events_tail`、`db` 狀態、產物統計照常回傳。
- **刻意改變的既有期待值**：`test_security_log_isolation.py` 的 H2 成員測試原本期待 owner／viewer／mentor 與專案 token 看到本專案的行。現在改為期待 `tail_hits == []`、`withheld_lines == 2`。並新增「已是成員的系統管理員只看到本專案的行」與「admin token 看到本專案的行」的檢查。其他 H1／H2 測試不變。
- **驗證**：
  - `test_flowb_log_r7_hotfix.py`（9 個）：修補前 6 失敗、3 通過（管理員與開發模式不變的檢查）；修補後 9／9 通過。
  - `test_security_log_isolation.py`＋`test_log_exposure_audit.py`＋新測試：28 通過（Python 3.10）。
  - Python 3.10 完整回歸：1,153 通過、1 失敗。失敗清單與未修補的 `main` **逐行相同**（同一個既有 user journey 失敗）。
- **殘餘風險**：系統管理員從 `flowb_probe` 拿到的行仍是文字比對結果，可能含別的專案的行；管理員本來就能讀全站日誌，所以不是越權，但不要把這些行轉給一般成員。

## 12. 併入 R 堆疊的整合註記（2026-11-01，整合分支 `codex/integration-hotfix-r5-20261101`）

上面各節描述的是熱修分支（從 `main`）的作法。熱修併進 R5（`81789fc`）後，同一個安全性質在 R5 已有、而且較完整的實作，整合樹以 R5 為準：

| 熱修項目 | 整合樹採用的實作 | 說明 |
|---|---|---|
| H1 `require_system_admin` | R5 `app/security.py` 唯一一份 | 行為相同（session 需 `system_role=admin`；token 需 `TOKEN_ACL_MAP` 明確 admin；wildcard 不算） |
| H2 Flow B 快照過濾 | R5 結構化出處欄位 `[pid=…]`（`app/log_provenance.py`） | 取代熱修的「文字裡找 pid」：未標記的舊行一律排除、別的專案的行即使文字提到本 pid 也不給。`test_security_log_isolation.py` 的日誌改成帶出處欄位的格式，原斷言全保留，另加偽造提及與未標記舊行的排除檢查 |
| H7 `check_and_save_block` 去除網址憑證 | R5 版：去除後交給 `check_and_save_json`（鎖內比對 `_rev`） | 去除憑證的步驟保留 |
| H8 `cmd_load_chat` | R5 版：章節檢查＋審閱範圍檢查 | 熱修只有章節檢查；R5 另擋教授審閱身分（PA-01，提議中） |
- R7 整合（2026-11-02，`codex/integration-hotfix-r7-20261102`）：H10 的成員規則保留（一般成員拿不到全站日誌原文）；R 堆疊的結構化出處過濾（R7 加強：所有出處一致才標專案、續行與換行偽造無效、共用元件標 `-`）決定管理員看到哪些行。`literature_bflow.py` 的衝突保留 R 堆疊版本；`_redact_server_paths` 兩邊相同，只留一份。
