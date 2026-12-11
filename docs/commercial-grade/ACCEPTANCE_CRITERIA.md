# 驗收條件（2026-12-11 訂，做之前先訂）

共通條件（每個 phase 都要）：
- G1 只在 `claude/commercial-grade-20261211` 分支改，不碰 main，不合併。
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
