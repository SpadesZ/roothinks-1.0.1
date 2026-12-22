# 四個系統「商用等級」分 phase 優化：總報告

> 文件權威：**輔助**（作者報告；說法以獨立審查與 CI 紀錄核對為準）。與規格衝突時以 `docs/SAI.md` 為準；目前狀態看 `PROJECT_STATE.md`。（2026-12-12 標註）

日期：2026-12-11
狀態：**全部 phase 自審通過，等你 audit。沒有合併任何東西。**

這份報告在四個 repo 的同名分支 `commercial-grade-20261211`（寫這句時分支名稱是 `claude/commercial-grade-20261211`；2026-12-19 改名，OD-18）都有一份，內容相同，路徑是 `docs/commercial-grade/REPORT.md`。
同一個資料夾還有：
- `ACCEPTANCE_CRITERIA.md`：每個 phase 事先訂好的驗收條件。
- `PHASE_RESULTS.md`：每個 phase 的自審紀錄。
- `HANDOFF.md`：給下一個接手的人（或 AI）的交接說明。

範圍：只做「商用等級的品質」。商業授權（例如 NLLB 權重是 CC-BY-NC）不在這次範圍。

---

## 1. 一眼看完

| 系統 | Repo | 起點 | 提交數 | 測試（前 → 後） | GitHub CI（最新） |
|---|---|---|---|---|---|
| Roothinks | SpadesZ/roothinks-1.0.1 | codex/integration-hotfix-r7-20261102 @ a0f0c32 | 9 + 文件；Round 2 再 9 + 文件；Round 2 審查後修正再 6 + 文件 | 沒有 CI → 1969 passed, 51 skipped（b0e68bc）→ Round 2：2113 passed, 51 skipped（74d15e0，本機與 CI 相同）→ 審查後修正：2157 passed, 51 skipped（本機） | 74d15e0：run 48792148018 成功（security-regressions、unit 2113 passed／51 skipped、dependency-audit 三個 job 都成功）。審查後修正（`83914fb`）已推送，run 48801283055 成功（unit 2157 passed／51 skipped）。Round 3（第二輪審查 L1–L5 與前端／UX）已推送，`f55fc73` 的 run 48957805340 成功；Round 3 審查 a 之後的 Fix 4 見第 6 節與 `PROJECT_STATE.md` |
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
  - 用範本（預設）的 SECRET_KEY 會拒絕啟動。**Round 2 更正**：Round 1 這條只在「非開發模式」成立；
    `FLASK_ENV=development`／`FLASK_DEBUG=1` 會跳過，而 `docker compose up` 自動載入的 override 檔正是開發模式（F2）。
    Round 2（R2-4）起所有模式都檢查，見下方「Roothinks Round 2」。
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

> **Round 2 更正（2026-12-11，獨立審查後）**：下面四條是 Round 1 的原始說法，獨立審查發現其中幾條說過頭
> （審查 §7 第 1–5 點）。每條後面標了 Round 1 實際狀況與 Round 2 的修正；細節見「Roothinks Round 2」。
> Round 1「R1-1～R1-7 全部達成」不成立：R1-3 未達成（F1），R1-1、R1-4 只部分達成，G4（CI 綠燈）未經驗證。

- **LLM 用量帳本**：每一次 provider attempt 記一筆，包含失敗、取消、重試、延遲、實驗編號和組別。
  這是「取消一次省多少錢」能算得準的前提。
  - Round 1 實際：dispatcher 路徑成立，但 Gemini SDK 內建重試、逾時後殘留的執行緒、`/llm` 連線測試、
    OpenRouter `generate_content` 都沒記（F1、F8）。
  - Round 2：關掉 SDK 內建重試（R2-1）；連線測試與 `generate_content` 改為落帳（R2-2）；每條 provider 路徑都有
    「503 時實際送出次數 == 帳本列數」的測試。
- **只留一層重試**：
  - Round 1 實際：dispatcher × adapter 與 OpenAI SDK 層已修，但 Gemini SDK 預設 Retry（deadline 600 秒）還在，
    一次 503 實測變成 13–17 次送出（F1）；翻譯器失敗時換三個 task_id 再打，加上被放棄的執行緒（F4）。
  - Round 2：Gemini 傳 `request_options={"retry": None, "timeout": ...}`（R2-1）；翻譯器一個請求只走一條 provider 鏈，
    逾時會取消進行中的請求（R2-2）。重試現在只在 adapter 一層。
- **取消訊號一路傳下去**：
  - Round 1 實際：bus／dispatcher 會傳，但 Study 的呼叫端從來沒有給 cancel_event，所以 Study 停不下來（F5）。
  - Round 2（R2-5）：新增 `POST /api/study/cancel`；tutor（自由提問、選段解釋）與比較矩陣都把取消一路傳到 provider 呼叫；
    矩陣總逾時也會取消背景請求。聊天畫面有「停止」按鈕；（Round 2 當時矩陣只在離開頁面時取消。Round 3 已加上可見的「停止比較」按鈕，e2e `test_study_compare_stop_reaches_the_real_backend` 驗證會取消後端。）
- **外部文字包成「不可信資料」區塊**：
  - Round 1 實際：Study 與 Manuscript 有包；文獻搜尋結果、翻譯器、task_4cv、Flow B reflow 沒包；
    中和只認 ASCII 形式的分隔字串（F3、F10）。
  - Round 2（R2-3）：上述全部包起來；圖片 prompt 帶 IMAGE_DATA_RULE；中和改用「骨架」比對，擋全形、零寬與
    表上列出的西里爾字母同形字；新增清單測試。
  - Round 2 更正（審查 L1、L4）：上一行原本寫「擋西里爾字母等同形字」，說得比程式強 —— 希臘大寫 Ν Ε、˱、ɗ、ʋ、ɾ、≺
    拼成的結尾標記都穿得過。審查後改成兩層：同形字表（casefold 前也查，補上希臘／西里爾大寫、IPA、Lisu、Cherokee 等）
    ＋不靠表的「形狀」比對：`</` 型開頭（角括號類、斜線類用 Unicode 名稱判定）後面接著 untrusted_data 形狀、而且
    裡面有任何非 ASCII、非中日韓的字元，就一律中和。限制：沒有斜線的「開頭」標記只走同形字表。清單測試原本只看
    檔案，同一個檔案裡新增的未包裝呼叫抓不到；現在以「檔案::函式」加呼叫次數為單位。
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
  - Round 2 更正：Round 1 的框架沒有接 R1-1 帳本、也沒有真實 provider（F6）；prereg 少兩個指標。Round 2（R2-6）補上，
    見下方。到目前為止**沒有**跑過任何真實 provider 的 run。

### Roothinks Round 2（獨立審查後的修正，2026-12-11）

審查報告列了 F1–F12（F1、F2 為 High；F3–F6 為 Medium；F7–F12 為 Low）。Round 2 的驗收條件是 G6–G11、R2-1～R2-7。
每個修正都有回歸測試，並先證明在 Round 1 最終版 `b0e68bc` 上會因為錯誤行為而失敗（失敗訊息寫在各 commit 訊息裡）。
另外更正 PHASE_RESULTS 的 Roothinks Phase 0「自審通過」：R0-2 明確包含「正式環境 debug 模式」，Round 1 把
override／開發模式問題列成「待使用者決定」，應該記為**未達成**，不是通過（審查 §7 第 8 點）。依規定 PHASE_RESULTS 不改，更正寫在這裡。

| 發現 | 嚴重度 | Round 2 狀態 | 做了什麼 | 回歸測試 |
|---|---|---|---|---|
| F1 Gemini SDK 內建重試沒關、沒記帳 | High | 已修（R2-1） | `llm_google.py` 傳 `request_options={"retry": None, "timeout": ...}` | `test/unit/test_provider_503_ledger.py`（每條 provider 路徑的 503 測試） |
| F2 開發模式跳過正式環境保護；`docker compose up` 自動進開發模式 | High | 已修（R2-4、G8） | 所有模式都要真的 SECRET_KEY／FERNET_KEY，拒絕範本值；開發模式預設 `AUTH_MODE=session`；override 檔改名為 `docker-compose.dev.yml`；`docker-compose.yml` 單獨就是正式設定（production、session 登入寫死、.env 改不掉）；`main.py` 預設綁 127.0.0.1；preflight 擋自動載入的 override 檔 | `test_dev_mode_protections.py`、`test_deploy_entries_safe.py`（掃全部部署入口，含真的 `docker compose config`） |
| F3 文獻搜尋、翻譯器、task_4cv、Flow B 沒包成不可信資料 | Medium | 已修（R2-3） | 見上 | `test_untrusted_prompt_inventory.py` |
| F4 翻譯器重試疊加、放棄的執行緒繼續打 | Medium | 已修（R2-2） | 一個請求一條 provider 鏈；逾時取消；失敗不逐塊再打雲端 | `test_translator_single_request_chain.py` |
| F5 Study 停不下來 | Medium | 已修（R2-5） | 見上。（歷史：Round 2 時矩陣沒有可見的停止按鈕；Round 3 已加上「停止比較」，會取消後端，e2e `test_e2e_flows.py::test_study_compare_stop_reaches_the_real_backend`；2026-12-12 Fix 6 依審查 c L7 更正本列） | `test_study_cancel_e2e.py`（真的 OpenAI adapter＋假的 httpx transport） |
| F6 PTSC 框架沒接帳本、沒有真實 provider | Medium | 已修（R2-6；真實 provider 模式在審查 M1 後才真的能綁定），有一項限制 | 每次呼叫在 `llm_usage.experiment_context(run_id, trial_id, group)` 內進行並落帳；`app/llm_service/ptsc_bridge.py`（UsageLedger、DispatcherProvider）；CLI `--provider llm --confirm-real-provider`（不在 CI 跑）；prereg-v0.2 加入 Incorrect-Hypothesis Contamination 與 Specialization Retention。E 組「等資源」仍是等呼叫次數（第 5 節） | `test_ptsc_ledger_and_deferral.py` |
| F7 跳過原因寫錯 | Low | 已修（文件） | 第 7 節、HANDOFF §3 更正 | — |
| F8 `/llm` 連線測試沒記帳 | Low | 已修（R2-2） | 連線測試經 bus、在 `ledger_direct_call` 內進行 | `test_llm_direct_calls_ledger.py` |
| F9 `google-generativeai==0.8.6` 已停止支援 | Low | 延後（第 5 節） | 只記錄，沒有換 SDK | — |
| F10 中和只認 ASCII | Low | 已修（R2-3；審查 L1 指出表不夠，已補「形狀」比對） | 骨架比對＋同形字表＋結尾標記形狀比對 | `test_untrusted_prompt_inventory.py`、`test_untrusted_homoglyph_property.py` |
| F11 CSRF 失敗導向 `request.referrer` | Low | 已修（R2-7） | 只接受同主機的 Referer，路徑再過 `safe_next_url` | `test_csrf_redirect.py` |
| F12 超額訊號被丟掉 | Low | 已修 | 因上限／冷卻被擋的訊號改為延後（`signal_deferred`），狀態前進後交還呼叫端（`signal_carried`、`take_carried()`），harness 重新檢查後重送 | `test_ptsc_ledger_and_deferral.py`、`test_orchestration_track1.py` |
| G10 CI | — | 已做 | unit job 本來就收 `tests` 與 `test/unit` 整個目錄；新增 `dependency-audit` job（pip-audit，只報告） | `test_ci_workflow.py` |

**Round 2 獨立審查（第 1 輪，89 分）之後的修正**（審查以 `74d15e0` 為準；先紅後綠的失敗訊息寫在各 commit 訊息裡）：

| 發現 | 嚴重度 | 狀態 | 做了什麼 | 回歸測試 |
|---|---|---|---|---|
| M1 PTSC 真實 provider 模式照文件跑不起來，而且靜默失敗 | Medium | 已修 | `ptsc_t1` 加進 `init_db()` 的白名單（以前每次啟動被 `DELETE ... NOT IN` 清掉）與 `/llm` 清單；`/binding/update`、`/binding/lock`、`/binding/unlock` 改到 0 列時回 404；CLI 在每個 trial 都 provider_failed 時結束碼 3 | `test_ptsc_real_mode_bindable.py`（照文件綁定後經真的 dispatcher 跑完；provider 只在 LlmBus 換成假的） |
| L1 同形字表漏掉希臘大寫、IPA 等 | Low | 已修（有一項限制） | 見第 3 節「外部文字」；開頭標記只走同形字表 | `test_untrusted_homoglyph_property.py`（審查列的 6 個例子＋固定 seed 的性質測試：3200 個隨機替換的結尾標記、1200 段多語內文不被改動） |
| L2 `verify_fresh_bootstrap.py` 照文件跑四項全 FAIL | Low | 已修 | 環境沒設金鑰時，自己產生一組只給這次執行用的隨機金鑰；其他會呼叫 `create_app()` 的腳本在檔頭註明要用與目標環境相同的金鑰 | `test_verify_fresh_bootstrap_keys.py`（含在拋棄式 git worktree 上照文件指令實跑） |
| L3 「沒有推送、沒有 CI 紀錄」過時 | Low | 已修（文件） | 第 1、6 節改成實際的 CI 紀錄 | — |
| L4 prompt 清單只到檔案層級 | Low | 已修 | AST 掃描，以「檔案::函式」與呼叫次數登記 33 個呼叫點；改名匯入或把送出函式當值傳遞的檔案要另外登記 | `test_untrusted_prompt_inventory.py` |
| L5 有已知漏洞的間接相依 | Low | 已修（三個套件）；F9 仍延後 | dnspython 2.9.2、filelock 4.3.0、pyasn1 0.6.5；pip-audit 對新 lock：沒有已知漏洞 | `test_py312_lock.py::test_lock_has_no_known_advisory_versions_of_audited_packages` |

有兩個舊測試鎖住了審查點名的錯誤行為，Round 2 改了它們並在 commit 說明原因：
`test_input_safety.py` 的範本 SECRET_KEY 測試（原本斷言開發模式可豁免，F2），以及
`test_orchestration_track1.py` 的上限／冷卻測試（原本斷言 `signal_dropped`，F12）。
沒有刪除、跳過或放寬其他測試。審查後的修正只改了一個舊測試的假 DB：`test_llm_binding_guard.py` 補上
`execute_update`（路由改用它取得影響列數），斷言沒有改。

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
3. **Roothinks**（Round 2 更新）：
   - 網址帶 token 預設不能用了；要用的話設 `API_QUERY_TOKEN_ALLOWED=1`。
   - **所有模式**（含開發模式）沒設 SECRET_KEY／FERNET_KEY、或用範本值，都會拒絕啟動。Round 1 寫「正式環境」，
     實際上開發模式會跳過（F2）；Round 2 起沒有例外。只有 pytest 的 `test_config={"TESTING": True}` 會拿到隨機金鑰。
   - 開發模式預設 `AUTH_MODE=session`（要登入），不再是免登入。
   - `docker-compose.override.yml` 已改名為 `docker-compose.dev.yml`，要用 `-f` 明確指定。單純的 `docker compose up`
     現在是正式設定：production、session 登入、只綁 127.0.0.1，`.env` 改不掉這三項；`.env` 沒有 SECRET_KEY／FERNET_KEY 時
     compose 直接報錯。`deploy_preflight.py` 看到根目錄有 `docker-compose.override.yml` 會失敗。
   - **正式站 VM 要搬遷**：VM 上有一份本機修改過的 `docker-compose.override.yml`（正式站專用的 CORS 等設定）。
     更新前要把裡面的設定搬進 `.env` 或 `docker-compose.prod.yml`，再刪掉 override 檔。步驟見 `HANDOFF.md` §5。
   - `main.py` 直接執行時預設綁 127.0.0.1（`FLASK_HOST` 可改）。
   - （審查後修正）`/api/llm/binding/update`、`/binding/lock`、`/binding/unlock` 對不存在的 task_id 回 404（以前回成功）。
     `/llm` 清單最後多一個實驗用的 `ptsc_t1`。runtime lock 升級 dnspython、filelock、pyasn1，更新時要重建映像。
     `scripts/verify_fresh_bootstrap.py` 不必先設金鑰；其他會開 app 的腳本（claim_projects、export_references 等）
     要先 export 與目標環境相同的 SECRET_KEY／FERNET_KEY（這些腳本不讀 .env）。
4. **ASR**：
   - 正式環境請用 gunicorn（`wsgi.py` + `gunicorn.conf.py`）。
   - 新增套件 `gunicorn==23.0.0`。
5. **DTM**：
   - 要用跳過權限、自訂執行程式、非白名單 API 主機，都要明確設環境變數或設定檔才行（見 DTM 的 SECURITY.md「Hardened Defaults」）。
   - confirmSuite 會要人確認。

## 5. 需要你決定的事

**Roothinks**
1. （Round 2 已處理）`docker-compose.override.yml` 讓 `docker compose up` 進入 dev 模式並關掉驗證。Round 1 沒動它；
   依審查 F2（High）與 R2-4，Round 2 已改名為 `docker-compose.dev.yml` 並讓單純的 `up` 是安全的正式設定。
   你要決定的是正式站 VM 什麼時候照 `HANDOFF.md` §5 搬遷。
2. 取消如果發生在 provider 已回傳之後，仍記為「取消」，token 照記。
3. prereg 的 K4 門檻 0.05 是我暫定的。（Round 2：兩個缺的指標已補進 prereg-v0.2；樣本數／檢定力規則仍沒有。）

**Roothinks Round 2 延後的項目（只有 Low 或 Medium 修正裡的剩餘限制；附理由）**
- F9（Low）：`google-generativeai==0.8.6` 已停止支援，import 時印 FutureWarning。換成 `google-genai` 要改 adapter、
  重做串流／grounding／取消路徑並重新驗證，超出這輪範圍。風險：之後不會再有安全修補。
- F5 的剩餘限制：（歷史：Round 2 時比較矩陣沒有可見的「停止」按鈕；Round 3 已加上「停止比較」。）取消登錄表在每個 process 內，
  Dockerfile 預設 1 個 gunicorn worker；開多個 worker 時，取消請求可能送到另一個 worker 而無效。
  測試在 threading 模式下跑，eventlet worker 沒有實測。
- F6 的剩餘限制：E 組的「等資源」仍是「等呼叫次數」，不是等 token（模擬中 E 平均 4370 token、B+ 3473）。
  等預算比較靠每 trial 同一個 `--budget-tokens` 上限；prereg 寫明 `tokens_mean` 必須和品質一起報告。
  fixture-v1 沒有獨立的錯誤假說標註，所以 Incorrect-Hypothesis Contamination 的 `final_rate` 與偽反例採納率重疊，
  需要 fixture-v2。
- pip-audit（G10 新增的報告）：Round 2 時 `requirements-py312.lock` 有 3 個間接相依有已知弱點（dnspython 2.9.0、
  filelock 4.2.1、pyasn1 0.6.4，共 35 筆 advisory）。審查後（L5）已升到 2.9.2、4.3.0、0.6.5，pip-audit 對新 lock 回報
  沒有已知漏洞（torch／torchvision 是 URL 需求，pip-audit 跳過）。剩下的風險：這台機器連不到 torch 的下載主機，
  所以 lock 是直接改這三筆的版本與 PyPI 官方 hash，沒有整份重跑 uv；Docker 映像也沒有重建。三個套件在 venv 裡已換成新版、
  全部測試通過，但 torch 相關程式碼沒有和新版一起實跑。

**Roothinks Round 2 不在範圍內（G11）**
真實 provider 的實驗 run、真實多語音訊金標集、臨床或專家評估、GPU 量測、負載與長時間測試、備份與還原演練、
完整的使用者帳號／SSO／RBAC。這輪只做了框架與程序：PTSC 真實 provider 模式與帳本（沒有實際跑）、prereg 程序。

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

**Roothinks 補充（Round 2）**：
- Round 2 曾寫「commit 只在本機、沒有推送、沒有 CI 紀錄」，這已經過時（審查 L3）。`74d15e0` 已在 GitHub 上，
  CI run 48792148018 成功：security-regressions 成功、unit 成功（2113 passed、51 skipped，和本機相同）、
  dependency-audit 成功（只報告；當時報出 3 個套件 35 筆 advisory，審查後已升級，見第 5 節）。
  `b0e68bc` 的 run 48775304302 也成功。
- PHASE_RESULTS 裡 Round 1 的 run ID 48743418262（`55c8908`）與 48750191748（`7bed9f3`）用 `gh run list` 查過，結論都是 success。
- 審查後修正（`83914fb`）已推送：CI run 48801283055 成功（security-regressions、unit 2157 passed／51 skipped、dependency-audit 都成功）。上面這句「只在本機」是第二輪審查 L4 指出的過時說法，已改正。
- （更正）Round 3 的 commit（第二輪審查 L1–L5、前端與 UX）已推送：`f55fc73` 的 CI run 48957805340 成功。
  這份報告沒有另外的「Roothinks Round 3」一節；Round 3 之後的狀態、Round 3 審查 a 的修正（Fix 4）、測試數字與 CI 紀錄，一律以 `PROJECT_STATE.md` 為準。
- （2026-12-12，Fix 5）Round 3 審查 b（79 分）與 SAI 審查 r2（83 分）[reported：專案外報告第 1 行] 之後，Fix 5 修了審查 b 的六個 Medium（轉正後沒有立方體是死路、解析卡住與上傳不查內容、匯入引用的原始錯誤、`progress_summary` 對沒有專案的帳號列出全站研究代碼、載入後畫面的無障礙問題、手機寬度文獻庫）與大部分 Low，CI 的 axe 改成也掃載入後的畫面並含 WCAG 2.2 AA；SAI 文件把「啟用後對齊有效 SAI」登錄為提議 PA-06、記入 Owner 決策 OD-15、寫明 v1.1.1／v1.1.2 核准的實際依據。最後 HEAD 與 CI：最後一個改程式或 SAI 的 commit `388badf`，CI run 48984877688 五個 job 都是 success。逐項對照、沒做的項目與理由在 `PROJECT_STATE.md` §7、§10。
- （2026-12-12，Fix 6）Round 3 審查 c（86 分）與 SAI 審查 r3（90 分）[reported：專案外報告第 1 行] 之後，Fix 6 修了審查 c 的兩個 Medium（Study「文獻選取」側欄的無障礙問題、剛上傳未解析的 PDF 被說成「全文／處理中」）與 L2～L8（L1「PAQ 生成不能取消」留在待辦），SAI 審查 r3 的 M1（規格 §16 不再抄動態狀態）與 L1～L5；依 Owner 決策 OD-16（「改成95分」）把通過門檻提高到 >95，寫成提議 PA-07（只加嚴）。最後 HEAD 與 CI：最後一個改程式或 SAI 的 commit `2b9832a`，CI run 48995337119 五個 job 都是 success。逐項對照與沒做的項目在 `PROJECT_STATE.md` §7、§10。
- （2026-12-12，Fix 7）Round 3 審查 d（80 分，0/1/3/12）與 SAI 審查 r4（96 分，0/0/0/6）[reported：專案外報告的分數表] 之後，Fix 7 修了審查 d 的 High（寫論文卡片按鈕鍵盤到不了、匯出 Word 默默用舊全文：按鈕一直顯示、加「放進全文」、全文較舊時匯出前提醒、只用鍵盤寫→存→放進全文→匯出並檢查 docx 內容的 e2e）、三個 Medium（匯入 AI 草稿會清掉沒存的章節文字；沒設定模型時顯示內部代碼 `LLM_NOT_BOUND`；文獻步驟 4 在 390 px 要左右捲動）與 L1～L6、L11、L12（L4 只做 SRI、L6 只做測試），SAI 審查 r4 的 L1～L6。L7～L10、`'unsafe-inline'` 與 `llm_match.db` 留在待辦，理由在 `PROJECT_STATE.md` §6、§10。H1 的修正在 Chrome 上先造成往回的鍵盤陷阱，CI 抓到後修好。最後一個改程式或 SAI 的 commit `ae4b6a6`，CI run 49010248870 五個 job 都是 success。逐項對照在 `PROJECT_STATE.md` §7。
- （2026-12-19，Fix 8）Round 3 審查 e（85 分，0/0/4/8）與 SAI 審查 r5（80 分，0/1/1/3）[reported：專案外報告第 1 行] 之後，Fix 8 修了審查 e 的四個 Medium：空的研究構想不能再轉正（前後端都擋，確認框列出缺什麼）、「寫論文 · 完成」只在每章回報 100% 時出現、註冊開關（正式 compose 預設邀請制、訊息不再透露 Email 是否已註冊）、2026-12-14 歷史改寫後的 SHA 對照（`docs/commercial-grade/SHA_MAP_2026-12-14.md`）；以及 L1（截圖腳本的寫作情境；CI 截圖改 `--strict`）、L2（放進全文後沒存就離開會先問）、L4、L8（手機寬度 Study 工具列與首頁分頁）、L6（帳號頁錯誤在欄位旁、用詞）。SAI 審查 r5 的 H1、M1、L1～L3 一起處理（v1.2.0 提議修訂 5：勘誤＋PA-08「推上 GitHub 的內容不得有 AI 署名」，OD-17、OD-18 記入）。L3、L5、L7 與每人 AI 額度留在待辦，理由在 `PROJECT_STATE.md` §6、§10。SAI 文字最後一個 commit `b646166`（CI run 50497559082 全綠）；之後 Chrome 上一個新 e2e 測試偶發失敗（run 50499709087），測試改成等確認框淡入結束，最後一個改程式或 SAI 的 commit `c6f3b77`，CI run 50500713991 五個 job 都是 success（unit 2294 passed／51 skipped、e2e Chrome 85 passed、UX 截圖 87 張 0 失敗）。本機（WebKitGTK）unit 2295 passed／50 skipped、e2e 85 passed、`test/js` 全過。逐項對照在 `PROJECT_STATE.md` §7。
- （2026-12-22，Fix 9）Owner 選擇繼續修（OD-19）後，處理 Round 3 審查 f（80 分，0/1/2/6）與 SAI 審查 r6（95 分，0/0/1/5）[reported：專案外報告第 1 行]：PAQ 手寫分類軸有白話的「儲存分類軸」（只存檔、不跑模型）、「未儲存」狀態與離開提醒，「AI 依我的修改優化」改回真的 AI 補強並先預覽（H1，`d006bd6`）；`/setup` 不再把遮罩過的 API key 存回去或送去 provider（M1，`0b5abea`）；`flask create-user EMAIL --admin` 建立帳號與第一個管理者，README／HANDOFF 寫第一次部署步驟（M2，`27f45c8`）；L1～L3 各一部分（`b33707b`）；SAI 文件修訂 6（PA-08 檢查的例外、OD-19、§16、§17.1，`6954d6e`）。最後一個改程式或 SAI 的 commit `6954d6e`，CI run 50989405259 五個 job 都是 success（unit 2309 passed／51 skipped、e2e Chrome 89 passed、UX 截圖 91 張 0 失敗）；dependency-audit（只報告）新找到 `pillow 13.0.0`、`transformers 5.10.4` 兩個 advisory，相依沒改，待辦在 `PROJECT_STATE.md` §6、§10。本機（WebKitGTK）unit 2310 passed／50 skipped、e2e 89 passed、`test/js` 全過。逐項對照在 `PROJECT_STATE.md` §7。
- （2026-12-22，證據檢查）依 Owner 的證據規則，Fix 9 每個修正的來源與論證寫在 `docs/commercial-grade/EVIDENCE.md`（14 個發現都有至少 2 個獨立來源，資安的 M1 有 5 個、M2 有 6 個；沒有修正因為沒來源而還原）。照來源調整：PAQ 離開提醒只在有未儲存時掛上；「儲存分類軸」改用 `addEventListener`；另有可讀性小修。第 7 輪（reported）：程式審查 g 78、SAI 稽核 r7 96、r8 97；程式審查連續兩輪沒有進步（85→80→78），依 OD-16 暫停等 Owner。最後一個改程式的 commit `ef498b8`，CI run 51054637944 五個 job 都是 success。
## 7. 沒做到或沒驗證的

- **Roothinks**：
  - 跳過的 51 個測試（Round 1 寫成「需要 torch」，這是錯的，F7）：沒有一個需要 torch。來源是
    NLTK 詞性／VerbNet（34）與 WordNet（13）語料沒裝、只在 Windows 才有的路徑（2）、沒有正式資料庫（1）、shallow clone（1）。
    在 `b0e68bc` 上也是同樣 51 個。CI 裝了完整依賴也還會跳過大約 47 個，除非另外下載 NLTK 語料。
  - 這台機器下載不到 torch（pytorch 下載站被擋），venv 用的是 lock 減掉 torch；torch 相關程式碼沒有在這裡實跑。
  - F9：`google-generativeai==0.8.6` 已停止支援（end-of-support），import 時印 FutureWarning（`llm_google.py`）。
    對「商用等級」來說這是風險；換 SDK 延後（第 5 節）。
  - PTSC：真實 provider 模式已寫好並用假的 dispatch／假的 LlmBus 測過，**沒有**用真實模型跑過。
    Round 2 原本照文件（`--task-id ptsc_t1`）根本綁不上模型，每個 trial 都失敗而 CLI 仍回 0（審查 M1）；已修。
  - 不可信資料中和：沒有斜線的「開頭」標記只靠同形字表，表外的同形字拼出的開頭標記不保證被中和（它不能關閉資料區塊）。
    這台機器拿不到 Unicode 的 confusables.txt，同形字表是手列的；結尾標記由「形狀」比對兜底，不靠表。
  - `validation/python312/requirements.lock`（舊的驗證快照，CI 與 Dockerfile 不用它）沒有跟著升級。
- **ASR**：Docker 映像、GPU、GKE 部署都沒有在真機上建或跑過；只跑了單元測試。
- **Rootmedicals 舊問題**（不是這次造成的）：
  - `state_db.save_retrieval_log` 仍存原始病歷摘要；`/retrieval/{id}` 會回傳它（在金鑰後面）。
  - llmxx-server 的 `evidence_backed` 在正式環境永遠是 false。
  - 部分 LLM 呼叫還沒算進稽核的 token 和費用。
  - port 33301/33300 仍綁所有網卡；沒用到的 `ebm-rag/lava/llm_routes.py` 有開放的路由；瀏覽器端金鑰存在 sessionStorage。
- **所有實驗數字**（Roothinks 的 PTSC 框架、Rootmedicals 的 E 組基準）都是假 provider 或合成資料，不代表真實效果或臨床效果。

## 8. 你怎麼 audit

- **每個 repo**：在 GitHub 比較 `commercial-grade-20261211`（2026-12-19 前叫 `claude/commercial-grade-20261211`；上面表格的 SHA 是 2026-12-14 歷史改寫前的，Roothinks 的對照見 `SHA_MAP_2026-12-14.md`）和上面表格的「起點」。每個 commit 都對應一個驗收條件編號（R0-x、D2-x、A3-x、M4-x）。
- **重跑測試的指令在 `HANDOFF.md` 第 3 節。**
- **建議看的順序**：
  1. Rootmedicals 的 `f53cd03`（燈號規則）；
  2. Rootmedicals 的 `739d1a4` 和 `38be139`（稽核不含病歷）；
  3. DTM 的 `d6d3b31`（人工確認）；
  4. Roothinks 的 `574f80a` 和 `4cc6365`（用量帳本）。
  5. Roothinks Round 2（比較 `b0e68bc` 與分支最新；commit 訊息裡有先紅後綠的失敗訊息）：
     `f78809f` R2-1 Gemini 重試、`c0d09ee` 與 `41a275a` R2-2、`5646d8a` R2-3、`b613055` R2-4（部署）、
     `cd01162` F11、`e39f0ed` R2-5（Study 取消）、`a4c2e7a` R2-6／F12（PTSC）、`9da7af3` G10（CI pip-audit）。
  6. Roothinks Round 2 審查後修正（比較 `74d15e0` 與分支最新）：`333b91b` M1（PTSC 可綁定）、`ad07ace` L1（同形字）、
     `b249726` L2（fresh bootstrap）、`d2c408c` L4（呼叫點清單）、`bb8612e` L5（依賴升級），以及文件 commit（L3 等）。
