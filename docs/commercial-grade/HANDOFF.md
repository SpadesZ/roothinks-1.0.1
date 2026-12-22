# Handoff：四個系統商用等級優化

> **Roothinks 接手先讀（2026-12-12 起）**：1）`docs/SAI.md`（有效規格；商用等級修訂 v1.2.0 是提議稿，未啟用）→
> 2）repo 根目錄 `PROJECT_STATE.md`（唯一動態進度入口：分支、SHA、CI、審查、待辦、寫入權、交接）→ 3）核對分支 SHA → 4）待決的 Owner 決策 → 5）程式與證據。
> 本檔是**輔助**文件（四系統共用的操作與重跑說明）；本檔的狀態與數字可能過時，以 PROJECT_STATE.md 為準。

更新：2026-12-11（2026-12-12 改本行：閱讀順序以上方的接手順序為準）。這份給下一個接手的人或 AI；照上面的順序讀完 SAI 與 PROJECT_STATE.md 之後，要看四系統的歷史細節再讀 `REPORT.md` 與本檔。

## 1. 現在的狀態

- Phase 0～4 全部自審通過，最終累積重審結果在 `PHASE_RESULTS.md` 最後一節（歷史；Round 2／3 的審查結果見各 repo 的 PROJECT_STATE 或報告，Roothinks 見 `PROJECT_STATE.md` §7）。
- 四個 repo 的工作都在分支 `commercial-grade-20261211`（2026-12-19 前叫 `claude/commercial-grade-20261211`；改名沿用 2026-12-14 改寫後的歷史，OD-17、OD-18），**都沒有合併**。
- 擁有者 rickiekuo 要先 audit。**不要合併、不要推到 main 或預設分支。**
- 沒有開 PR。要不要開 PR，或要不要合併，由擁有者決定。
- Roothinks：目前的輪次、最後一個改程式或 SAI 的 commit、CI 與下一步都只看 `PROJECT_STATE.md`（§2、§5、§7）；本檔不再寫會過時的輪次。通過門檻依 Owner 決策 OD-16 是連續兩位不同的全新審查者各自 >95 且無 Critical／High（程式審查與 SAI 稽核都一樣）。
  Fix 9（2026-12-22）處理了 Round 3 審查 f 與 SAI 審查 r6 的發現（逐項見 `PROJECT_STATE.md` §7）；最後一個改程式或 SAI 的 commit `6954d6e`，CI run 50989405259 五個 job 都是 success（dependency-audit 只報告，新找到兩個 advisory，見 `PROJECT_STATE.md` §6）。第一次部署怎麼建立管理者見下面 §4。
  證據檢查（2026-12-22）：Fix 9 每個修正的來源與論證在 `docs/commercial-grade/EVIDENCE.md`；程式審查循環依 OD-16 暫停（85→80→78），等 Owner 決定是否繼續（`PROJECT_STATE.md` §5、§8 第 19 項）。最後一個改程式的 commit `ef498b8`，CI run 51054637944 success。
  Fix 8（2026-12-19）處理了 Round 3 審查 e 與 SAI 審查 r5 的發現（逐項見 `PROJECT_STATE.md` §7）；最後一個改程式或 SAI 的 commit `c6f3b77`（SAI 文字最後改動 `b646166`），CI run 50500713991 五個 job 都是 success。2026-12-14 的歷史改寫讓文件裡較早的 SHA 都換了新的：對照表在 `SHA_MAP_2026-12-14.md`。
  Fix 7（2026-12-12；SHA 是改寫前的）處理了 Round 3 審查 d 與 SAI 審查 r4 的發現（逐項見 `PROJECT_STATE.md` §7）；最後一個改程式或 SAI 的 commit `ae4b6a6`，CI run 49010248870 五個 job 都是 success（Fix 6 是 `2b9832a`、run 48995337119）。本機沒有 Chrome，Chrome 只在 CI 的 e2e job 跑。本機跑瀏覽器測試的方法（WebKitGTK＋xvfb、CDN 被擋時的說明）見下面第 3 節與 `PROJECT_STATE.md` §13。

| 系統 | Repo | 比較的起點 | 分支最新 |
|---|---|---|---|
| Roothinks | SpadesZ/roothinks-1.0.1 | `codex/integration-hotfix-r7-20261102` (a0f0c32) | 以 `PROJECT_STATE.md` §2 為準 |
| Dev Triangle MCP | SpadesZ/dev-triangle-mcp | `main` (10368d6) | 見 git log |
| ASR | 已依 OD-11、OD-13 搬到 SpadesZ/asr-container-run（不再改 LAVA-Cowork/LAVASR） | `main` (ee94334) | 見該 repo |
| Rootmedicals | 已依 OD-13、OD-14 搬到 SpadesZ/rootmedicals-a（不再改 LAVA-Cowork/rootmedicals） | `main` (aa28f18) | 見該 repo |

參考：SpadesZ/rootmedicals-a 的 `fix/client-endpoint-and-stale-paths` 已移植到 Rootmedicals（M4-1），原分支沒有動。

## 2. 文件在哪裡

每個 repo 的 `docs/commercial-grade/`：
- `REPORT.md`：總報告：做了什麼、部署影響、要擁有者決定的事、沒驗證的。
- `ACCEPTANCE_CRITERIA.md`：驗收條件 G1–G5、Phase 0（R0/D0/A0/M0）、R1、D2、A3、M4。
- `PHASE_RESULTS.md`：每個 phase 的自審紀錄與測試數字。
- `HANDOFF.md`：本文件。

## 3. 怎麼重跑測試

**Roothinks**（Python 3.12，依賴在 `requirements*.lock`）：
```
python -m pytest tests test/unit -q -p no:cacheprovider --tb=short
```
會跳過 51 個（Round 2 更正，F7：不是因為 torch）。來源：NLTK 詞性／VerbNet（34）與 WordNet（13）語料沒裝、Windows 專用路徑（2）、
沒有正式資料庫（1）、shallow clone（1）。完整依賴的 CI 也還會跳過約 47 個，除非先下載 NLTK 語料。
建議的環境變數（CI 也是這樣設）：
```
PYTHONPATH=$PWD PYTHON_DOTENV_DISABLED=1 SOCKETIO_ASYNC_MODE=threading HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 EASYOCR_DOWNLOAD_ENABLED=0
```
Round 2 的回歸測試都在 `test/unit/`（CI 的 unit job 整個目錄都跑）。審查後修正的本機結果：2157 passed、51 skipped（歷史數字；最新的測試數與 CI run 看 `PROJECT_STATE.md`）。
瀏覽器 e2e（Round 3 起）在 `test/e2e/`：CI 的 `e2e` job 用 Chrome 跑（`ROOTHINKS_E2E_BROWSER=chrome`、`ROOTHINKS_REQUIRE_E2E=1`）。本機連不到 CDN 時，需要 Bootstrap／Socket.IO 的測試會說明原因並跳過；沒有螢幕的機器要用 `xvfb-run -a` 跑 WebKitGTK。
全新 checkout 開機驗收（不需要先設金鑰；沒設時腳本自己產生一組只給這次用的隨機金鑰）：
```
git worktree add --detach /tmp/rt-fresh HEAD && cd /tmp/rt-fresh && python scripts/verify_fresh_bootstrap.py
```
其他會開 app 的腳本（`claim_projects.py`、`export_references.py`、`review_scope_legacy_report.py`、`study_r2_eval.py --live`、
兩支 seed 腳本）不讀 `.env`，要先 export 與目標環境相同的 SECRET_KEY／FERNET_KEY。PTSC 模擬：
```
python scripts/ptsc_t1_run.py --out /tmp/ptsc_t1 --repeats 5 --budget-tokens 6000 --ledger-db /tmp/ptsc_t1/ledger.db
```

**Dev Triangle MCP**（Python 3.12+，`requirements-dev.txt`）：
```
python -m pytest -q tests
python tests/protocol_smoke.py
python tests/report_server_smoke.py
```

**ASR / LAVASR**（Python 3.11，`requirements-ci.txt`）：
```
LAVASR_REQUIRE_FLASK_TESTS=1 python -m pytest -q -p no:cacheprovider
```

**Rootmedicals**（Python 3.12，`requirements-ci.txt`）。四組要分開跑，因為測試檔名會撞：
```
python -m pytest -q -p no:cacheprovider tests
python -m pytest -q -p no:cacheprovider llmxx-server/tests
python -m pytest -q -p no:cacheprovider llmebm/tests
python -m pytest -q -p no:cacheprovider ebm-rag/tests
```

**Rootmedicals Track 1 E 組基準**（合成資料，不是臨床驗證）：
```
python ebm-rag/tools/run_track1_eval.py --help
```

## 4. 重要的新設定（環境變數）

**Roothinks**
- `API_QUERY_TOKEN_ALLOWED`：預設 0。
- `SECRET_KEY` 和 `FERNET_KEY`：**所有模式**都必須設真的值（Round 2 起開發模式也是；範本值會被拒絕）。
- `OPENROUTER_MAX_RETRIES`：預設 2。
- Round 2 新增或改變：
  - `docker-compose.yml` 裡 `FLASK_ENV=production`、`FLASK_DEBUG=0`、`AUTH_MODE=session` 是寫死的，`.env` 改不掉。
  - `DEV_AUTH_MODE`：只在 `docker-compose.dev.yml` 用，預設 `session`。
  - `FLASK_HOST`：`python main.py` 綁的位址，預設 127.0.0.1。
  - PTSC CLI：`--ledger-db`、`--provider llm`、`--task-id`、`--model-label`、`--confirm-real-provider`。
- Fix 8 新增：
  - `ROOTHINKS_REGISTRATION`：`open`（任何人可註冊）、`invite`（要邀請碼）、`closed`（不開放；帳號由管理者用 `flask create-user` 建立，見下面）。沒設定＝`open`；看不懂的值＝`closed`。正式 `docker-compose.yml` 預設 `invite`，`docker-compose.dev.yml` 預設 `open`。
  - `ROOTHINKS_INVITE_CODE`：邀請碼。`invite` 模式沒設定邀請碼＝不開放註冊。設一個長的隨機值，只給受邀的人。
- Fix 9 新增（審查 r3f M2）：建立帳號與第一個管理者的指令（邀請制或關閉註冊時，`closed` 的帳號就是這樣建的）：
  - `flask create-user EMAIL --admin`：建立系統管理者（`/setup` 需要 `system_role=admin`）。Docker：`docker compose exec roothinks-paq flask create-user you@example.com --admin`。
  - `flask create-user EMAIL`：建立一般帳號。Email 已有帳號時加 `--admin`＝升成管理者（不改密碼），不加就拒絕。
  - 密碼預設互動輸入兩次（不顯示）；`--password-stdin` 從標準輸入讀一行（給腳本用）。密碼不能寫在命令列參數。規則和網頁註冊相同（Email 格式、至少 8 字），失敗時什麼都不建立、exit code 1。測試：`test/unit/test_create_user_cli.py`。

**DTM**
- `ANTIGRAVITY_AGY_SKIP_PERMISSIONS`
- `ANTIGRAVITY_COMMAND` 和 `ANTIGRAVITY_ALLOWED_COMMANDS`
- `DEV_TRIANGLE_ALLOWED_API_HOSTS`（或 `config/api-endpoints.json` 的 `allowedHosts`）
- `DEV_TRIANGLE_MAX_WORKERS`：預設 4。
- `DEV_TRIANGLE_CONFIRM_MODE`：auto、code 或 flag。

**ASR**
- `LAVASR_API_TOKEN`：必設，沒設就 fail closed。
- `LAVASR_AUTH_DISABLED=1`：只限開發。
- `LAVASR_SECRET_KEY`
- `LAVASR_MAX_UPLOAD_MB`：預設 500。
- `ASR_ALLOW_TRUSTED_PICKLE_FALLBACK`
- `ASR_SLOT_LANGS`、`ASR_MAX_SLOTS`、`LAVASR_LANGUAGES_FILE` 或 `LAVASR_LANGUAGES_JSON`
- `LAVASR_LID`
- `ASR_SHARE_MODEL`：設 0 可以關掉共用模型。
- `LAVASR_ALLOW_UNSAFE_WERKZEUG`

**Rootmedicals**
- 金鑰：`EBM_RAG_API_KEY`、`LLMXX_SERVER_API_KEY`、`LLMEBM_API_KEY`，最少 24 字元。
- 開發用：`ROOTMEDICALS_AUTH_DEV_BYPASS=1` 加上 `ROOTMEDICALS_ENV=dev`。
- 稽核檔位置：`EBM_RAG_AUDIT_LOG_PATH`、`LLMXX_AUDIT_LOG_PATH`。
- 費用估計：`EBM_RAG_MODEL_PRICES_JSON`。

## 5. 要小心的地方

- Rootmedicals 的 `service_auth.py` 和 `auth_fetch.js` 各有三份（ebm-rag、llmxx-server、llmebm），**內容必須一模一樣**，改一份要三份一起改。
- Rootmedicals 的 venv 沒有 jinja2，llmebm 的 `main_ebm.py` 只能用原始碼和 AST 檢查。
- ASR 的 norm_v1 要保持一個位元組都不變，舊分數才能比較。新規則只能加在 norm_v2。
- ASR 的 gunicorn 只能開 1 個 worker，因為模型和工作狀態在記憶體裡。
- Roothinks AGENTS.md 規則：不能提交 `.env`、`data/`、執行時資料庫、論文、log、模型檔、`.codegraph/`。
- **Roothinks 正式站 VM 搬遷（Round 2，R2-4）**。VM 原本用 `docker compose up`，會自動載入一份本機修改過的
  `docker-compose.override.yml`（正式站的 CORS 等設定）。更新到這個分支之前：
  1. 備份 VM 上的 `docker-compose.override.yml` 與 `.env`。
  2. 把 override 檔裡正式站需要的值（例如 `CORS_ALLOWED_ORIGINS`、對外埠）搬進 `.env`，或改用
     `docker-compose.prod.yml`／`docker-compose.gcp.yml`（`-f` 明確指定）。不要搬 `FLASK_ENV=development`、
     `AUTH_MODE=none`、`API_AUTH_ENABLED=0` 這類開發設定。
  3. 確認 `.env` 有真的 `SECRET_KEY` 與 `FERNET_KEY`（`FERNET_KEY` 必須是原本加密資料用的那一把，否則已存的
     provider API key 解不開）。`SECRET_KEY` 至少 32 字元、至少 10 種不同字元（第二輪審查 L5；`dev`、`secret`、
     `x`×40 這類值在正式環境會被拒絕）：`python -c "import secrets; print(secrets.token_urlsafe(48))"`。換
     `SECRET_KEY` 只會讓現有登入失效，不影響已加密的資料。
  3a. 確認 `docker compose version` 是 v2.24 以上（第二輪審查 L3）：`docker-compose.yml` 的
     `env_file: - path: .env  required: false` 是 2.24 才支援的寫法，舊版會解析失敗。太舊就先升級
     `docker-compose-plugin`；`deploy_preflight.py` 會檢查版本。
  4. 刪掉（或改名移出根目錄）`docker-compose.override.yml`，再跑 `python deploy_preflight.py`：
     override 檔還在就會失敗。
  5. `docker compose config` 檢查：`FLASK_ENV=production`、`AUTH_MODE=session`、ports 綁 127.0.0.1；
     對外連線由前面的反向代理處理。然後 `docker compose up -d --build`。
  6. 回滾：還原備份的 override 檔並切回舊版本。
- Roothinks Study 取消登錄表在每個 process 內：開多個 gunicorn worker 時取消可能無效（預設 1 個 worker）。
- Roothinks 新的 LLM 呼叫點要登記在 `test/unit/test_untrusted_prompt_inventory.py` 的 `PROMPT_SITES`
  （以「檔案::函式」為單位，含呼叫次數；在已登記的函式裡多加一個呼叫也要重新登記），
  新的 provider adapter 要在 `test_provider_503_ledger.py` 加 503 測試，新的部署入口要登記在
  `test_deploy_entries_safe.py`，否則測試會失敗。
- 所有實驗數字都來自假 provider 或合成資料。

## 6. 下一步建議（等擁有者 audit 之後）

1. 擁有者先決定 `REPORT.md` 第 5 節的 12 件事，尤其是 Rootmedicals 綠燈規則。（Roothinks 的 docker-compose.override.yml
   已在 Round 2 改名並讓 `docker compose up` 安全；剩下的是正式站 VM 搬遷，見 §5。）
2. 合併前，在真機上跑一次：
   - ASR Docker / GPU；
   - Rootmedicals VM 的 TLS 反向代理和 thin client 新網址；
   - Roothinks 完整依賴（含 torch；並下載 NLTK 語料，否則仍會跳過約 47 個測試）。
3. **Roothinks**：用真的 provider 跑 EXP-PTSC-T1-001 的 E 組和 A 組。
   - Round 2 前這一步缺前置工作（審查 F6：沒有真實 provider、沒有接帳本）。Round 2 已補上 `ptsc_bridge.DispatcherProvider`、
     帳本與 prereg-v0.2 的兩個指標，但**還沒有**用真實模型跑過。
   - 還要先做：Owner Gate、在 `/llm` 把模型綁到 `ptsc_t1`（init_db 會建好這個 task，列在清單最後；
     Round 2 第一輪審查 M1 之前它會被 init_db 清掉、綁不上，已修）、確認費率表、真實任務集與人工標註
     （含 `incorrect_hypotheses`）、樣本數規則，prereg 再升版。
   - 指令：`python scripts/ptsc_t1_run.py --out /tmp/ptsc_real --provider llm --task-id ptsc_t1 --confirm-real-provider --groups E,A --repeats 1`。
     成本用 `llm_usage.summarize_run(run_id)` 查（run_id 會印在輸出裡）。每個 trial 都 `provider_failed` 時
     結束碼是 3（例如忘了綁模型），請看 stderr 與帳本裡的錯誤列。
4. **Roothinks**：dnspython、filelock、pyasn1 已在審查後升級（REPORT 第 5 節）；能連到 torch 下載主機時，照 lock 檔頭的
   uv 指令整份重建一次並重建映像。把 `google-generativeai` 換成 `google-genai`（F9）。（比較矩陣的可見停止按鈕已在 Round 3 加上。）
5. **Rootmedicals**：
   - 修 `state_db.save_retrieval_log` 存原始病歷摘要的問題；
   - 讓 `evidence_backed` 在正式環境能變 true；
   - 把 adjudication、SOAP 解析、查詢擴寫的 LLM 呼叫算進稽核。
6. **DTM**：如果要做 Track 1 的 Delayed 組，在 job 層加延遲交付。
7. **ASR**：做真正的「一句話多語言」：
   - 在登錄表加第三種語言；
   - 用 norm_v2 和盲測 CLI 建基準。
