# 四個系統「商用等級」分 phase 優化：總報告

日期：2026-12-11
狀態：**全部 phase 自審通過，等你 audit。沒有合併任何東西。**

這份報告在四個 repo 的同名分支 `claude/commercial-grade-20261211` 都有一份，內容相同，路徑是 `docs/commercial-grade/REPORT.md`。
同一個資料夾還有：
- `ACCEPTANCE_CRITERIA.md`：每個 phase 事先訂好的驗收條件。
- `PHASE_RESULTS.md`：每個 phase 的自審紀錄。
- `HANDOFF.md`：給下一個接手的人（或 AI）的交接說明。

範圍：只做「商用等級的品質」。商業授權（例如 NLLB 權重是 CC-BY-NC）不在這次範圍。

---

## 1. 一眼看完

| 系統 | Repo | 起點 | 提交數 | 測試（前 → 後） | GitHub CI（最新） |
|---|---|---|---|---|---|
| Roothinks | SpadesZ/roothinks-1.0.1 | codex/integration-hotfix-r7-20261102 @ a0f0c32 | 9 + 文件 | 沒有 CI → 1969 passed, 51 skipped | 見 PHASE_RESULTS / 第 6 節 |
| Dev Triangle MCP | SpadesZ/dev-triangle-mcp | main @ 10368d6 | 16 + 文件 | 162 → 280 passed，2 個 smoke 都通過 | 見第 6 節（Actions 剛開） |
| ASR (LAVASR) | LAVA-Cowork/LAVASR | main @ ee94334 | 11 + 文件 | main 上有 1 個舊測試本來就失敗 → 160 passed，0 失敗 | 見第 6 節 |
| Rootmedicals | LAVA-Cowork/rootmedicals | main @ aa28f18 | 16 + 文件 | 沒有 CI → 305 passed（4 組） | 見第 6 節 |

順序照你定的：Phase 0 先修四個系統的安全漏洞 → Phase 1 Roothinks → Phase 2 DTM → Phase 3 ASR → Phase 4 Rootmedicals（最後）。

## 2. 做法

1. 每個 phase 開始前，先把驗收條件寫進 `ACCEPTANCE_CRITERIA.md`。共同條件 G1–G5：
   - 每個修正都有回歸測試，而且先證明測試在舊程式碼上會失敗（先紅後綠）。
   - 原有測試不能壞，不能加 skip 跳過。
   - 不放金鑰、資料庫、病歷、模型檔進 repo。
   - CI 要跑到新測試。
   - 有改設定或部署行為的，要寫進文件。
2. 做完自審：我自己重跑全部測試、看 diff、檢查有沒有敏感檔案，再推上分支看 CI。
3. 通過才開下一個 phase。每個新 phase 做完，**連同前面所有 phase 一起重審**（重跑前面 repo 的測試、確認 CI 還是綠的）。
4. 最後一次累積重審：四個 repo 在最終版本全部重跑（結果在第 6 節）。

## 3. 每個 phase 做了什麼（白話）

### Phase 0：四個系統的安全漏洞

- **Roothinks**
  - 網址帶 token 登入預設關掉。
  - 修掉「登入後跳轉到任意網站」的漏洞。
  - LaTeX OCR 不再用 shell 執行指令。
  - docx 壓縮檔有大小上限，防壓縮炸彈。
  - 正式環境用預設的 SECRET_KEY 會拒絕啟動。
  - 新增 GitHub Actions CI。
- **DTM**
  - 「跳過權限確認」改成要明確打開才有。
  - 工具呼叫不能自己指定要執行哪個程式。
  - 模型回傳的檔案路徑必須在 repo 裡面。
  - API 端點只能連 https 和白名單主機。
- **ASR**
  - 拿掉全域的 torch.load 不安全載入。
  - API 金鑰在畫面和回應裡遮起來。
  - 加上 token 驗證，沒設 token 就拒絕（fail closed）。
  - SECRET_KEY 從環境變數讀。
  - 上傳有大小上限，開發伺服器只綁本機。
  - 新增 CI。
- **Rootmedicals**
  - ebm-rag 和 llmxx-server 沒有金鑰就拒絕請求。
  - 上傳和刪除都防路徑穿越。
  - 修正 AES/HMAC 金鑰「把值當成變數名」的 bug。
  - VM 的 docker compose 只綁 127.0.0.1，前面要放 TLS 反向代理。
  - 新增 CI。

### Phase 1：Roothinks（NOUS PTSC Track 1 的實驗地基）

- **LLM 用量帳本**：每一次呼叫 provider 都記下來，包含：
  - 失敗的、被取消的、重試的呼叫；
  - 延遲；
  - 實驗編號和組別。
  這是「取消一次省多少錢」能算得準的前提。
- **只留一層重試**：之前 SDK、provider、dispatcher 三層重試會疊起來，現在只剩一層。
- **取消訊號一路傳下去**：Study 的 tutor 和比較功能也能中途停。
- **外部文字包成「不可信資料」區塊**：文獻、上傳檔、網頁內容放進 prompt 前都會包起來，防 prompt injection。
- **新增 `app/orchestration/` Track 1 控制層**：
  - checkpoint 和 state_version；
  - 過期訊號丟掉；
  - 三種 advisory 訊號；
  - 每段最多介入 1 次、冷卻時間、總預算。
- **EXP-PTSC-T1-001 實驗框架**：
  - 有 E / A / B / B+ / B+Delayed 五組；
  - 有 K1–K6 停止條件；
  - 有預先登記的實驗計畫和 CLI。
  - **目前只用假 provider 模擬，數字不代表真實效果。**

### Phase 2：Dev Triangle MCP

- **同時處理多個請求**：MCP server 用 worker pool 同時處理多個 tool call，會處理 `notifications/cancelled`，取消時整個子程序樹都會被終止。
- **測試套件的確認綁到「HEAD + 工作目錄內容雜湊」**：改了沒提交的檔案也要重新確認。
- **confirmSuite / confirmPublish 要人確認**：用 MCP elicitation，或一次性確認碼（10 分鐘、最多 5 次）。agent 不能自己替人按確認。
- 同一個 job 的第二個 patch 可以疊在第一個上面。
- **job 有 Track 1 的 checkpoint 語意**：訊號、預算、取消時已計費的 token 都記下來。

### Phase 3：ASR（LAVASR）

- 語言設定集中成一個登錄表，不再寫死只有中英。這是「一句話多語言」的第一步。
- 語言辨識可替換（預設用 Unicode 文字系統判斷）。
- 新增 norm_v2 評分：按語言分開算。舊的 norm_v1 一個位元組都沒變，舊分數可以直接比。
- 多個 slot 共用一個 ASR 模型，每個檔案只做一次語者分離。
- **正式部署**：
  - Docker 用非 root 使用者；
  - 用 gunicorn 跑，固定 1 個 worker（因為模型和工作狀態在記憶體）；
  - 不准用 Werkzeug 開發伺服器上線。
- **可重現的評分 CLI**：
  - 輸入清單和參考答案都記 sha256；
  - 算 P50/P95 延遲；
  - 支援盲測匯出：打亂順序，答案表另外存。

### Phase 4：Rootmedicals（放最後）

- **把 rootmedicals-a `fix/client-endpoint-and-stale-paths` 的修正移植過來**：
  - 引用代號 C1..CN 對回真實 chunk；
  - 拒答偵測補上改寫語序；
  - legacy 過時路徑；
  - 醫師端交付包。
  會讓 Phase 0 退步的部分沒有移植，原因見 PHASE_RESULTS。
- **燈號只看「答案真的引用到」的證據**：
  - 沒引用就不能綠燈；
  - 只引用低等級證據也不能綠燈；
  - 不再用模型自己報的燈號補分數；
  - 分數對應只能降燈，不能升燈。
- **claim_verify 放進正式流程**：
  - 每個主張都通過才能綠燈；
  - 驗證器出錯也不能綠燈（fail closed）；
  - 沒來源的替代方案不顯示。
- **每次查詢寫 append-only 稽核紀錄**：
  - 有模型、prompt 版本、token、延遲、費用估計、拒答原因、引用的 chunk、最後燈號；
  - **不存病歷文字**，病人只用 HMAC 參照；
  - 有測試確認合成的病歷標記字串不會出現在稽核檔裡。
- **Track 1 E 組基準評估**：
  - 12 題合成題目，明確標示「不是臨床驗證」；
  - 結果每次跑都一模一樣。
  - 目前基準：燈號準確率 1.0、拒答準確率 1.0、引用支持率 0.875。
- **llmebm 的查詢端點加上金鑰**：MedPilot query、source-details、search、user-state 更新都要 X-API-Key，沒設就拒絕。

## 4. 上線前一定要知道的事（部署影響）

1. **ASR、Rootmedicals（ebm-rag、llmxx-server、llmebm）現在沒設金鑰就拒絕所有請求。**
   - 要設的金鑰：`LAVASR_API_TOKEN`、`EBM_RAG_API_KEY`、`LLMXX_SERVER_API_KEY`、`LLMEBM_API_KEY`，Rootmedicals 的金鑰最少 24 字元。
   - 開發時可以用 `LAVASR_AUTH_DISABLED=1`，或 `ROOTMEDICALS_AUTH_DEV_BYPASS=1` 加上 `ROOTMEDICALS_ENV=dev`。
2. **Rootmedicals VM 只綁 127.0.0.1。** 醫師端 thin client（`default_config.vm.json` 現在連 http 公網 IP:8000）要改成連 https 反向代理的網址。
3. **Roothinks**：
   - 網址帶 token 預設不能用了；要用的話設 `API_QUERY_TOKEN_ALLOWED=1`。
   - 正式環境沒設真的 SECRET_KEY / FERNET_KEY 會拒絕啟動。
4. **ASR**：
   - 正式環境請用 gunicorn（`wsgi.py` + `gunicorn.conf.py`）。
   - 新增套件 `gunicorn==23.0.0`。
5. **DTM**：
   - 要用跳過權限、自訂執行程式、非白名單 API 主機，都要明確設環境變數或設定檔才行（見 DTM 的 SECURITY.md「Hardened Defaults」）。
   - confirmSuite 會要人確認。

## 5. 需要你決定的事

**Roothinks**
1. `docker-compose.override.yml` 會讓單純的 `docker compose up` 進入 dev 模式並關掉驗證。如果公開 VM 是這樣啟動的，就等於沒有驗證。這次沒動它，要你決定。
2. 取消如果發生在 provider 已回傳之後，仍記為「取消」，token 照記。
3. prereg 的 K4 門檻 0.05 是我暫定的。prereg 還少兩個指標（Incorrect-Hypothesis Contamination、Specialization Retention）。

**DTM**
4. 一次性確認碼存在使用者家目錄的檔案裡，同一個 OS 使用者下、能跑 shell 的 agent 讀得到。真正強的保護要靠 MCP elicitation。
5. 會產生未追蹤檔案的測試套件，每次都要重新確認。
6. USD 預算在沒有價格資料時，第一次呼叫後就會停。
7. Track 1 的 Delayed 交付在 DTM 沒做；Jules 進行中的 HTTP 請求無法中途取消。

**ASR**
8. norm_v2 的切字規則：
   - 日文句子裡有假名時，漢字算日文；
   - 韓文按音節切；
   - 數字算拉丁詞。
   評分 CLI 預設仍是 norm_v1。

**Rootmedicals（臨床行為，最重要）**
9. 綠燈變得嚴很多：
   - 要引用高等級證據；
   - 每個主張都要通過驗證；
   - 模型的「黃燈 + 分數 ≥90」不再升成綠燈。
10. 正式環境沒設 claim_verify 的 LAVA 連線就不會出現綠燈。每次有評論的查詢會多一次 LLM 呼叫（多一筆費用）。
11. 證據不足顯示「黃燈 + evidence_basis 警告」，不是灰燈，因為客戶端的灰燈代表「處理中」。
12. llmebm 的 GET user-state 和主題閱讀端點仍是公開的，只有四個會花錢或改資料的端點要金鑰。

## 6. 最後一次累積重審（四個 repo 都在最終版本重跑）

最終結果見 `PHASE_RESULTS.md` 最後一節「最終累積重審」。

## 7. 沒做到或沒驗證的

- **Roothinks**：這台機器下載不到 torch（pytorch 下載站被擋），所以有 51 個需要 torch 的測試跳過。GitHub CI 有裝完整依賴。
- **ASR**：Docker 映像、GPU、GKE 部署都沒有在真機上建或跑過；只跑了單元測試。
- **Rootmedicals 舊問題**（不是這次造成的）：
  - `state_db.save_retrieval_log` 仍存原始病歷摘要；`/retrieval/{id}` 會回傳它（在金鑰後面）。
  - llmxx-server 的 `evidence_backed` 在正式環境永遠是 false。
  - 部分 LLM 呼叫還沒算進稽核的 token 和費用。
  - port 33301/33300 仍綁所有網卡；沒用到的 `ebm-rag/lava/llm_routes.py` 有開放的路由；瀏覽器端金鑰存在 sessionStorage。
- **所有實驗數字**（Roothinks 的 PTSC 框架、Rootmedicals 的 E 組基準）都是假 provider 或合成資料，不代表真實效果或臨床效果。

## 8. 你怎麼 audit

- **每個 repo**：在 GitHub 比較 `claude/commercial-grade-20261211` 和上面表格的「起點」。每個 commit 都對應一個驗收條件編號（R0-x、D2-x、A3-x、M4-x）。
- **重跑測試的指令在 `HANDOFF.md` 第 3 節。**
- **建議看的順序**：
  1. Rootmedicals 的 `f53cd03`（燈號規則）；
  2. Rootmedicals 的 `739d1a4` 和 `38be139`（稽核不含病歷）；
  3. DTM 的 `d6d3b31`（人工確認）；
  4. Roothinks 的 `574f80a` 和 `4cc6365`（用量帳本）。
