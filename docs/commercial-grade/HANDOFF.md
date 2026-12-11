# Handoff：四個系統商用等級優化

更新：2026-12-11。這份給下一個接手的人或 AI。先讀 `REPORT.md`，再讀這份。

## 1. 現在的狀態

- Phase 0～4 全部自審通過，最終累積重審結果在 `PHASE_RESULTS.md` 最後一節。
- 四個 repo 的工作都在分支 `claude/commercial-grade-20261211`，**都沒有合併**。
- 擁有者 rickiekuo 要先 audit。**不要合併、不要推到 main 或預設分支。**
- 沒有開 PR。要不要開 PR，或要不要合併，由擁有者決定。

| 系統 | Repo | 比較的起點 | 分支最新 |
|---|---|---|---|
| Roothinks | SpadesZ/roothinks-1.0.1 | `codex/integration-hotfix-r7-20261102` (a0f0c32) | 見 git log |
| Dev Triangle MCP | SpadesZ/dev-triangle-mcp | `main` (10368d6) | 見 git log |
| ASR | LAVA-Cowork/LAVASR | `main` (ee94334) | 見 git log |
| Rootmedicals | LAVA-Cowork/rootmedicals | `main` (aa28f18) | 見 git log |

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
沒有 torch 時，需要 torch 的測試會跳過（約 51 個）。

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
- 正式環境必須設 `SECRET_KEY` 和 `FERNET_KEY`。
- `OPENROUTER_MAX_RETRIES`：預設 2。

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
- 所有實驗數字都來自假 provider 或合成資料。

## 6. 下一步建議（等擁有者 audit 之後）

1. 擁有者先決定 `REPORT.md` 第 5 節的 12 件事，尤其是 Rootmedicals 綠燈規則和 Roothinks 的 docker-compose.override.yml。
2. 合併前，在真機上跑一次：
   - ASR Docker / GPU；
   - Rootmedicals VM 的 TLS 反向代理和 thin client 新網址；
   - Roothinks 完整依賴（含 torch）。
3. **Roothinks**：用真的 provider 跑 EXP-PTSC-T1-001 的 E 組和 A 組，先補齊 prereg 少的兩個指標。
4. **Rootmedicals**：
   - 修 `state_db.save_retrieval_log` 存原始病歷摘要的問題；
   - 讓 `evidence_backed` 在正式環境能變 true；
   - 把 adjudication、SOAP 解析、查詢擴寫的 LLM 呼叫算進稽核。
5. **DTM**：如果要做 Track 1 的 Delayed 組，在 job 層加延遲交付。
6. **ASR**：做真正的「一句話多語言」：
   - 在登錄表加第三種語言；
   - 用 norm_v2 和盲測 CLI 建基準。
