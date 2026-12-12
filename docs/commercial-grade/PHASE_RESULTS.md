# Phase 結果與自審紀錄

> 文件權威：**歷史**（Round 1 自審紀錄；Roothinks Phase 0 的「自審通過」已由 REPORT.md 更正），不再更新。現行規格看 `docs/SAI.md`，目前狀態看 `PROJECT_STATE.md`。（2026-12-12 標註）

## Phase 0（安全漏洞）— 自審通過 2026-12-11 ~08:40Z
| Repo | Commits | 本機測試 | GitHub CI |
|---|---|---|---|
| Roothinks (SpadesZ/roothinks-1.0.1) | 3a61dfa, 5daf44e, 55c8908 | tests+test/unit: 1884 passed, 51 skipped, 0 failed (no torch: host blocked) | run 48743418262 success |
| DTM (SpadesZ/dev-triangle-mcp) | 1c1a1e7..e12152e (6) | 204 passed (162→204) + 2 smoke scripts OK | 沒有觸發：repo 的 Actions 從未執行過（main 也是 0 次），疑似在設定中關閉 → 需使用者開啟 |
| LAVASR (LAVA-Cowork/LAVASR) | 155f4ad..72e3db3 (5) | 99 passed (含 13 個 Flask 測試) | run 48742752531 success |
| Rootmedicals (LAVA-Cowork/rootmedicals) | ec4cd9b..b0ae4b2 (5) | 8+20+91+104 = 223 passed | run 48742754353 success |
- 每個修正都有先紅後綠的回歸測試（各 agent 驗證，抽查 DTM repo_paths / endpoint_policy、ASR security、RM service_auth 程式碼）。
- 額外修正：LAVASR 一個在 main 上就失敗的舊測試（judge JSON 失敗），v1.7 設計已改成退回 slot_1，測試改驗新契約。
- 部署影響：ASR 和 Rootmedicals 現在沒設 token 就拒絕請求（fail closed），上線前要先設金鑰；Rootmedicals VM 改綁 127.0.0.1，thin client 要改連 https 反向代理。
- 待使用者決定：Roothinks docker-compose.override.yml 會讓 `docker compose up` 進 dev 模式、關驗證，公開 VM 可能正在用；Rootmedicals llmebm 查詢端點仍開放（會花 LLM 預算）。

## Phase 1（Roothinks）— 自審通過 2026-12-11 ~09:35Z
- Commits: 574f80a, 4cc6365, 0adb1fb, 55461be, 8f607a7, 7bed9f3（已推上分支）。
- 本機: 1969 passed, 51 skipped, 0 failed（Phase 0 基準 1884 → +85 新測試）。CI run 48750191748 success（含 security-regressions + unit）。
- R1-1～R1-7 全部達成。累積重審：Phase 0 的 Roothinks 回歸測試包含在 1969 內全過；其他三個 repo 在 Phase 1 沒有變動，CI 仍為綠燈。
- 待使用者確認的設計：取消在 provider 回傳後仍算取消（token 照記）；dispatch_task 的 max_retries 只管還沒碰到 provider 的失敗；OpenAI SDK 自帶重試關掉；prereg.md 的 K4 門檻 0.05 是暫定；實驗框架目前只有假 provider 模擬，數字不代表任何效果。
- 未做：prereg 沒涵蓋 Incorrect-Hypothesis Contamination 和 Specialization Retention 兩個指標；C/D 組不在範圍。

## Phase 2（Dev Triangle MCP）— 自審通過（本機）2026-12-11 ~10:10Z
- Commits: 82b65e3..53c9882（10 個，每項先紅後綠），已推上分支。
- 本機: 280 passed（204 → +76），protocol_smoke / report_server_smoke 都 exit 0。
- GitHub CI: repo 的 Actions 被關閉，我這邊的連線不能改設定（PUT actions/permissions 被擋）。已請使用者自己開。開了之後下次推送會跑。
- 累積重審：Phase 0 的 DTM 回歸測試（test_security_d0.py）包含在 280 內全過；Roothinks Phase 0+1 在本 phase 未變動，CI 仍綠；ASR、Rootmedicals 未變動。
- 待使用者確認：approval code 檔同一個 OS 使用者的 agent 讀得到（強保護要靠 elicitation）；套件會寫未追蹤檔時每次都要重新確認；USD 預算沒價格資料時會在第一次呼叫後停；Track 1 延遲交付（Delayed）在 DTM 沒做；Jules 進行中的 HTTP 請求不能中途取消。

## Phase 3（ASR / LAVASR）— 自審通過 2026-12-11 ~10:50Z
- Commits: d46bd55, 740483e, bd9256b, 4207bab, 6454290, 9892cfe，已推上分支。
- 本機: 160 passed（99 → +61）。CI run 48760438317 success。
- 累積重審：Phase 0 的 ASR 安全測試（security_test、test_flask_security 等）包含在 160 內全過；Roothinks（Phase 0+1）、DTM（Phase 0+2）、Rootmedicals（Phase 0）本 phase 無變動。
- 新增套件：gunicorn==23.0.0（正式環境啟動用）。
- 待使用者確認：norm_v2 的切字規則（日文含假名時漢字算日文、韓文按音節、數字算拉丁詞）；CLI 預設仍用 norm_v1；gunicorn 只准 1 個 worker（模型和工作狀態在記憶體）。
- 未實測：Docker 映像、GPU、GKE 部署都沒有在真機上跑過。

## Phase 4（Rootmedicals）— 自審通過 2026-12-11 ~11:25Z
- Commits: e528dff..c14e6e8（11 個，每項先紅後綠），已推上分支。
- 本機: 17 + 29 + 106 + 153 = 305 passed（223 → +82）。CI run 48765018465 success。
- M4-1～M4-7 全部達成。我自己重跑四個測試組，並檢查改動檔案沒有 .env、資料庫、稽核檔或金鑰。
- M4-1 沒有移植的部分：VM 的 http 公網端點、移除 Phase 0 驗證的改動（舊快照）、過敏語料（授權來源要人確認）、大量刪檔（舊快照）。
- 待使用者確認（臨床行為）：綠燈變嚴（要引用高等級證據、每個主張都通過驗證）；正式環境沒設 claim_verify 就不會出現綠燈，且多一次 LLM 呼叫；證據不足顯示黃燈 + evidence_basis 而不是灰燈；llmxx-server evidence_backed 在正式環境仍永遠是 false（舊問題）；state_db.save_retrieval_log 仍存原始病歷摘要（舊問題，在金鑰後面）；部分 LLM 呼叫還沒算進稽核的 token/費用。

## 最終累積重審（四個 repo 都在最終版本重跑）2026-12-11 ~11:45Z
| Repo | 分支版本 | 本機結果 | GitHub CI |
|---|---|---|---|
| Roothinks | 7bed9f3（+ 文件 commit） | 1969 passed, 51 skipped（缺 torch），0 failed | 48750191748 success（程式版本 7bed9f3） |
| DTM | 48b13fc（+ 文件 commit） | 280 passed；protocol_smoke、report_server_smoke 都 exit 0 | Actions 開了之後還沒有任何一次執行；推文件 commit 時再看 |
| ASR | 9892cfe（+ 文件 commit） | 160 passed（LAVASR_REQUIRE_FLASK_TESTS=1） | 48760438317 success |
| Rootmedicals | c14e6e8（+ 文件 commit） | 17 + 29 + 106 + 153 = 305 passed | 48765018465 success |
- 文件 commit 只加 docs/commercial-grade/ 下的 markdown，不改程式。
- 結論：四個系統全部通過，沒有回歸。

## DTM 的 GitHub CI 與 Windows 修正（2026-12-11 ~11:45Z）
- 使用者 11:31Z 再存一次 Actions 設定後，CI 第一次執行（run 48773940204，87357f0）：Linux 全過，**Windows 有 8 個 D2 測試卡住失敗**（test_concurrency_d2、test_confirmation_d2）。
- 原因：Phase 2 的 D2-1 讓 tools/call 在工作執行緒跑。Windows 上子行程會繼承伺服器的 stdin（MCP 輸入管線），讀取迴圈正卡在讀取時，Popen 複製這個 handle 會一直等，工具呼叫因此卡死。這是 Phase 2 自審沒抓到的真 bug（本機只有 Linux）。
- 修正：403c2e4，providers/cancellation.py 沒有 input 時一律 stdin=DEVNULL（taskkill 也是），加 2 個回歸測試（舊程式上先失敗）。
- 結果：本機 282 passed、兩個 smoke exit 0；CI run 48774903068 success（ubuntu-latest 和 windows-latest 都過）。

## 自審方式的限制（誠實說明）
- 每個 phase 都是子代理實作並自驗先紅後綠，再由同一個主 session 重跑測試、看 CI、抽查程式碼。沒有任何一個 phase 用了全新、獨立 context 的審核者。
- 所以這裡的「通過」主要證明測試會過，不證明測試測到對的東西或沒有漏做。使用者已安排獨立審核（另開任務）和 GPT audit，用 docs/commercial-grade/AUDIT_PROMPT.md。
