# 驗收條件（2026-12-11 訂，做之前先訂）

共通條件（每個 phase 都要）：
- G1 只在 `commercial-grade-20261211` 分支改，不碰 main，不合併。
- G2 每個修正都有回歸測試，測試先證明漏洞存在、修好後通過。
- G3 原有可跑的測試全部照樣通過（不能變少、不能 skip）。
- G4 每個 repo 都有 GitHub Actions CI（`.github/workflows/ci.yml`），推上去後在分支上是綠燈。
- G5 累積重審：每個 phase 結束時，前面所有 phase 的測試和檢查清單重跑一次，全部仍然通過。

## Phase 0：四個系統的安全漏洞
Roothinks
- R0-1 網址 token 驗證預設關閉，只能用環境變數明確打開（`app/__init__.py:396`）。
- R0-2 掃一次寫死的秘密、正式環境 debug 模式、上傳路徑拼接，發現就修。
Dev Triangle MCP
- D0-1 `--dangerously-skip-permissions` 預設關閉（`server.py:1512`）。
- D0-2 呼叫端不能自訂要執行的程式（`command`、`promptArg`）。
- D0-3 模型回傳的檔案路徑必須在 repo 內，`../` 和絕對路徑一律拒絕（`providers/context_broker.py:137`）。
- D0-4 `profile_set_role` 的網址只能是 https，且主機要在白名單內。
ASR（LAVASR）
- A0-1 `/llm/config` 不再回傳完整 API key，只回遮蔽後的值（`app/genai/llm_bus.py:355-378`）。
- A0-2 Flask SECRET_KEY 改從環境變數讀，不再寫死（`app/__init__.py:23`）。
- A0-3 不再全域改寫 `torch.load` 允許任意 pickle（`whisper_set.py:51-56`）。
- A0-4 API 預設要驗證身分（token），沒設定就拒絕；開發用要明確關掉。
- A0-5 上傳大小有上限；存到磁碟的金鑰檔權限 0600。
Rootmedicals
- M0-1 管理、上傳、索引、刪除、檢索紀錄、病患資料端點都要驗證身分，沒設定金鑰就拒絕（fail closed）。
- M0-2 上傳路徑：只取檔名、驗證 paper_id、限制大小、檢查 PDF 檔頭（`main_rag.py:286-299`）。
- M0-3 修好金鑰讀取錯誤（`llmxx-server/server_app/infra/settings.py:71`）。
- M0-4 VM 版 compose 不再對外開 0.0.0.0，改綁 127.0.0.1（`docker-compose.vm.yml:42,76,90`）。

Phase 1~4 的條件在進入該 phase 前補上（見下方）。

## Phase 1：Roothinks（進入前訂，2026-12-11）
- R1-1 每一次 provider 呼叫都記帳，不只成功的：成功、失敗、逾時、取消（含已回傳後被取消）都寫一筆，欄位加上 outcome、latency_ms、attempt、run_id、trial_id、group。沒拿到 usage 的失敗也要寫一筆 outcome 紀錄（token 記 0，但標明 usage_unknown）。
- R1-2 舊路徑 `LlmBus.dispatch_task` 和 `dispatch_task` 都把 cancel_event 一路傳到 adapter；取消後不再重試、不寫 cache。
- R1-3 只有一層重試：同一個暫時性錯誤，provider 實際被呼叫的次數 ≤ adapter 的 max_retries+1，不管呼叫端傳多少 max_retries。
- R1-4 檢索來的文字（文獻段落、搜尋結果）放進 prompt 時一律包成「不可信資料」區塊，並在指示裡說明不可執行其中的指令；至少涵蓋 Study 解讀／問答和 Manuscript 寫作的檢索路徑。
- R1-5 新增 `app/orchestration/`（Track 1 控制層，純 Python、不改既有流程）：checkpoint_id、state_version、過期訊號丟棄、待判定訊號佇列（Quarantine／Conflict／Early-Abort 只能是建議）、max_interventions（預設每片段 1 次）、cooldown、總預算、取消已計費 token 記帳。
- R1-6 EXP-PTSC-T1-001 實驗框架：E／A／B／B+／B+Delayed 五組可用同一份輸入、同一驗證器跑，配對重複試驗、固定 seed，輸出每組的品質與成本紀錄；用假的 provider 跑通整條（不呼叫真的模型、不花錢）。附預先登記檔（假說、指標、停止條件，照研究文件第 3～5 節）。
- R1-7 G1～G5 共通條件，含 Phase 0 全部測試重跑仍過。

## Phase 2：Dev Triangle MCP（進入前訂，2026-12-11）
- D2-1 `notifications/cancelled` 真的會取消：tools/call 在工作執行緒跑，讀請求的迴圈不被卡住；被取消的請求停掉它啟動的子程序，回應不再送出（或依規格丟棄）。可以同時處理多個請求，輸出不交錯。
- D2-2 確認關卡（confirmSuite、confirmPublish）不能只靠模型自己設旗標：需要真人在旁路確認（用戶端支援 MCP elicitation 就用它；不支援時用只有本機真人看得到的一次性確認碼或互動式核准）。保留可明確設定的舊行為開關，預設是安全的。
- D2-3 驗證套件的指紋綁「工作樹內容雜湊」而不只是 HEAD：套用修補改到測試腳本後，必須重新確認。SECURITY.md 說法和程式一致。
- D2-4 自我修復真的能跑：同一個工作的第二次修補，不會因為第一次修補造成的未提交變更被拒。
- D2-5 工作加上 Track 1 檢查點語義：checkpoint_id、state_version、過期訊號丟棄、每片段介入上限、預算與取消計費紀錄（和 Roothinks app/orchestration 同一套語義）。
- D2-6 G1～G5，含 Phase 0、Phase 1 測試重跑仍過。

## Phase 3：ASR / LAVASR（進入前訂，2026-12-11）
- A3-1 語言清單只有一個來源、可設定：取代 whisper_set.py、routes.py、sync_runner.py 三份寫死的中英對照；每條軌道（slot 1～3，可擴充）可指定語言。
- A3-2 句子含哪些語言改用可替換的語言辨識介面（預設用 Unicode 文字系統判斷，能分中、日、韓、拉丁系；保留接真正 LID 模型的位置），不再只數中文字和英文字。
- A3-3 評分規則依語言切字（中日按字、空白分詞語言按詞，韓文規則寫清楚），新版 norm_v2；norm_v1 在中英資料上的分數完全不變（回歸測試）。
- A3-4 多條軌道共用同一份 ASR 模型，同一段音檔的說話者分離只跑一次（用假模型計數證明）。
- A3-5 容器用非 root 執行；正式環境有不用 Werkzeug 開發伺服器的啟動方式（或說明為何保留、風險多大）。
- A3-6 正式跑分工具輸出 P50/P95 延遲和每種語言的錯誤率；可重現（固定 manifest 和 sha256）。
- A3-7 G1～G5，含 Phase 0～2 測試重跑仍過。

## Phase 4：Rootmedicals（進入前訂，2026-12-11）
- M4-1 把 SpadesZ/rootmedicals-a `fix/client-endpoint-and-stale-paths` 的修正（引用代號對應、拒答偵測、client 端點）移植進正本，附來源說明與測試。
- M4-2 燈號只看「被引用的證據」：缺分數時不再用模型自己給的燈號反推分數（`pipeline.py:91-96`）；證據等級只算真的被引用的段落，不算任一檢索結果。
- M4-3 沒附來源的意見一律拒絕或降級；`claim_verify` 放進正式流程（不只展示模式），未通過驗證的主張不能變綠燈。
- M4-4 每次查詢有稽核紀錄：模型、提示版本、token、延遲、成本、拒答原因、引用清單；紀錄裡沒有可識別病患的資料（只放 HMAC 參照）。
- M4-5 評估集與評估工具（Track 1 的 E 組基準）：引用支持度、拒答率、燈號正確率；用假 LLM 可重現跑完。
- M4-6 Phase 0 留下的 llmebm 查詢端點（MedPilot query、source-details、search、user-state）要驗證身分，fail closed。
- M4-7 G1～G5，含 Phase 0～3 全部測試重跑仍過。

<!-- 2026-12-12 SAI agent：下面的 Round 2 與 Round 3 兩節，從專案外的 root-phases/acceptance-criteria.md（2026-12-11 14:37Z 版）一字不改搬入，讓有約束力的條件都在 repo 內。沒有改寫、放寬或刪除任何條件。
     2026-12-12 Fix 6 修正代理：依 Owner 決策 OD-16（2026-12-12 15:04 UTC，原話「改成95分」），把兩處「通過」與輪數上限同步成專案外原檔的新文字（2026-12-12 15:45Z 版，sha256 67068e4d4c6683eacdddd746e302f0cf2dcc4dc90b9194a4030474b0dc7a3ff6），一字不改：門檻 >90 → >95、不設輪數上限但連續兩輪沒有進步就停下回報。只加嚴，沒有放寬或刪除其他條件；SAI 的登錄是 v1.2.0 提議稿 PA-07（§19.2）。
     2026-12-19 分支改名（`a512954`，OD-18）：G1 的分支名稱照專案外原檔（2026-12-19 12:59Z 版，sha256 4d62ed02e635602b82b5b9f760f2630153e347d9c4e0cb369cb8b6ce92dc8344）同步成 `commercial-grade-20261211`，只改名稱、不改條件（Fix 8 補記，SAI 審查 r5 L1）。
     2026-12-19 Fix 8 註：G7 的凍結版本「RT b0e68bc」是 2026-12-14 歷史改寫前的 SHA（OD-17），改寫後同一個 tree 是 ba95f51（docs/commercial-grade/SHA_MAP_2026-12-14.md）；條文照原檔不改。
     2026-12-22 Fix 9 註（SAI 審查 r6 I1）：專案外原檔在 2026-12-19 15:08Z 由協調者在 G7 加註「（12-14 改寫歷史後同內容的 commit 是 ba95f51）」（sha256 153944d0…，v1.2.0 提議 §17.1）；這裡逐字同步。只加註，沒有改寫、放寬或刪除任何條件。 -->

---

# Round 2：依獨立審查加嚴的驗收條件（2026-12-11 12:30Z 起）

來源：/mnt/project-files/root-review/independent-audit-2026-12-11.md 與 audit-work/{roothinks,dev-triangle-mcp,asr,rootmedicals}.md（以下 F 編號指各 repo 的 audit 檔）。
Round 1（G1–G5、R0/D0/A0/M0、R1、D2、A3、M4）仍然有效；Round 2 加在上面。

## 共同條件（每個 repo）
- G6 獨立審查裡這個 repo 的每一條 Critical / High / Medium 發現都要修好。只有 Low 可以延後，延後要寫理由。任何「不修」都要寫進 REPORT 第 5 節給擁有者決定，並且不能是 Critical / High。
- G7 每個修正都有回歸測試，而且要證明在「凍結版本」（RT b0e68bc（12-14 改寫歷史後同內容的 commit 是 ba95f51） / DTM c912828 / ASR 31b1cfe / RM 68bdbcd）上會失敗，失敗原因必須是行為錯誤，不能只是「模組不存在」或 import 錯誤。證據寫進 commit message 或 PHASE_RESULTS。
- G8 repo 內每一個部署入口（所有 compose 檔、啟動腳本、.cmd/.ps1/.sh 啟動器、override 檔）都要安全：只綁 127.0.0.1 或強制驗證；普通的 `docker compose up` 不能進 dev 模式或關驗證。要有測試掃描這些檔案。
- G9 文件說法要和程式一致：REPORT / PHASE_RESULTS / HANDOFF / SECURITY 裡被審查指出誇大或錯誤的說法都要改正。
- G10 CI 跑到所有新測試；DTM 要 Linux 和 Windows 都過。CI 加上依賴漏洞掃描（pip-audit 或同等工具，至少產出報告）。
- G11 不在本輪範圍（需要擁有者的硬體、資料或帳號），要在 REPORT 明列，審查者不扣分：用真供應商跑實驗、真實多語音檔金標準集、臨床醫師參與的真實醫療評估、GPU VRAM 實測、壓力/長時間測試、備份還原、完整的使用者帳號/SSO/RBAC。

## Roothinks（R2）
- R2-1 所有供應商路徑（OpenAI、OpenRouter、Gemini SDK 主路徑、其他 adapter）都關掉 SDK 內建重試；每一次真正送出的請求都寫進 llm_usage。每條路徑各有一個測試：供應商回 503 時，帳本筆數 = 實際送出次數（F1）。
- R2-2 翻譯器不再疊加呼叫端重試；fan-out 的每次呼叫都記帳（F4）。`/llm` 連線測試路由也要記帳（F8）。
- R2-3 文獻搜尋結果、翻譯器、task_4cv 等所有把外部文字放進 prompt 的地方都包成不可信資料；中和處理要涵蓋非 ASCII 的同形字元（F3、F10）。要有一個測試列舉所有會放外部文字的 prompt 建構點。
- R2-4 dev 模式不能跳過正式環境的保護（SECRET_KEY / FERNET_KEY 檢查、網址 token 關閉）。`docker-compose.override.yml` 改成要明確指定才會用的檔名（例如 docker-compose.dev.yml），普通 `docker compose up` 是安全的正式設定（F2）。
- R2-5 Study 的取消要真的傳到供應商呼叫，有端對端測試（假供應商）（F5）。
- R2-6 PTSC 實驗框架把每次呼叫寫進 R1-1 帳本（run_id、trial_id、exp_group），並提供可接真供應商的模式（不在 CI 跑）；prereg 補上 Incorrect-Hypothesis Contamination 和 Specialization Retention 兩個指標（F6）。超過上限的訊號要延後或明確記錄被丟掉的原因（F12）。
- R2-7 CSRF 失敗處理不能重導到 request.referrer（用 safe_next_url）（F11）。改正 51 個跳過測試的說明（F7）。F9 寫進 REPORT。

## Dev Triangle MCP（D3）
- D3-1 寫威脅模型文件：對手是「能開 shell、同一個 OS 使用者的編排模型」。確認碼不能讓這個對手拿到：預設只用 MCP elicitation；客戶端不支援 elicitation 時預設拒絕（fail closed）；工具回應不能透露確認碼的位置；任何較弱的模式都要操作者明確設定並在文件標示風險（F-2）。
- D3-2 確認過的測試套件，任何會被執行的內容改變都要重新確認，包含被 gitignore 的檔案、`__pycache__`、venv；要有測試重現 F-1（在被忽略的 __pycache__ 放竄改的 .pyc）並證明會要求重新確認或不會執行它（F-1）。
- D3-3 Track 1 檢查點要能影響執行：至少 Early-Abort 會在下一個檢查點停止 job、Quarantine 會擋下 patch 套用；用量不明時 token 預算預設 fail closed（可設定）；USD 預算沒有價格資料時要明確拒絕或可設定價格（F-3、F-5）。Delayed 組做出來，或在 REPORT 明確列為範圍外。
- D3-4 取消要是原子的：patch 要嘛套用並記帳且回應，要嘛完全不套用（F-4）。
- D3-5 預設狀態目錄不在原始碼目錄裡（F-6）；裸執行檔名照 PATH 解析，不先找 cwd（F-7）；不能把某家的金鑰送到另一家的網域（F-8）；處理取消不阻塞讀取執行緒（F-9）；移除沒用的 stdout writer（F-10）；jobs.json 有跨行程的檔案鎖。
- D3-6 等待 elicitation 的請求不能把 worker pool 佔滿（要有上限或獨立的等待池，並有測試）。
- D3-7 以計時判斷的測試改成不依賴時間（或有足夠餘裕且穩定），PHASE_RESULTS 補上「先紅」證據的限制（F-11）。

## ASR（A4）
- A4-1 norm_v2 要穩健：依字元的文字系統分段，一個多出來的假名只影響它附近的 token。要有性質測試：任意插入一個字元，MER 的變化不超過一個 token 的量（F1）。
- A4-2 融合支援 N 個 slot（N ≥ 3）走完整流程（routes → fusion → 評分）；評審提示的語言清單來自語言登錄表，不寫死中英；有 3 種語言的測試（假模型）（F2）。
- A4-3 預設 zh-TW/en 的 coverage guard 和 v1.8 結果相同，用含假名等邊界字串的黃金測試證明（F3）。
- A4-4 pickle 備援預設關閉，只能明確開啟（F4）；磁碟上的 LLM 金鑰加密儲存（金鑰來自環境變數）或只放環境變數，舊的明文檔會被遷移（F5）；空字串金鑰的語意一致（F9）。
- A4-5 盲測匯出不能被還原：預設用隨機的秘密 seed（不是日期），給評分者的檔案拿掉延遲和階段提示，標籤推不回系統名稱（F6）；延遲百分位要把失敗的語句另外列出，不能只算成功的；CLI 和正式評分方法不同時要在報告標示（F7）；音檔內容也要算 sha256 並可釘住（F8）。
- A4-6 改成具名的多把 token（每個用戶端一把，可撤銷），身分寫進 log；上傳和工作有並行上限與頻率限制；加上安全標頭（F5、F11）。
- A4-7 CI 加一個工作：安裝 CPU 版 torch / whisperx，至少 import 並跑過模型層程式（共用模型、diarization 一次）的冒煙測試（不下載大模型的話用最小替身），並在 CI 建一次 Docker 映像（F12）。

## Rootmedicals（M5）
- M5-1 請求內容不能改變驗證強度：`demo_synthetic_fallback` 之類的請求旗標在正式環境無效；demo 路徑只有 ROOTMEDICALS_ENV=dev 才能開；demo 驗證器遇到和來源意思相反的主張不能給綠燈。要有測試重現 F1（來源「建議」、主張「不建議」）並證明不是綠燈（F1）。
- M5-2 摘要句 short_comment 要當成主張一起驗證，沒通過就不能在綠燈下顯示（F2）。
- M5-3 綠燈要求「每一條主張」都有自己被引用的高等級證據支持；驗證器只看被引用的段落（F7、F8）；demo 驗證器的評分也只看被引用的段落。
- M5-4 正式環境驗證通過時，llmxx-server 的 evidence_backed 要能是 true，不依賴 demo；demo fixture 模式在正式環境不能開（F3、F11）。
- M5-5 所有啟動腳本和 compose 檔只綁 127.0.0.1；Qdrant 要設 API key；有測試掃描（F4）。
- M5-6 改成具名的多把用戶端金鑰（可撤銷），稽核紀錄寫入用戶端身分；瀏覽器不能把主金鑰放在 JS 讀得到的 cookie（F5）。
- M5-7 拒答偵測改用 LLM 結構化輸出的拒答欄位為主，正規表達式只當備援；常見改寫要有測試（F6）。
- M5-8 稽核完整性：所有 LLM 呼叫（retriever、驗證器、embedding、adjudication）都算進去，算不到時 token_usage.complete 必須是 false；正式環境寫稽核失敗時要 fail closed（可設定）；用雜湊鏈讓竄改可被發現；拒絕、衝突、快取重放也要有紀錄（F9）。
- M5-9 retrieval_logs 不再存原始病歷文字（只存 HMAC 參照或遮蔽後內容），或有保存期限並自動清除（F10）。
- M5-10 F12 的小問題：健康檢查端點只回最少資訊、空資料庫不回 500；topic generation 不再信任 loopback；刪除沒用的 llm_routes.py；上傳在串流時就限制大小。

## 審查評分規則（每輪審查者都用）
滿分 100：
- 驗收條件達成（Round 1 + Round 2，逐條）40 分
- 安全與隱私（能不能繞過）25 分
- 測試品質（測到對的東西、先紅後綠的證據、穩定）20 分
- 部署設定與 CI 10 分
- 文件誠實度 5 分

上限：還有任何 Critical → 最多 60 分；還有任何 High → 最多 80 分。
通過：連續兩位不同的全新審查者都 > 95 分，而且沒有 Critical / High（OD-16，2026-12-12 15:04 UTC 擁有者「改成95分」；原本是 > 90）。
不設輪數上限（OD-16）；但某個 repo 連續兩輪分數沒有進步，就停下來回報卡住的原因。

---

# Round 3：前端與使用者體驗（UX）驗收（2026-12-11 14:33Z 使用者新增）

使用者原話：「商品類的你要記得要從使用者的角度來看畫面驗收還要看操作模式是否夠直覺夠符合人類夠方便夠全面…」「不能只有驗收後端功能 前端一樣重要」。

從此每輪審查都包含前端與 UX。Round 2 的後端條件（G6–G11、R2/D3/A4/M5）繼續有效。

## 每個 repo 的使用者介面範圍
- Roothinks：Flask 網頁（登入、PAQ、Literature、Study、Manuscript、Submit、/llm 設定頁）。
- Rootmedicals：ebm-rag 網頁／admin、llmebm Medpilot 網頁、llmxx-server 醫師端／client 交付流程。
- ASR：LAVASR 網頁（登入、上傳／錄音、多 slot 結果、LLM 設定）、tester 網頁、score CLI。
- DTM：操作者流程（MCP client 裡的人類確認 prompt、錯誤訊息、tool 回應）、report server 網頁；若 repo 有 Studio 前端也包含。

## U：UX 條件（每個 repo）
- U1 主要任務清單：在 docs/commercial-grade/UX_TASKS.md 列出真實使用者的 3–8 個主要任務，每個寫出步驟數（點擊／輸入）與成功畫面。
- U2 同類產品研究：docs/commercial-grade/UX_BENCHMARK.md，至少 4 個同類產品（附來源網址），列出要採用的模式與理由，以及已實作哪些。
- U3 實際操作驗收：用真的 app（真的後端，假的 LLM／provider）跑每個主要任務，每個主要畫面與狀態截圖，存在 /mnt/project-files/root-review/ux/<repo>/，並在 UX_TASKS.md 引用檔名。
- U4 清楚的文字：按鈕與標籤說明動作；錯誤訊息說明發生什麼、使用者下一步怎麼做；不顯示 stack trace、內部代碼或 raw JSON 給一般使用者。
- U5 狀態完整：每個畫面都有 loading、empty、error 狀態；長任務有進度與取消。
- U6 風險步驟：刪除、送出、覆蓋、花錢的步驟有確認或可復原。
- U7 完整性：使用者完成主要任務不需要開終端機或改設定檔（營運設定除外，需寫在文件）。

## F：前端條件（每個有前端的 repo）
- F1 端對端可用：畫面接真的後端能跑完主要任務。
- F2 前端測試：主要流程有瀏覽器 e2e 測試（pytest + Selenium：本機用 WebKitGTK `xvfb-run`，CI 用 GitHub runner 內建 Chrome），加上必要的元件／JS 單元測試。CI 要跑。
- F3 表單驗證：前端與後端都驗證；錯誤顯示在欄位旁。
- F4 響應式：1280×800 與 390×844 兩種寬度不破版、不需橫向捲動。
- F5 基本無障礙：可用鍵盤完成主要任務、表單有 label、焦點可見、對比足夠；用 axe-core（npm 官方 registry）掃描主要畫面，無 critical／serious。
- F6 無 console error：主要流程中沒有 JS error 或未處理的 promise rejection（測試要收集 window.onerror／console.error）。
- F7 前端安全：無 XSS（使用者與模型輸出都經過跳脫或安全 API）、client bundle 與 HTML 內沒有密鑰、auth token 不放在 JS 可讀的位置（或有說明的例外）、有 CSP。
- F8 視覺一致：同一產品內的顏色、字體、按鈕、間距一致。

## 評分（取代 Round 2 的權重）
功能條件 30、安全／隱私 20、前端與 UX 25、測試品質 15、部署／CI 5、文件誠實 5。
- 有 Critical：上限 60；有 High：上限 80。
- 主要使用者流程走不完或令人困惑：視為 High。
- 審查者必須自己跑真的畫面並截圖，不能只讀程式碼。
- 通過：連續兩位不同的新審查者都 >95 且無 Critical/High（OD-16）。Round 2 舊標準下的分數不算入新標準的連續兩次。

## 本機瀏覽器工具
- Chromium 下載主機被 proxy 擋住；不要找其他主機。
- 已安裝：`/usr/bin/WebKitWebDriver`（webkit2gtk-driver）、`xvfb-run`、fonts-noto-cjk；Selenium 在 `/home/claude/venvs/pw`（也可裝進各 repo 的 venv）。
- 用法：`xvfb-run -a <python> -c "from selenium import webdriver; d=webdriver.WebKitGTK(); ..."`。
