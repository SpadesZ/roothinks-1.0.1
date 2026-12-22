# Roothinks SAI v1.2.0（提議稿）：商用等級修訂

> **狀態：PROPOSED（提議）— 未啟用，等待 Owner Gate。**
> 本檔是 [docs/SAI.md](../SAI.md) §8「提議修訂」PA-05 的全文。未經 Owner 明確核准前，**不是規範**，
> 不改變 v1.1.0／v1.1.1／v1.1.2 的任何條款，也不啟用任何新的科學機制、實驗或執行期需求。
> 規範仍以 SAI.md §0 列為「凍結」或「規範」的文件為準（v1.1.1／v1.1.2 的核准依據見 SAI.md §0 與本檔 §12「既有」列）。

## 0. 文件控制

| 項目 | 內容 |
|---|---|
| 提議版本 | v1.2.0（提議稿，2026-12-12），**修訂 6**（2026-12-22，Fix 9：PA-08 檢查寫明例外——機器路徑與已推送歷史訊息裡的分支萬用字元 `claude/**` 不算 AI 署名、不得為此改寫已推送的歷史；§12 加 OD-19；§16 補 PA-08、OD-17～OD-19 與數量；§17.1 重量專案外來源；§3 行號改成常數名；§19.3 [verified] 句更正；§19.5）。修訂 5（2026-12-19，Fix 8：記錄 2026-12-14 歷史改寫與 2026-12-19 分支改名的勘誤，加 PA-08：不得有 AI 署名；§19.3、§19.4）。修訂 4（2026-12-12，Fix 7：§17.1 加稽核說明 `sai-audit-brief.md` 的 sha256；§18 C-06 已處理）。修訂 3（2026-12-12，Fix 6：§16 不再寫審查進度、OD-15 時間標 UTC；加 PA-07：通過門檻依 OD-16 提高到 >95，只加嚴）。修訂 2＝加 PA-06、記入 OD-15（`adc007f`）；修訂 1＝SAI 審查 r1 的修正（`00f726a`、`5efcb78`）。 |
| 前一版 | v1.1.2（[科學完整性建議](roothinks_SAI_v1.1.2_2026-10-24.md)），承接凍結的 [v1.1.0](roothinks_SAI_v1.1.0_2026-10-23.md) 與 [v1.1.1](roothinks_SAI_v1.1.1_2026-10-24.md)。三份都**不改**。 |
| 提議者 | SAI agent（依 Owner 2026-12-12 07:54Z 治理規則 OD-12） |
| 規格基準 SHA | 有效條款檔（v1.1.0 的 md 與 pdf、v1.1.1、v1.1.2）最後一次改動在 `900394e`（2026-10-24）。可重現的指令（要完整歷史；`git rev-parse --is-shallow-repository` 必須是 `false`，淺層 clone 先 `git fetch --unshallow`，否則會量到 clone 邊界的合併 commit，舊記錄的 `a0f0c32` 就是這樣來的）：`git log -1 --format=%h -- docs/spec/roothinks_SAI_v1.1.0_2026-10-23.md docs/spec/roothinks_SAI_v1.1.0_2026-10-23.pdf docs/spec/roothinks_SAI_v1.1.1_2026-10-24.md docs/spec/roothinks_SAI_v1.1.2_2026-10-24.md`。blob（`git rev-parse HEAD:<路徑>`）：v1.1.0 md `0650fc3307133df081184b9f73cc1e7aee598026`、v1.1.0 pdf `f7caf683fda3c890557d7539fb96788b31ecebee`、v1.1.1 `46c4b75d98bc4c0203cecc49f8eb81f9c228f7bc`、v1.1.2 `75b9e319508062b97e69101410890bfba9d69a85`。`docs/SAI.md` 是入口與登錄表（不是條款檔），它的 blob 與最後改動 commit 記在 PROJECT_STATE.md §1。 |
| 適用分支 | `commercial-grade-20261211`（2026-12-19 改名，OD-18；之前叫 `claude/commercial-grade-20261211`，同一條歷史）（起點 `codex/integration-hotfix-r7-20261102` @ `a0f0c32`；2026-12-14 歷史改寫後同一個 tree 是 `1b5c2ac`，見 [SHA 對照表](../commercial-grade/SHA_MAP_2026-12-14.md)） |
| Owner 核准 | **未核准** |
| 本檔修改紀錄 | 2026-12-12 初稿（`0f1b6e6`）；2026-12-12 依 SAI 獨立審查 r1（專案外 `reviews/sai-roothinks-r1.md`，85 分）修正：規格 SHA 改成可重現的定義、§6 加不變條件 9、§10 不重抄評分權重、§11 發佈關卡用詞、§12 加 OD-13 與 Owner 原話、§13 加禁止條款 12、§16 逐條對照改指向驗收矩陣、§17 prereg 權威用詞與專案外規範來源、§18 C-04 已更正。2026-12-12 修訂 2（Fix 5，依 SAI 獨立審查 r2，專案外 `reviews/sai-roothinks-r2.md`，83 分）：§12 加 OD-15 與逐字原話、寫明 v1.1.1／v1.1.2「已核准」的實際依據、OD-13 不再把改寫的句子放進引號；§13 加第 13 條（PA-06）；§16 加 OD-15、PA-06，v1.1.x 需求改指向驗收矩陣的測試函式對照；§17.1 更新 OWNER_DECISIONS.md 的 sha256；§19.1 是 PA-06 的修訂紀錄。2026-12-12 修訂 3（Fix 6，依 SAI 獨立審查 r3，專案外 `reviews/sai-roothinks-r3.md`）：§16「執行狀態」欄不再抄審查輪次、分數與「待審查」，改指向 PROJECT_STATE.md（r3 M1）；§12 OD-15 的時間標成 UTC，和 OWNER_DECISIONS.md 一致（r3 L1）；依 Owner 決策 OD-16（2026-12-12 15:04 UTC，「改成95分」）加提議 PA-07：§8、§10 的通過門檻由 >90 改成 >95、不設輪數上限，並寫明 SAI 治理稽核用同一門檻（§19.2 有第 7 節欄位），§12 加 OD-16、§16 加 OD-16 與 PA-07、§17.1 更新 OWNER_DECISIONS.md 與驗收條件原檔的 sha256。只加嚴，沒有放寬任何條件；v1.1.x 條款內容不變。**仍是提議，狀態不變。** 2026-12-12 修訂 4（Fix 7，依 SAI 獨立審查 r4，專案外 `reviews/sai-roothinks-r4.md`）：§17.1 加一列專案外稽核說明 `root-phases/sai-audit-brief.md`（九項權重的來源）與它的 sha256（r4 L2）；§18 C-06（README 的 Python 版本與規格依據）改為已處理：PROJECT_STATE.md §4 把 README.md 指給 SAI 維護者，README 改成指向 SAI.md §0 並寫明 3.12 開發基線（r4 L6）。只改文件權威與來源登錄，沒有改任何條件。**仍是提議，狀態不變。** 2026-12-19 `a512954`（分支改名，OD-18）把本表「適用分支」的名稱改成新名稱，當時沒有寫修改紀錄（SAI 審查 r5 L1），在此補記：只改分支名稱，不改條件。2026-12-19 修訂 5（Fix 8，依 SAI 獨立審查 r5，專案外 `reviews/sai-roothinks-r5.md`）：勘誤——2026-12-14 依 OD-17 改寫了分支歷史（tree 不變、SHA 全換新），本檔與 SAI.md 裡改寫前的 SHA 保留原文，新舊對照放在 `docs/commercial-grade/SHA_MAP_2026-12-14.md`；本表「適用分支」與 §3 加上改寫後的 SHA；§12 加 OD-17、OD-18；§13 加第 14 條（PA-08，提議）；§17.1 四份專案外來源重量 sha256（舊值保留）；§19.3 是 PA-08 的修訂紀錄，§19.4 是勘誤的修訂紀錄。沒有改任何條件。**仍是提議，狀態不變。** 2026-12-22 修訂 6（Fix 9，依 SAI 獨立審查 r6，專案外 `reviews/sai-roothinks-r6.md`）：§13 第 14 條（PA-08）寫明檢查指令的例外：機器路徑與已推送的歷史 commit 訊息裡的 CI 分支萬用字元 `claude/**`（`055ab1a`）不算 AI 署名，不得為了這種命中改寫已推送的歷史（r6 M1）；§19.3 的 [verified] 句改成實際的檢查結果（r6 M1）；§12 加 OD-19；§16 加 PA-08 一列、Owner 決策列加 OD-17、OD-18、OD-19、數量段落補修訂 5 與修訂 6（r6 L2）；§3 的 `MODULE_ORDER` 改用常數名、註明行號是 `ff2a0bf` 時的位置（r6 L5）；§17.1 重量專案外來源的 sha256（舊值保留；r6 I1）；§19.5 是本修訂的第 7 節欄位。只放寬了 PA-08 的**檢查指令**對歷史訊息裡分支名稱的誤判，規則本身（不得有 AI 作者、提交者、Co-Authored-By、Generated with）一字不減；沒有改任何驗收條件。**仍是提議，狀態不變。** |
| 動態進度 | 不寫在本檔。唯一動態入口是 repo 根目錄的 [PROJECT_STATE.md](../../PROJECT_STATE.md)。 |

### 0.1 各部分的啟用狀態

| 部分 | 狀態 | 說明 |
|---|---|---|
| v1.1.0、v1.1.1、v1.1.2 的需求與驗收案例 | **已核准架構規範**（沿用，不改） | 實作與證據在 [驗收矩陣](../ACCEPTANCE_MATRIX.md)。其中矩陣標 TESTED 的列，是「已核准且有可執行測試」的部分；這**不等於** RELEASED（SAI.md §2）。 |
| SAI.md §8 PA-01～PA-04 | **提議**（沿用，狀態不變） | 程式已在隔離分支實作；未核准前不是規範。 |
| 本檔 §9 的商用等級驗收條件（G1–G11、R0／R1／R2、U1–U7、F1–F8、Round 3 評分） | **提議納入 SAI**；在商用等級循環中**已依 Owner 決策運作** | 這些條件由 Owner 決策 OD-04、OD-07、OD-08、OD-09、OD-10 要求訂立（通過門檻依 OD-16 提高到 >95），審查者已在用。本檔只提議把它們正式納入 SAI；在 Owner 核准前，它們的約束力來自那些 Owner 決策，不是來自 SAI。 |
| 本檔 §3～§8、§10～§14 整理的架構、契約、不變條件、關卡、禁止行為 | **提議** | 大部分是把已核准文件、Owner 決策與已合入分支的設計寫成一處。逐條來源寫在各節。 |
| NOUS PTSC Track 1：EXP-PTSC-T1-001 | **實驗性科學候選**（未啟用） | 見 §15。只有假 provider 與合成資料跑過；真實 provider run 需要 Owner Gate。 |
| NOUS PTSC Track 2、NOUS Core、PTSC C／D 組 | **延後（HOLD）** | Owner 的 NOUS PTSC v0.2.1 決策。 |
| 「PROJECT_STATE.md 為唯一動態進度入口」 | **依 OD-12 即時生效的文件結構**（不是規範條款） | Owner 規則第 4、8 點要求立即建立。SAI.md §3 保留為 R7（2026-11-02）時點的進度紀錄；§4 限制清單仍有效。 |

---

## 1. 產品願景與商業定位

- **願景（沿用，已核准）**：SAI.md §1。RootThinks 是整合的人機協作科學研究工作區；AI 幫研究者理解、質疑、比較與發展想法，
  **科學判斷與決定權永遠在人**。§1 列的「最終產品的樣子」六點（可追溯、標示清楚、會重新核對、研究者自主、隱私與分工、可重現可量測）不變。
- **平台定位（Owner 決策 OD-02，2026-12-11）**：root 系列是一套「像人腦一樣分工」的 AI 平台，賣的是可驗證的 AI。
  NOUS 是核心規則；Dev Triangle MCP 是中樞神經；**Roothinks 是研究大腦，也是 NOUS 的實驗室**；ASR 是聽覺；Rootmedicals 是醫療旗艦。
- **品質目標（OD-01）**：做到商用等級的品質。商業授權與實際商業上線**不在範圍**，等 Owner 提出再處理
  （例如 NLLB 權重的 CC-BY-NC-4.0 授權，見 SAI.md §4，列為延後）。

## 2. 產品範圍與支援的能力

五個模組依序是 PAQ → Literature → Study → Manuscript → Submit，加上共用的 LLM 層（Owner 2026-12-11 說明；程式
`app/core_pro/workflow_status.py` 的 `MODULE_ORDER = ("paq", "literature", "study", "manuscript", "submit")`）。

| 模組 | 能力（摘要；細節以 v1.1.x 需求 ID 為準） | 主要需求 ID |
|---|---|---|
| PAQ | 研究問題建模：三軸、分類、AI 產生的研究空間（先預覽再取代，Round 3 U6） | RES-01、UX-01 |
| Literature | 搜尋（Crossref、OpenAlex、arXiv、PubMed）、上傳 PDF、Flow A／Flow B 解析、翻譯、篩選（鍵盤快速篩選）、可停止的解析與翻譯 | UX-02～UX-05、RES-04、REL-01 |
| Study | 伺服器錨點的解釋／批判、研究者接受的證據筆記、多篇比較矩陣（缺資料不排名）、可停止的比較 | RES-02、RES-03、RES-05、COC-01、SCI-ADV |
| Manuscript | 帶出處的寫作、段落出處、科學建議只提示不阻擋、版本 | COC-03～COC-08、SCI-ADV |
| Submit | 投稿就緒檢查、DOCX 匯出（`app/core_pro/manuscript/manuscript_docx.py`） | SUB-01、SUB-02 |
| 共用 LLM 層 | 調度、用量帳本、單層重試、取消、不可信資料包裝、模型綁定 | GOV-02、R1-1～R1-4、R2-1～R2-3 |
| 協作與權限 | 獨立、選用教授、團隊三流程；角色與章節權限 | P0-AUT、COL-01～COL-03、GOV-01 |
| NOUS 實驗室 | Track 1 控制層與 EXP-PTSC-T1-001 框架（實驗性，未接產品流程） | R1-5、R1-6、R2-6 |

**不在範圍**（沿用 G11 與 OD-01）：真實 provider 的實驗 run、臨床或專家評估、GPU 量測、負載與長時間測試、備份還原演練、
完整的使用者帳號／SSO／RBAC、商業授權與上線。

## 3. 系統架構與模組邊界

（以下已在 `a730263` 的程式中核對，路徑可直接查。2026-12-12 在 `ff2a0bf` 重核（這兩個是 2026-12-14 歷史改寫前的 SHA；改寫後同一份內容是 `a1a04cc`、`72ec230`，見 [SHA 對照表](../commercial-grade/SHA_MAP_2026-12-14.md)）：`MODULE_ORDER`（`app/core_pro/workflow_status.py` 的常數；`ff2a0bf` 時在第 18 行，之後的 commit 會讓行號偏移，以常數名為準，修訂 6）、`app/orchestration` 只被 `app/llm_service/ptsc_bridge.py` 匯入、三個網路 adapter 都有 `REPORTS_ATTEMPTS = True`，都沒變。）

- **應用程式**：Flask ＋ Socket.IO（`main.py`、`app/__init__.py`）。正式映像以 gunicorn（eventlet）啟動，預設 1 個 worker（`Dockerfile`）。
- **模組**：`app/core_pro/{paq,literature,study,manuscript}`；Submit 路由在 `app/routes.py`（`/submit`），Word 匯出在
  `app/core_pro/manuscript/manuscript_docx.py`。工作流狀態只讀各模組產物，不替使用者啟動工作（`app/core_pro/workflow_status.py`）。
- **共用 LLM 層** `app/llm_service/`：
  - `llm_dispatcher.py`（唯一調度入口，寫帳本、控制重試）、`llm_bus.py`（舊路徑相容）、`adapter/`（google、openai、openrouter、stub）；
  - `llm_usage.py`（每次 provider attempt 一筆帳）、`llm_cancellation.py`、`llm_pricing.py`、`llm_model.py`（模型綁定，`task_id`）；
  - `untrusted.py`（外部文字包裝與中和）、`ptsc_bridge.py`（實驗框架接帳本與 dispatcher）；
  - `matching_tasks/`：各模組的 LLM 任務（`task_1paqswot`、`task_2cubegen`、`task2A_paqchat`、`task_3search`、`task_3a_litchat`、
    `task_3bc_scout`、`task_4cv`、`task_5b_reflow`、`task_5interpret`、`task_6comp`、`task_7qachat`、`task_8drafter`、`task_9visioner`、`task_xtabulator`）。
- **NOUS Track 1 控制層** `app/orchestration/`：checkpoint、controller、policy、budget、signals、`ptsc_t1.py`。
  **只被 `app/llm_service/ptsc_bridge.py` 匯入，沒有接到任何產品流程**（`grep -rl app.orchestration app` 核對）。
- **協作與權限**：`app/auth/`、`app/mentor/`、`app/project_portfolio/`、`app/security.py`。
- **邊界規則**：
  1. 所有 provider 呼叫經 dispatcher（或 `ledger_direct_call`），不得在調度層之外直接呼叫 adapter（R2-2，`test_llm_direct_calls_ledger.py`）。
  2. 放進 prompt 的外部文字一律經 `untrusted.py` 包裝（R1-4、R2-3）。
  3. 執行期資料寫在 `DATA_ROOT`，不寫 repo 的 `data/`（[DATA_LAYOUT_POLICY.md](../../DATA_LAYOUT_POLICY.md)、`test/unit/test_data_safety_guard.py`）。
  4. Track 1 控制層是純 Python、只發建議訊號；接進產品流程前要另提 SAI 修訂。

## 4. 擴充性與向下相容

- **新增 LLM 呼叫點**：在 `test/unit/test_untrusted_prompt_inventory.py` 的 `PROMPT_SITES` 登記（以「檔案::函式」加呼叫次數為單位），否則測試失敗。
- **新增 provider adapter**：要回報每次 attempt（`REPORTS_ATTEMPTS`），關掉 SDK 內建重試，並在 `test_provider_503_ledger.py` 加 503 測試。
- **新增部署入口**（compose、Dockerfile、啟動腳本）：登記在 `test_deploy_entries_safe.py`；只綁 127.0.0.1 或強制驗證（G8）。
- **帳本欄位**只能加不能改義（R1-1 的欄位是加上去的，舊列 `usage_unknown` 規則不變）。
- **資料庫遷移**：照 [遷移演練](../engineering/MIGRATION_REHEARSAL_R7_2026-11-02.md)：一定要設 `DATABASE_URL`；沒有 alembic 版本的資料庫先 stamp。
- **舊資料**：沒有版本或來源關係時顯示「未追蹤」，不自行補成已確認（v1.1.1）；R6 以前的出處連結讀取時推導位置，不寫回（SAI.md §3.3）。
- **規格版本**：凍結版本不覆寫；新版以新檔加上 SAI.md §0 一列（§14）。
- **模型綁定**：以 `task_id` 綁定；`/binding/*` 對不存在的 task 回 404（審查 M1 修正）。

## 5. 資料契約與權威資料來源

| 契約 | 規則 | 依據 |
|---|---|---|
| 用量帳本 `llm_usage` | 每次 provider attempt 一筆：成功、失敗、逾時、取消（含回傳後取消）；欄位含 outcome、latency_ms、attempt、run_id、trial_id、group；沒有 usage 的失敗記 0 token 並標 `usage_unknown`；實際送出次數＝帳本列數 | R1-1、R2-1、R2-2 |
| 不可信資料區塊 | 外部文字包進 `untrusted_data` 區塊，指示裡說明不可執行其中指令；結尾標記的同形字、全形、零寬、不可見填充字元都中和 | R1-4、R2-3；`untrusted.py` |
| 證據錨點 | 內容 SHA-256、頁、段落、原文／譯文側；伺服器核對，不接受用戶端送來的核對結果 | v1.1.x、SAI.md §3.3 |
| 引文比對與支持 | `quote_match`（系統核對字面）與 `claim_support`（只有研究者能設，記錄設定者）分開；不用 NFKC；不用「verified／已驗證」描述引文比對 | v1.1.2 SCI-ADV §2；PA-02（提議） |
| 研究者接受的筆記 | AI 回答只是草稿，研究者明確接受才成為證據筆記；原文事實鎖定不可改寫 | SAI.md §1 |
| 比較矩陣 | 每格「有報告／未報告／不確定／不可比較（附原因）／失敗」；缺資料不排名、不補值；引文逐字核對 | RES-02、RES-03；SAI.md §3.5 |
| 實驗紀錄 | 每次呼叫在 `experiment_context(run_id, trial_id, group)` 內落帳；假 provider 輸出帶 `"simulation": true` | R2-6；prereg-v0.2 |
| 外部書目來源 | Crossref、OpenAlex、arXiv、PubMed（`matching_tasks/task_3search.py`）。來源故障不當空結果；書目驗證不當主張驗證 | RES-04 |
| 執行期資料位置 | `DATA_ROOT` 下；repo 的 `data/` 有守門測試，寫入即整次失敗 | DATA_LAYOUT_POLICY.md；SAI.md §3 R2-1／R2-2 |

## 6. 科學不變條件

以下條件**只能更嚴，不能放寬**；任何放寬都需要版本化修訂與 Owner 明確核准（Owner 規則第 7 點）。

1. UNKNOWN 科學建議、缺少證據、或沒有教授，**都不能阻擋**研究者寫作、保存或匯出（SAI.md §1；v1.1.1；v1.1.2 SCI-ADV §1）。
2. 「在原文中找到」永遠不等於「支持論點」（SCI-ADV §2；PA-02）。
3. 原文、機器翻譯、AI 解讀、研究者假說、研究者的支持判斷五種內容在畫面、匯出、研究紀錄都分開標示（SAI.md §1）。
4. 科學推論品質、Study 真模型回答品質、翻譯品質目前是 **NOT MEASURED** 或**未通過**；不得對外宣稱科學驗證（SAI.md §4、§5 階段 4）。
5. 量測前先預先登記；看結果後不改門檻；負結果保留（FAILED RESEARCH，SAI.md §2）。sealed holdout 未開封前不得開封。
6. 假 provider 或合成資料的數字只證明工具接通，不是任何模型或機制的證據（prereg-v0.2「重要限制」）。
7. 比較不排名缺資料的項目，不合併不相容條件的數字（RES-03）。
8. 實驗各組保留一致的安全規則、工具權限與驗證；不得降低基準組安全線製造優勢（NOUS PTSC v0.2.1 §3）。
9. **帳本準確**：每一次真正送出的 provider 請求恰好一筆帳；不得有未落帳的 SDK 內建重試或呼叫端重試（「實際送出次數＝帳本列數」）。Roothinks 作為 NOUS 實驗室，成本與品質比較都靠這本帳；新 adapter 不先接上這條就不能用。依據 R1-1、R1-3、R2-1、R2-2（§5 資料契約）；測試 `test/unit/test_provider_503_ledger.py::test_every_network_adapter_is_in_the_503_matrix`（新 adapter 會被強迫加入 503 矩陣）、`test/unit/test_llm_attempt_ledger.py::test_adapter_internal_retries_are_each_recorded`、`test/unit/test_translator_single_request_chain.py::test_cloud_translation_503_is_one_request_chain_and_fully_ledgered`。（本條是 2026-12-12 依 SAI 審查 r1 RT-SAI-06 加入的提議文字；條件本身原本就在 R1-1／R2-1，沒有放寬。）

## 7. 安全、隱私、授權與治理

- **身分與權限**：v1.1.1 P0-AUT（學術身分、專案權限、系統管理分離）、COL-01（頁面／API／Socket／匯出／模型請求一致守住角色與章節）、
  GOV-01（管理 API 只給授權管理者）。熱修 H1–H10 已含在起點 `a0f0c32`（SAI.md §3）。
- **部署預設安全**（R0-1、R2-4、G8）：網址 token 預設關閉（`API_QUERY_TOKEN_ALLOWED=0`）；所有模式都要真的 `SECRET_KEY`／`FERNET_KEY`，拒絕範本值與弱金鑰；
  `docker-compose.yml` 寫死 production、`AUTH_MODE=session`；開發設定只在明確指定的 `docker-compose.dev.yml`；`deploy_preflight.py` 擋自動載入的 override 檔。
- **LLM 安全**：外部文字包成不可信資料（§5）；CSRF 失敗不導向外站（R2-7）。
- **前端安全**（F7）：使用者與模型輸出都要跳脫；HTML 與 client bundle 不放密鑰；有 CSP。**目前 CSP 仍允許 `'unsafe-inline'`**，見 PROJECT_STATE.md 待辦。
- **資料**：測試只用合成或獲授權樣本；不提交 `.env`、`data/`、執行期資料庫、論文、log、模型檔、`.codegraph/`（[AGENTS.md](../../AGENTS.md)）。
- **歷史暴露**：舊日誌外洩與網址 token 的過去暴露**未知**，處理方式由 Owner 決定（SAI.md §3.1、§4）。

## 8. 實作階段與相依

| 階段 | 內容 | 前置 | 狀態來源 |
|---|---|---|---|
| R 堆疊（既有，已核准路線） | SAI.md §5 的 H、H+、0～5 | 見 SAI.md §5 | SAI.md §3（R7 時點） |
| CG-P0 安全 | R0-1、R0-2 | — | PROJECT_STATE.md §3 |
| CG-P1 NOUS 實驗地基 | R1-1～R1-7 | CG-P0 | 同上 |
| CG-R2 獨立審查修正 | G6–G11、R2-1～R2-7、審查 F1–F12 | CG-P1；獨立審查 | 同上 |
| CG-R3 前端與 UX | U1–U7、F1–F8 | CG-R2 | 同上 |
| CG-R3 評分循環 | 全新獨立審查者，依 Round 3 評分，連續兩位**不同的**全新審查者都 **>95** 且無 Critical／High；不設輪數上限，連續兩輪沒有進步就停下回報（OD-16；PA-07，§19.2。原本是 >90、最多 5 輪） | CG-R3 修正完成 | 同上 |
| Owner audit | Owner 送外部（GPT）audit | 評分循環通過 | — |
| 合併與發佈 | 照 §11 發佈關卡；與 SAI.md §5 的 H／H+／階段 1 對齊方式由 Owner 決定（見 §18 C-01） | Owner audit；Owner 決定 | — |
| EXP-PTSC-T1-001 真實 run | 見 §15 | Owner Gate；prereg 升版 | — |

累積原則（OD-04）：每個 phase 做完先審，審過才往下；下一個 phase 要連同前面的一起再審（G5）。

## 9. 量化驗收條件（以 ID 參照，不複製內文）

| 條件組 | 權威位置 |
|---|---|
| v1.1.x 需求與案例（UX、COC、RES、COL、SUB、REL、GOV、P0-AUT、SCI-BASE、SCI-ADV、T01–T15） | [驗收矩陣](../ACCEPTANCE_MATRIX.md)「需求覆蓋」與「執行案例」 |
| 商用等級 G1–G5、Phase 0 R0-1／R0-2、Phase 1 R1-1～R1-7 | [ACCEPTANCE_CRITERIA.md](../commercial-grade/ACCEPTANCE_CRITERIA.md) 開頭各節 |
| Round 2：G6–G11、R2-1～R2-7、Round 2 評分 | 同檔「Round 2」節（2026-12-12 從專案外的原文一字不改搬入 repo） |
| Round 3：U1–U7、F1–F8、Round 3 評分（含前端與 UX 25 分） | 同檔「Round 3」節（同上） |
| EXP-PTSC-T1-001 的假說、指標、Kill／Defer 條件 | [prereg.md](../../experiments/EXP-PTSC-T1-001/prereg.md)（prereg-v0.2，草案） |

同一份檔案裡出現 Round 1、Round 2 兩套評分權重時，**以 Round 3 為準**（Round 3 節明寫「取代 Round 2 的權重」）。
同檔也列了其他三個系統的條件（D、A、M 開頭），對 Roothinks 不適用。

## 10. 獨立審查與評分

- 審查者必須是**全新、獨立**的 agent，不能是做事的同一個 session（OD-07）。審查規則：專案外 `root-phases/reviewer-rules.md`（流程性，不是驗收條件；有約束力的部分就是本節與 ACCEPTANCE_CRITERIA 的評分規則，其餘是審查流程。sha256 見 §17.1）。
- 每位審查者打 100 分（OD-08）。**權重、上限與「主要流程走不完視為 High」等評分規則只寫在 [ACCEPTANCE_CRITERIA.md](../commercial-grade/ACCEPTANCE_CRITERIA.md)「Round 3」節的「評分」**，本檔不重抄（Owner 規則第 1 點：避免同一要求抄到多份文件）。審查者要自己跑真畫面並截圖（OD-09、OD-10）。
- **通過**（OD-16，2026-12-12 15:04 UTC，Owner 原話「改成95分」；PA-07，§19.2）：程式審查（Round 3 評分）與 **SAI 治理稽核**都要連續兩位不同的全新審查者各自 **>95** 且無 Critical／High，才算通過；91–95 分不再算通過。不設輪數上限；某一輪起連續兩輪分數沒有進步，就停下回報卡點。原本是 >90、每 repo 最多 5 輪（OD-08 與協調者的操作規則）。這個門檻只能提高，不得降低。
- **SAI 治理稽核**：全新、獨立的稽核者依 Owner 治理規則（OD-12）第 1～8 節打 100 分（九個項目的權重寫在專案外的稽核說明 `root-phases/sai-audit-brief.md`，本檔不重抄）；有 Critical 上限 60、有 High 上限 80；通過門檻同上一點。
- **舊分數作廢**：Round 2 標準下的分數（89、94）不計入 Round 3 的「連續兩位」。
- 通過後由 Owner 送外部 audit（OD-08），用 [AUDIT_PROMPT.md](../commercial-grade/AUDIT_PROMPT.md)。

## 11. 發佈與部署關卡

1. **RELEASED 的定義不變**：已合併進 `main` **且**部署；分支測試通過不算（SAI.md §2）。
2. 合併前：§10 評分循環通過；Owner audit 完成；Owner 明確核准合併（OD-05：先不合併，Owner 先 audit）。
3. CI 在要合併的 SHA 上五個 job 都成功：四個有判定的 job（security-regressions、unit、e2e（Chrome，`ROOTHINKS_REQUIRE_E2E=1`）、frontend-js）全綠，dependency-audit 有跑完並產出報告；**而且**該報告已經有人審閱，沒處理的漏洞列在 PROJECT_STATE.md §6。dependency-audit 是只產報告的 job（G10 允許），它的綠燈只代表報告有產出，**不代表依賴沒有漏洞**。
4. 把 e2e（與其他 job）設為 `main` 的必要狀態檢查——**這是 Owner 的 repo 設定動作**；目前 `main` 沒有分支保護。
5. 正式站 VM 搬遷照 [commercial-grade HANDOFF §5](../commercial-grade/HANDOFF.md)：備份、搬 override 設定、真金鑰、Compose ≥ 2.24、`deploy_preflight.py` 通過、回滾步驟。
6. SAI.md §3.1「發佈前仍需 Owner 完成」五項仍有效（HTTPS、admin 帳號、暴露調查、token 輪替、舊稿件清理）。
7. 資料庫遷移照 §4；正式資料副本**尚未演練**。

## 12. Owner 決策

**已核准**（原文與日期在專案外 `root-phases/sai/OWNER_DECISIONS.md`，以下是對 Roothinks 有效的部分）：

| ID | 日期（UTC） | 決策 | Owner 原話（逐字，取自專案外 `OWNER_DECISIONS.md`） |
|---|---|---|---|
| OD-01 | 2026-12-11 | 做到商用等級品質；授權與上線之後再說 | 「先不管商不商用 我只是要商用等級 那個之後要商用才說」 |
| OD-02 | 2026-12-11 | 平台定位；Roothinks＝研究大腦＋NOUS 實驗室 | 「目前這樣的定位是對的」 |
| OD-03 | 2026-12-11 | Rootmedicals 放最後（跨系統順序） | 「Rootmedicals放最後」 |
| OD-04 | 2026-12-11 | 分 phase，先訂驗收條件；每 phase 自審，下一 phase 連同前面一起再審 | 「要分phase，做完自審一次，這個phase審完通過才接續下一個，下一個做完要連同前面的一起再審一次，驗收條件要訂好」 |
| OD-05 | 2026-12-11 | 報告與 handoff 放 GitHub；不合併，Owner 先 audit | 「做完要給一份報告與handoff放在GitHub先不合併我來audit一次」 |
| OD-06 | 2026-12-11 | 雲端工作機可安裝 repo 列出的套件 | 「可以裝」 |
| OD-07 | 2026-12-11 | 審查由全新獨立 agent 做 | 「如果是用同一個審一定會出現自己同意自己的問題」「開新任務審」 |
| OD-08 | 2026-12-11 | 打分循環（>90 換下一位，連續兩位 >90 才算；「連續兩位、無 Critical／High、最多 5 輪」是協調者依此訂的操作規則） | 「先這邊修完我再送gpt，子代理審完要打分若分數不夠就繼續修，第一個子代理審完超過90分就換下一個子代理繼續審。以此類推」 |
| OD-09 | 2026-12-11 | 產品驗收從使用者角度看真畫面，參考同類產品 | 「商品類的你要記得要從使用者的角度來看畫面驗收還要看操作模式是否夠直覺夠符合人類夠方便夠全面，類似的參考你自己上網去看哪些系統可以參考哪些資訊」 |
| OD-10 | 2026-12-11 | 前端驗收和後端一樣重要 | 「不能只有驗收後端功能 前端一樣重要」 |
| OD-12 | 2026-12-12 | SAI 為單一真實來源、PROJECT_STATE.md、改進待辦、Owner Gate | 全文在專案外 `root-phases/sai/governance-sai-owner-text.md`（sha256 見 §17.1） |
| OD-13 | 2026-12-12 | 不改任何 LAVA-Cowork 群組的 repo，只改 Owner 私人的 SpadesZ repo（跨系統；本 repo 的 origin 是 `SpadesZ/roothinks-1.0.1`） | 「都不要改到LAVA cowork群組的都只改我私人那邊」 |
| NOUS PTSC v0.2.1 | 2026-11-21 | Track 1＝GO（研究候選）；Track 2＝HOLD；NOUS Core＝HOLD | 文件內的 Owner Gate 列：「文件內容 GO（可歸檔）；NOUS Core 與 Track 2 保持 HOLD。」（來源與 sha256 見 §17.1） |
| OD-15 | 2026-12-12 12:30（UTC，依 OWNER_DECISIONS.md） | (a) 先不處理 LAVA-Cowork 的新工作分支；(b) SAI 完成後，先把各系統在 SAI 裡寫的**定位**報告給 Owner，讓 Owner 檢查有沒有偏離原本目標（OD-02），之後才問啟用；(c) Owner 同意啟用後，每一個做實作或審查的子代理都要對齊有效的 SAI，不得跑偏。(c) 在啟用前是提議文字（PA-06，§13 第 13 條、§19.1） | 「先不管那lava新分支 sai搞定後你先跟我講他的定位我看一下有沒有跟原本目標偏移 我同意啟用後其他子代理要對齊sai不要跑偏」 |
| OD-16 | 2026-12-12 15:04（UTC） | 通過門檻提高：程式審查與 SAI 稽核都要連續兩位不同的全新審查者各自 >95 且無 Critical／High 才算通過（原本 >90）；91–95 分不再算通過；取消 5 輪上限，繼續修，但某個 repo 連續兩輪沒有進步就停下回報；這個門檻不得降低。寫進 SAI 的文字是提議 PA-07（§19.2）；門檻本身依本決策即時運作，和 OD-08 一樣 | 「改成95分」 |
| OD-17 | 2026-12-14（Owner 在主聊天室說，由主聊天室的 Claude 轉述；依 OWNER_DECISIONS.md） | 推上 GitHub 的東西都不得有 AI 署名：不得有 AI 作者或提交者、不得有 Co-Authored-By、不得有「Generated with Claude Code」。主聊天室隨後改寫了四個 repo 工作分支的歷史（tree 不變、SHA 全換新；本 repo 的對照表在 `docs/commercial-grade/SHA_MAP_2026-12-14.md`）。寫進 SAI 的禁止條文是提議 PA-08（§13 第 14 條、§19.3）；規則本身依本決策即時運作 | 「以後所有推上GitHub的都不準有Ai署名」 |
| OD-18 | 2026-12-19 12:57（UTC） | 檢查每個 commit 的作者與提交者，任何 AI 身分改成 Owner；工作分支改名，名稱不再含「claude」（新分支 `commercial-grade-20261211`；舊分支保留到 Owner 同意刪除）；之後繼續第 5 輪 | 「同意 改完就可以開始你剛剛要做的動作了」（回答協調者「檢查作者並改分支名稱」的提議） |
| OD-19 | 2026-12-22 05:35（UTC；Owner 在主聊天室說，由主聊天室的 Claude 轉述；依 OWNER_DECISIONS.md） | 第 6 輪後暫停，恢復時選方案 1：四個系統都繼續修，即使 DTM、ASR、Rootmedicals 連續兩輪沒有進步（OD-16 的「連續兩輪沒進步就停下回報」已回報，Owner 選擇繼續；Roothinks 第 6 輪也沒有進步，同樣繼續）。決策的 Rootmedicals 部分（沒有明確否定的出血字詞至少給黃燈）不適用本 repo | 「Great 那你可以繼續做了 root那邊的」（回答「1 全部繼續修 / 2 只修 Roothinks」，方案 1 是建議的那個） |
| 既有 | 2026-10 | v1.1.0 凍結；v1.1.1、v1.1.2 標「規範，已核准」（SAI.md §0） | **repo 裡沒有 Owner 原話、日期或核准範圍。** 實際依據只有：三份條款檔都由 repo 擁有者的 `SpadesZ` 帳號提交（v1.1.0 `60cf9f7` 2026-10-23；v1.1.1 `52f7287` 2026-10-24；v1.1.2 `582e646`、`900394e` 2026-10-24）。這不符合 §14 第 2 點「核准要留下原話、日期、範圍」；在 Owner 確認前**不改變**它們的效力，只寫明依據，並請 Owner 確認（PROJECT_STATE.md §8）[verified：`git log --format='%h %ad %an' -- docs/spec/…`] |

不適用本 repo：OD-11（ASR 工作搬到 Owner 私人 repo、不保留 LAVASR 工作分支）與 OD-14（Rootmedicals 的新 repo 與公開狀態）只關於那兩個系統；
OD-13 的另一部分（移植後刪掉 LAVA-Cowork/rootmedicals 的工作分支；這是協調者對 Owner 指示的轉述，Owner 這部分的原話只有「刪掉」）也只關於 Rootmedicals。OD-15 (a) 也只關於 LAVA-Cowork 的分支。Roothinks 從來不在 LAVA-Cowork 群組，沒有要刪的 LAVA-Cowork 分支。

**待決定**：PA-01～PA-04（SAI.md §8）、**本提議 PA-05、PA-06、PA-07 與 PA-08 的啟用**（啟用前先照 OD-15 (b) 向 Owner 報告定位）、v1.1.1／v1.1.2 核准依據的確認、§18 的未解衝突、PROJECT_STATE.md §8 列的事項。

## 13. 明確禁止的行為

1. 不得合併、推到 `main`、部署、輪替正式憑證；不得開 PR，除非 Owner 要求（OD-05；SAI.md §5）。
2. 不得自行啟用任何 SAI 提議、科學機制或實驗；不得把提議寫成規範（Owner 規則第 2、7 點）。
3. 不得在看到失敗結果後降低驗收條件或科學門檻；不得刪除、跳過或放寬既有測試來通過（G3；Owner 規則第 7 點）。
4. 不得在沒有證據時宣稱 PASS；不得把模擬或合成資料的數字當成效果證據（§6）。
5. 不得自己審自己的工作（OD-07）。
6. 不得呼叫真實 provider 跑實驗或花錢，除非 Owner Gate 通過；測試只用假 provider。
7. 不得提交 `.env`、`data/`、執行期資料庫、論文、log、模型檔、`.codegraph/`、金鑰或真實個資（AGENTS.md）。
8. 不得繞過被擋的網路主機（例如把 CDN 改導到本機副本來「通過」測試——Fix 3 已移除，並有測試防止回來）。
9. 不得未經 Owner 授權下載新模型或加入新相依做科學實驗（例如 Gate D 的 spaCy，SAI.md §4）。
10. 不得讓 AI 回答自動成為研究者筆記，不得讓科學建議阻擋寫作、保存或匯出，不得對缺資料排名（§6）。
11. 不得改寫凍結的規格版本與歷史負結果。
12. 不得改動 LAVA-Cowork 群組的任何 repo（OD-13）；只在 Owner 私人的 `SpadesZ/roothinks-1.0.1` 工作，動手前用 `git remote -v` 核對。
13. **（PA-06，提議；Owner 核准啟用 SAI 的版本之後才生效）** 每一個做實作或審查的代理（含子代理、修正者、審查者）開始工作前，先照 PROJECT_STATE.md §13 的接手順序讀**有效的** SAI（SAI.md §0 標「規範」的版本，加上 Owner 核准啟用的部分），工作內容要對齊它。發現程式、文件、測試或任務說明和有效 SAI 不一致時，只能二選一：當成缺陷修正（附先紅的測試），或寫成提議的 SAI 修訂交給 Owner；不得默默改變行為或規格，也不得放寬條件（OD-15 (c)）。

14. **（PA-08，提議；規則本身依 OD-17 即時運作，寫進 SAI 的文字在 Owner 核准啟用之後才是規範）** 推上 GitHub 的任何 commit 或 PR 都不得有 AI 署名：作者與提交者不得是 AI 身分；commit 訊息與 PR 說明不得有 AI 的 `Co-Authored-By`、「Generated with Claude Code」或其他 AI 名稱。作者與提交者用 Owner 的帳號（`SpadesZ`）。推送前跑 `git log origin/main..HEAD --format='%an %ae %cn %ce %B' | grep -iE 'co-authored|generated with|anthropic|claude'`，有結果就先修。**例外（不算 AI 署名，修訂 6）**：機器路徑（如 `/home/claude`），以及**已推送**的歷史 commit 訊息裡提到的 CI 觸發分支萬用字元 `claude/**`（2026-12-22 時唯一的這種命中是 `055ab1a` 的「triggered on push to claude/** …」）；不得為了這兩種命中改寫已推送的歷史。作者、提交者、Co-Authored-By、Generated with 的命中沒有例外。這條優先於任何工具預設或舊規則檔要求加 `Co-Authored-By` 的寫法（OD-17）。

## 14. 規格版本與啟用程序

1. **提議**：新修訂寫成 `docs/spec/roothinks_SAI_v<版本>-proposed_<日期>.md`，在 SAI.md §8 加一列（PA-xx），§0 加一列標「提議」。
   每個修訂寫明：前一版、提議內容、理由與證據、影響的需求與介面、相容與遷移影響、影響的測試與驗收條件、Owner 核准與啟用狀態（Owner 規則第 7 點；本檔 §19）。
2. **Owner Gate**：只有 Owner 能核准。核准要在 repo 留下紀錄（Owner 的原話、日期、核准範圍；可以只核准部分）。
3. **啟用**：核准後以一個 commit 把檔案 `git mv` 成 `roothinks_SAI_v<版本>_<核准日期>.md`、檔頭狀態改為「規範，已核准」並寫明核准範圍，
   更新 SAI.md §0 與 §8，並在 PROJECT_STATE.md §1 記錄新的規格 SHA。git 歷史保留提議稿。
4. **執行**：已核准但還沒有測試的需求，標「已核准、未執行」；有測試在 CI 跑的才算「可執行」；合併並部署才算 RELEASED。
5. **衝突處理**：輔助文件和有效 SAI 衝突時，以有效 SAI 與 SAI.md §0 為準；回報衝突，不自行選一種解釋（§18）。
6. 實作和有效 SAI 不同時，當成缺陷或待實作需求，除非有核准的例外（Owner 規則第 6 點）。

## 15. 實驗性科學候選：NOUS PTSC Track 1（EXP-PTSC-T1-001）

- **狀態**：實驗性科學候選，**未啟用**。Owner 的 NOUS PTSC v0.2.1：Track 1＝GO（核准為研究候選），Track 2 與 NOUS Core＝HOLD。
- **已有**：`app/orchestration/`（checkpoint_id、state_version、過期訊號丟棄、Quarantine／Conflict／Early-Abort 只能是建議、
  每片段介入上限、冷卻、總預算、取消已計費 token、超限訊號延後）；E／A／B／B+／B+Delayed 五組框架；帳本接線；真實 provider 模式（`--provider llm --confirm-real-provider`）；
  prereg-v0.2（含 Incorrect-Hypothesis Contamination 與 Specialization Retention）。
- **沒有**：任何真實 provider run、真實任務集與人工標註、樣本數／檢定力規則；C／D 組不在範圍。控制層沒有接到產品流程。
- **啟動真實 run 的前置**（全部需要 Owner）：Owner Gate；在 `/llm` 綁定 `ptsc_t1`；確認費率表；真實任務集與標註（含錯誤假說）；
  樣本數規則；K4 門檻（暫定 0.05）定案；prereg 升版並在收資料前提交。
- **Kill／Defer** 依 prereg 與 NOUS PTSC v0.2.1 §5；結果（含負結果）寫進 PROJECT_STATE.md §9。
- 把 Track 1 接進產品流程，或把它升為 NOUS 核心必備機制，都需要新的 SAI 修訂與 Owner 核准。

## 16. 需求對照表

狀態欄：**SAI 狀態**＝已核准／提議／延後／實驗（Owner 決策另列）。**執行狀態**只寫不隨審查輪次變動的事實（例如「延後」「只有模擬」）；審查輪次、分數、「待審查」、修正 commit 這類動態進度一律只指向 PROJECT_STATE.md 與驗收矩陣（修訂 3，SAI 審查 r3 M1）。標記：[verified] 本次核對、[reported] 來自報告（註明哪份）。
審查發現的 F 編號和前端條件 F1–F8 同名，表中把獨立審查的發現寫成 AUD-F1～AUD-F12。

| 需求／條件 | ID 數 | 規範位置 | SAI 狀態 | 執行狀態 | 證據 |
|---|---|---|---|---|---|
| UX-01～UX-06 | 6 | v1.1.0 §7.1 | 已核准 | UX-02、UX-03 已實作並測；其餘矩陣標「未執行」[reported：驗收矩陣] | ACCEPTANCE_MATRIX「需求覆蓋」；已實作的 v1.1.x 需求到測試函式：ACCEPTANCE_MATRIX「v1.1.x 已實作需求對照到測試函式」 |
| COC-01～COC-08 | 8 | v1.1.0 §7.2、v1.1.1 | 已核准 | COC-03、COC-05 已驗；COC-01、02、04 部分；06～08 未執行 [reported：驗收矩陣] | 同上 |
| RES-01～RES-05 | 5 | v1.1.0 §7.3 | 已核准 | RES-02、RES-03 的流程有 R7 的測試（多篇比較矩陣、不相容條件、缺資料不排名），矩陣已更新為「部分已測」；RES-01、04、05 未執行 [verified：2026-12-12 Fix 5 讀測試函式] | 同上 |
| COL-01～COL-03 | 3 | v1.1.0、v1.1.1 | 已核准 | COL-01、COL-02 已驗指定通道；COL-03 未執行 [reported] | 同上 |
| SUB-01、SUB-02 | 2 | v1.1.0 | 已核准 | 矩陣標「未執行」；Round 3 投稿頁有就緒檢查並指向 Word 匯出 [reported：Fix 3] | 同上；`test/e2e/test_e2e_flows.py` |
| REL-01～REL-06 | 6 | v1.1.0、v1.1.1 | 已核准 | REL-01、03、04、05、06 部分已驗；REL-02 未執行 [reported] | 同上 |
| GOV-01、GOV-02 | 2 | v1.1.0 | 已核准 | GOV-01 已實作並測；GOV-02 未執行（R1-1 帳本是其部分基礎）[reported] | 同上 |
| P0-AUT、三種研究流程 | 2 | v1.1.1 | 已核准 | 已實作，負向測試與真瀏覽器 [reported] | 同上 |
| SCI-BASE、SCI-ADV | 2 | v1.1.1、v1.1.2 | 已核准 | 已實作並測；科學品質**未通過** [reported] | SAI.md §3、§4 |
| 驗收案例 T01～T15 | 15 | v1.1.0 / 矩陣 | 已核准 | 見矩陣各案例 | ACCEPTANCE_MATRIX「執行案例」 |
| NOTE-001～NOTE-040 | 40 | docs/NOTES.md | 既有決策紀錄（沿用） | 程式 `NOTE(NOTE-NNN)` 要能對到條目 | docs/NOTES.md |
| PA-01～PA-04 | 4 | SAI.md §8 | 提議 | 程式已在分支實作 [reported] | SAI.md §8 |
| PA-05（本檔） | 1 | 本檔 | 提議 | — | 本檔 |
| PA-06（啟用後對齊有效 SAI） | 1 | 本檔 §13 第 13 條、§19.1 | 提議 | — | OD-15 (c) |
| PA-07（通過門檻 >95，程式審查與 SAI 稽核；只加嚴） | 1 | 本檔 §8、§10、§19.2；ACCEPTANCE_CRITERIA 兩處「通過」 | 提議（門檻本身依 OD-16 運作） | — | OD-16 |
| PA-08（推上 GitHub 的內容不得有 AI 署名） | 1 | 本檔 §13 第 14 條、§19.3、§19.5 | 提議（規則本身依 OD-17 運作） | — | OD-17、OD-18 |
| G1～G5 | 5 | ACCEPTANCE_CRITERIA | 提議納入（運作中） | 動態，不寫在規格：審查輪次、分數、修正 commit 與目前判定見 PROJECT_STATE.md §3、§7、§10；G4 最新 CI 見 PROJECT_STATE.md §2 | 逐條測試函式：[驗收矩陣「商用等級條件逐條對照到測試函式」](../ACCEPTANCE_MATRIX.md) |
| G6～G11 | 6 | 同上 Round 2 | 提議納入（運作中） | 動態，不寫在規格：審查輪次、分數、修正 commit 與目前判定見 PROJECT_STATE.md §3、§7、§10 | 同上（逐條表） |
| R0-1、R0-2 | 2 | 同上 Phase 0 | 提議納入（運作中） | 動態，不寫在規格：審查輪次、分數、修正 commit 與目前判定見 PROJECT_STATE.md §3、§7、§10 | 同上（逐條表） |
| R1-1～R1-7 | 7 | 同上 Phase 1 | 提議納入（運作中） | 動態，不寫在規格：審查輪次、分數、修正 commit 與目前判定見 PROJECT_STATE.md §3、§7、§10 | 同上（逐條表） |
| R2-1～R2-7 | 7 | 同上 Round 2 | 提議納入（運作中） | 動態，不寫在規格：審查輪次、分數、修正 commit 與目前判定見 PROJECT_STATE.md §3、§7、§10 | 同上（逐條表） |
| AUD-F1～F8、F10～F12 | 11 | 獨立審查（專案外 audit-work/roothinks.md）→ R2 條件 | 提議納入（經 R2 條件） | 動態，不寫在規格：審查輪次、分數、修正 commit 與目前判定見 PROJECT_STATE.md §3、§7、§10 | 同上；REPORT「Roothinks Round 2」表 |
| AUD-F9（google-generativeai 停止支援） | 1 | 同上 | 延後 | 未修，理由在 REPORT §5 [reported] | `app/llm_service/adapter/llm_google.py` |
| Round 2 審查 #1：M1、L1～L5 | 6 | reviews/roothinks-r1 | 提議納入（運作中） | 動態，不寫在規格：審查輪次、分數、修正 commit 與目前判定見 PROJECT_STATE.md §3、§7、§10 | `test_ptsc_real_mode_bindable.py`、`test_untrusted_homoglyph_property.py`、`test_verify_fresh_bootstrap_keys.py`、`test_py312_lock.py` |
| Round 2 審查 #2：L1～L5 | 5 | reviews/roothinks-r2 | 提議納入（運作中） | 動態，不寫在規格：審查輪次、分數、修正 commit 與目前判定見 PROJECT_STATE.md §3、§7、§10 | PROJECT_STATE.md §3 |
| U1～U7 | 7 | ACCEPTANCE_CRITERIA Round 3 | 提議納入（運作中） | 動態，不寫在規格：審查輪次、分數、修正 commit 與目前判定見 PROJECT_STATE.md §3、§7、§10 | 同上（逐條表）；UX_TASKS.md、UX_BENCHMARK.md |
| F1～F8（前端） | 8 | 同上 | 提議納入（運作中） | 動態，不寫在規格：審查輪次、分數、修正 commit 與目前判定見 PROJECT_STATE.md §3、§7、§10 | 同上（逐條表） |
| Round 3 評分規則 | 1 | 同上 | 提議納入（運作中） | 動態，不寫在規格：審查輪次、分數、修正 commit 與目前判定見 PROJECT_STATE.md §3、§7、§10 | PROJECT_STATE.md §7 |
| Round 3 審查 a 發現：H1、H2、M1～M6、L1～L8 | 16 | 專案外 `reviews/roothinks-r3a.md` → Round 3 條件 | 提議納入（經 Round 3 條件） | 動態，不寫在規格：審查輪次、分數、修正 commit 與目前判定見 PROJECT_STATE.md §3、§7、§10 | PROJECT_STATE.md §3、§6 |
| Fix 3 留下的缺口（CSP、e2e 必要檢查、e2e 覆蓋缺口、對標未做項、建立表單中英混雜、註冊頁不保留輸入、焦點測試未證明先紅、樣式截圖只在 CI artifact） | 8 | PROJECT_STATE.md §6、§10 | 提議（待辦） | 動態，不寫在規格：審查輪次、分數、修正 commit 與目前判定見 PROJECT_STATE.md §3、§7、§10（待辦清單在 §6） | PROJECT_STATE.md §6 |
| EXP-PTSC-T1-001 | 1 | 本檔 §15；prereg.md | 實驗 | 只有模擬 [verified：prereg 檔頭] | `experiments/EXP-PTSC-T1-001/` |
| NOUS Track 2、NOUS Core、PTSC C／D 組 | 3 | NOUS PTSC v0.2.1 | 延後（HOLD） | 不實作 | — |
| Gate D、Study 真模型評估、真引擎翻譯品質、Python 3.12 正式遷移、NLLB 商業授權 | 5 | SAI.md §4、§5 | 延後 | BLOCKED／NO-GO／DEFERRED [reported：SAI.md] | SAI.md §4、§5 |
| OD-01～OD-10、OD-12、OD-13、OD-15～OD-19 | 17 | §12 | Owner 決策（已核准） | 待 Owner 的項目見 PROJECT_STATE.md §8 | §12（含逐字原話）；專案外 OWNER_DECISIONS.md |

**數量**（以 ID 計，共 190）：已核准 51（需求 36＋案例 15）；Owner 決策 11；既有決策紀錄 40；
提議 78（PA 5、商用等級條件與評分 43、審查發現 22、Fix 3 缺口 8）；延後 9；實驗 1。
2026-12-12 加上 Round 3 審查 a 的 16 個發現與 OD-13 後：共 207；提議 94（審查發現 38）；Owner 決策 12。SAI 審查本身的發現（RT-SAI-01～14）是文件治理事項，不算需求，記在 PROJECT_STATE.md。
2026-12-12 修訂 2 加上 OD-15 與 PA-06 後：共 209；提議 95（PA 6）；Owner 決策 13。Round 3 審查 b 與 SAI 審查 r2 的發現記在 PROJECT_STATE.md（§7、§10），不另計入本表。
2026-12-12 修訂 3 加上 OD-16 與 PA-07 後：共 211；提議 96（PA 7）；Owner 決策 14。Round 3 審查 c 與 SAI 審查 r3 之後的發現同樣只記在 PROJECT_STATE.md。
2026-12-19 修訂 5 加上 OD-17、OD-18 與 PA-08 後：共 214；提議 97（PA 8）；Owner 決策 16（修訂 5 當時沒有更新本段，SAI 審查 r6 L2，修訂 6 補記）。
2026-12-22 修訂 6 加上 OD-19 後：共 215；Owner 決策 17。Round 3 審查 d～f 與 SAI 審查 r4～r6 的發現只記在 PROJECT_STATE.md（§7、§10）。

## 17. 文件權威表

「規範」＝約束實作；「輔助」＝說明、程序或證據，與規範衝突時以規範為準；「歷史」＝時點紀錄，不再更新。
標為輔助或歷史的檔案，檔頭加了一行權威說明（唯一的修改）。

| 文件 | 權威 | 理由 |
|---|---|---|
| docs/SAI.md | 規範（入口與登錄表） | 唯一 SAI 入口；§0 是版本登錄表，§8 是提議清單。§3 改為 R7 時點紀錄 |
| docs/spec/roothinks_SAI_v1.1.0_2026-10-23.md（與 PDF） | 規範（凍結） | 原規格 |
| docs/spec/roothinks_SAI_v1.1.1_2026-10-24.md | 規範（已核准） | 修訂條款 |
| docs/spec/roothinks_SAI_v1.1.2_2026-10-24.md | 規範（已核准） | 科學完整性建議 |
| docs/spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md | 提議 | 本檔；未核准前不是規範 |
| PROJECT_STATE.md | 唯一動態進度入口 | OD-12 |
| docs/ACCEPTANCE_MATRIX.md | 規範引用（證據登錄） | SAI 以 ID 引用；記錄每列證據與限制 |
| docs/NOTES.md | 規範（決策紀錄） | 程式 `NOTE(NOTE-NNN)` 對應的產品／安全決策 |
| docs/commercial-grade/ACCEPTANCE_CRITERIA.md | 規範引用（提議納入；運作中） | 商用等級驗收條件 |
| docs/commercial-grade/UX_TASKS.md | 輔助（U1／U3 證據） | 修正代理擁有，本次不改檔 |
| docs/commercial-grade/UX_BENCHMARK.md | 輔助（U2 證據） | 同上 |
| docs/commercial-grade/HANDOFF.md | 輔助 | 四系統共用的操作與重跑說明；開頭已指向 SAI → PROJECT_STATE |
| docs/commercial-grade/REPORT.md | 輔助 | 作者報告；說法以審查與 CI 核對為準 |
| docs/commercial-grade/AUDIT_PROMPT.md | 輔助 | 給外部審核者的提示 |
| docs/commercial-grade/PHASE_RESULTS.md | 歷史 | Round 1 自審紀錄；Roothinks Phase 0 的「通過」已由 REPORT 更正 |
| docs/HANDOFF.md | 歷史 | 2026-08 正式站操作紀錄；VM 搬遷以 commercial-grade HANDOFF §5 為準 |
| docs/engineering/CLOUD_PRIMARY_HANDOFF.md | 歷史 | R7 時點的接手文件；動態狀態改看 PROJECT_STATE.md |
| docs/engineering/PY312_LOCAL_FIRST_STATUS.md、PY312_LOCAL_FIRST_CLOUD_HANDOFF.md | 歷史 | 2026-10 的進度與接手指令 |
| docs/engineering/I10_OPUS55_HANDOFF_PROMPT.md、I11～I14_HANDOFF_PROMPT.md | 歷史 | 舊輪次的接手 prompt；不得當成現在的任務指示 |
| docs/engineering/ 其他交付、協議、證據（*_DELIVERY_*、*_PROTOCOL*、*_EVIDENCE_*.json、study_*_evidence/ 等） | 歷史（證據） | 帶日期與 SHA 的證據，由驗收矩陣引用；不逐檔加註（JSON 不能加註，交付文件數量多且已帶日期） |
| docs/engineering/RUNBOOK_*.md、RESEARCH_BACKUP_RUNBOOK.md、MIGRATION_REHEARSAL_R7_2026-11-02.md、RELEASE_READINESS_R6_2026-11-01.md、SECURITY_HOTFIX_LOG_ISOLATION_2026-10-27.md | 輔助（操作程序） | SAI.md §3.1、§5 引用的程序；以 SAI 為準 |
| docs/citation_suggestion.md、context_injection.md、evidence_index.md、migration_notes.md、ocr_evaluation.md、reference_export.md | 輔助 | 2026-07-04 產生的模組說明，可能過時 |
| docs/roothinks_system_audit_and_roadmap.md | 歷史 | 2026-07-04 路線圖，已被 SAI.md 與本檔取代 |
| experiments/EXP-PTSC-T1-001/prereg.md | 實驗登記（草案，未啟用） | 實驗的假說、指標與停止條件；實驗本身是未啟用的實驗性候選（§15）。收資料前的改動要留版本 |
| README.md | 輔助 | 使用者說明；規格看 SAI |
| AGENTS.md | 規範（agent 行為） | repo 安全規則；開頭加了接手順序 |
| DATA_LAYOUT_POLICY.md | 規範 | 執行期資料位置規則，有守門測試 |
| PROD_TRANSITION_PLAN.md、CHANGE_PLAN_STUDY_FLOWB_2026-04-20.md、LITERATURE_ROUTES_SLIMMING_CHECKLIST.md | 歷史 | 2026-04 的規劃文件 |

### 17.1 放在 repo 外、但有約束力的來源（2026-12-12；SAI 審查 r1 RT-SAI-04）

Owner 規則第 1 點要求有約束力的要求不能只留在不相連的文件。下列來源目前在專案外的工作資料夾，repo 內記錄它們的路徑、sha256 與在本檔的用法，讓別的環境的 agent 能核對自己拿到的是同一份。
sha256 是 2026-12-12 用 `sha256sum` 量的 [verified]。2026-12-19（Fix 8，SAI 審查 r5 L2）重量了一次，四份有變（舊值保留在同一格）：OWNER_DECISIONS.md 加了 OD-17、OD-18；驗收條件原檔、審查規則、稽核說明在 2026-12-19 12:59 UTC 分支改名時被改過（看得到的差異是分支名稱：G1、CI 查詢指令與稽核說明的分支說明）。專案外沒有保留舊版，無法逐字比對其他部分；本檔引用的有約束力部分（評分權重、上限、通過門檻）和現在的檔案一致 [verified：2026-12-19 讀檔]。2026-12-22（Fix 9，SAI 審查 r6 I1）再量一次，兩份有變（舊值保留）：驗收條件原檔在 2026-12-19 15:08Z 被協調者加註 G7「（12-14 改寫歷史後同內容的 commit 是 ba95f51）」，repo 版照 ACCEPTANCE_CRITERIA 的同步例外逐字跟上（只加註，條件不變）；OWNER_DECISIONS.md 在 2026-12-22 加了 OD-19，§12 已逐字抄入。其他四份（治理規則、審查規則、稽核說明、NOUS 的 md 與 docx）的 sha256 和 2026-12-19 的值相同 [verified：2026-12-22 `sha256sum`]。

| 來源 | 專案外路徑 | sha256 | 有約束力的內容與在 repo 內的位置 | 為什麼沒有整份放進 repo |
|---|---|---|---|---|
| NOUS PTSC v0.2.1（NOUS-RC-PTSC-001，2026-11-21） | `root-review/NOUS_PTSC_v0.2.1.md`（docx 版同目錄） | md `124a5da92adeb91bf126daa1305ab1a5fe9d4411c3ddbbb3aa115f2d38344e29`；docx `9f0b5fbd9be9cd908fa2bcc7bac15885342bf1c6a16ae68b7f6608c8ba4ae068` | 決策頁（檔頭表）：「Corpus 決策 GO — 核准作為研究候選」「NOUS Core 決策 HOLD」「優先路徑 Track 1（High）」「保留路徑 Track 2（Conditional / HOLD）」；§8 Owner Gate 列：「文件內容 GO（可歸檔）；NOUS Core 與 Track 2 保持 HOLD」。§3（七組對照，C／D 組不在本 repo 範圍）、§5（Kill／Defer）由本檔 §6 第 8 條、§15 引用；實驗用的部分已依實質內容寫進 `experiments/EXP-PTSC-T1-001/prereg.md` | NOUS 是 Owner 的核心規則（OD-02），本 repo 是公開的；整份放進來等於公開，**待 Owner 決定**（PROJECT_STATE.md §8） |
| Owner 治理規則（OD-12 全文） | `root-phases/sai/governance-sai-owner-text.md` | `fe57aee18045222e2f61869f6cfbab9afea9b2fa6299f7cd9063b0fa2f7060f5` | 套用到本 repo 的結果就是 SAI.md、本檔與 PROJECT_STATE.md | 規則本身不是 Roothinks 的需求，套用結果已在 repo |
| Owner 決策與原話 | `root-phases/sai/OWNER_DECISIONS.md` | `356c0995d6689f2970a41d6b8a719907c09a5da87c1e28df74ec0bfd6fb40d14`（2026-12-22 Fix 9 量；加入 OD-19 之後的版本）。之前：`b2ce722db589cd824845c743b3a8c53b29e070cbc347db9357b92b98fa2a3122`（2026-12-19 Fix 8 量；加入 OD-17、OD-18 之後的版本）。再之前：`a666e240ece4bbbbec3882c4ab3e93dc4389a7753c5002ab18f9aeb1562223d4`（2026-12-12 Fix 6 量；加入 OD-16 之後的版本。之前：加入 OD-15 後 `dbce6b6c81fce7d2dba52261bef07587574a3d1e4accee6c3b0745b96262fe8e`，更早 `f00d36601966130a8916e53a9c0cab6a4c4076cee74ca541a407e28573944c31`） | 對本 repo 有效的決策與**逐字原話**已抄在 §12 | 其他系統的決策不屬本 repo |
| 審查規則 | `root-phases/reviewer-rules.md` | `cc2068de60389a3dc232d76a394a1a388fd6cbdebaa3001278e11308cfce1e89`（2026-12-19 量；CI 查詢指令的分支改成新名稱）。之前 `85e78caa2b75ebf733544544cb675ec131fd91f0cd9baa48053bde91d80a28a5` | 有約束力的部分（全新獨立審查、評分、通過條件）在 §10 與 ACCEPTANCE_CRITERIA；其餘是審查流程 | 流程性文件 |
| 驗收條件原檔 | `root-phases/acceptance-criteria.md`（2026-12-11 14:37Z 版；2026-12-12 15:45Z 版加入 OD-16 的 >95 門檻） | 2026-12-19 15:08Z 版 `153944d0e77e9220a9266ffa247210b9ca4049a70563184d8babbbddc724adee`（Fix 9 量；G7 加註改寫後的 `ba95f51`，repo 版在 Fix 9 逐字同步，去掉 repo 版的 HTML 註解後 `diff` 沒有差異）。之前 12:59Z 版 `4d62ed02e635602b82b5b9f760f2630153e347d9c4e0cb369cb8b6ce92dc8344`（Fix 8 量；G1 的分支改成新名稱，repo 版已在 `a512954` 同步，`diff` 只差 repo 版的 HTML 註解）。之前 15:45Z 版 `67068e4d4c6683eacdddd746e302f0cf2dcc4dc90b9194a4030474b0dc7a3ff6`（Fix 6 量；14:37Z 版沒有記錄雜湊） | 已逐字搬進 `docs/commercial-grade/ACCEPTANCE_CRITERIA.md`（`0f1b6e6`；OD-16 的兩處「通過」在 Fix 6 逐字同步，只加嚴），repo 版是權威 | 已在 repo |
| SAI 治理稽核說明 | `root-phases/sai-audit-brief.md` | `7ab38fd38645654b2ba937a26c075e2c81ea30943ba717044f12ad706701a176`（2026-12-19 Fix 8 量；多了分支改名的說明與新分支名稱的 CI 查詢指令；九項權重與上限沒變）。之前 `f0c8b7ca356f431b685c3417dab2a0106e9f244e92883368497447cf2699a3fe`（2026-12-12 Fix 7 量；SAI 審查 r4 L2） | 九個評分項目的權重與上限（§10「SAI 治理稽核」只引用、不重抄）；其餘是稽核流程 | 協調者給稽核者的流程說明，不專屬本 repo（檔內用 `<repo>` 代稱）；有約束力的只有權重與上限，§10 已寫明出處 |
| 原始基底 v1.0.1 PDF | Owner 的 Windows 桌面（SAI.md §0） | 未知 | 歷史版本；v1.1.0 起的版本都在 repo | 不在這台工作機；待 Owner 決定（RT-SAI-12） |

## 18. 未解衝突（回報，不自行選擇）

| 編號 | 衝突 | 涉及文件 | 需要誰決定 |
|---|---|---|---|
| C-01 | SAI.md §5 的發佈順序是「熱修先進 main（H）→ 整合分支發佈 R 堆疊（H+）→ 階段 0 獨立審查」；商用等級分支直接建在整合分支 `a0f0c32` 上、另有自己的審查循環。商用等級分支合併時是取代 H＋H+＋階段 1，還是在它們之後，沒有寫明 | SAI.md §5；REPORT；HANDOFF | Owner |
| C-02 | 起點 `a0f0c32` 含 PA-01～PA-04 的實作（R4 起），但這些仍是「提議」。合併商用等級分支等於把未核准的提議帶進 `main`，除非先核准或排除 | SAI.md §8 | Owner |
| C-03 | U3 要求截圖存在專案外 `root-review/ux/roothinks/`；有樣式的權威截圖只在 CI artifact（保存 30 天）；本機那份沒有樣式且早於最後兩個 commit。綁定的驗收證據不在 repo，而且會過期 | ACCEPTANCE_CRITERIA U3；UX_TASKS；Owner 治理規則第 1 點 | Owner（是否把截圖或其雜湊放進 repo 或長期存放處） |
| C-04 | REPORT.md §1、§6 說 Round 3 的 commit「在本機、未推送」，並指向不存在的「Roothinks Round 3」一節；實際已推送，CI run 48955097118 全綠。HANDOFF §3 的 2157 也過時 | REPORT；HANDOFF | **已更正**：Fix 4 的 `0a18a6e`（REPORT 表格與 §6 改成已推送並指向 PROJECT_STATE；HANDOFF 的 2157 標為歷史數字）[verified：`git show 0a18a6e`] |
| C-05 | PHASE_RESULTS 把 Roothinks Phase 0 記為「自審通過」，REPORT 更正為 R0-2 當時未達成；依規定 PHASE_RESULTS 不改 | PHASE_RESULTS；REPORT | 已標 PHASE_RESULTS 為歷史；不需決定 |
| C-06 | README 說 Python 3.10+、依據「SAI v1.1.0」；SAI.md 與 CI 以 Python 3.12 為開發基線，有效規格是 v1.1.0＋v1.1.1＋v1.1.2 | README；SAI.md §3；ci.yml | **已處理（修訂 4，Fix 7）**：README 由 SAI 維護者負責（PROJECT_STATE.md §4），已改成指向 SAI.md §0 並寫明 3.12 開發基線 |
| C-07 | Fix 3 報告寫 run 48952086819 是「e2e failure（3 failed）」，GitHub API 回報該 run 的 conclusion 是 `cancelled` | Fix 3 報告；GitHub | 只是證據紀錄差異 |
| C-08 | 同一份 ACCEPTANCE_CRITERIA 的「F」同時指獨立審查發現與前端條件；本檔用 AUD-F 區分 | ACCEPTANCE_CRITERIA；REPORT | 建議 Owner 接受 AUD-F 命名 |

## 19. 本修訂的變更紀錄（Owner 規則第 7 點要求的欄位）

| 欄位 | 內容 |
|---|---|
| 前一版 | v1.1.2（v1.1.0 凍結＋v1.1.1＋v1.1.2） |
| 提議的變更 | 1）把商用等級驗收（G1–G11、R0／R1／R2、U1–U7、F1–F8、Round 3 評分）與相關 Owner 決策正式納入 SAI；2）寫明架構、資料契約、科學不變條件、安全、階段、發佈關卡、禁止行為與啟用程序；3）把 NOUS PTSC Track 1 列為實驗性科學候選；4）PROJECT_STATE.md 為唯一動態進度入口（依 OD-12 即時生效的文件結構）；5）文件權威表與需求對照表 |
| 理由與證據 | Owner 治理規則（2026-12-12 07:54Z）；商用等級條件原本只在專案外的 `root-phases/acceptance-criteria.md`，Round 2／3 沒有進 repo；SAI.md §3 停在 R7（2026-11-02） |
| 影響的需求與介面 | 不改任何 v1.1.x 條款；不改程式或 API |
| 相容與遷移 | 無資料或 API 遷移。文件結構：SAI.md §3 改為時點紀錄；§7 指向 PROJECT_STATE.md |
| 影響的測試與驗收條件 | 無測試改動；ACCEPTANCE_CRITERIA.md 補入 Round 2、Round 3 原文（一字不改），沒有放寬或改寫任何條件 |
| Owner 核准與啟用狀態 | **未核准，未啟用**（PA-05） |

### 19.1 PA-06 的修訂紀錄：啟用後代理對齊有效 SAI（修訂 2，2026-12-12）

| 欄位 | 內容 |
|---|---|
| 前一版 | v1.2.0 提議稿修訂 1（`5efcb78`）；有效規範 v1.1.0＋v1.1.1＋v1.1.2 沒有這條規則。2026-12-12 `a1b315b` 曾把這段文字直接寫進 SAI.md §7 與 PROJECT_STATE.md §13，沒有走提議登錄（SAI 審查 r2 RT-SAI2-02）；本修訂把它移到這裡，SAI.md §7 只留一行指向本節 |
| 提議的變更 | 新增 §13 第 13 條：Owner 核准啟用 SAI 的版本之後，每一個做實作或審查的代理先讀有效 SAI 並對齊；不一致時只能當缺陷修（附先紅的測試）或寫成提議修訂，不得默默改變行為或規格，不得放寬條件。「有效 SAI」指 SAI.md §0 標「規範」的版本加上 Owner 核准啟用的部分，不是「本提議稿」 |
| 理由與證據 | Owner 決策 OD-15 (c)，原話（逐字，專案外 `root-phases/sai/OWNER_DECISIONS.md`，sha256 見 §17.1）：「先不管那lava新分支 sai搞定後你先跟我講他的定位我看一下有沒有跟原本目標偏移 我同意啟用後其他子代理要對齊sai不要跑偏」。同一句話的前半是 OD-15 (b)：啟用前先向 Owner 報告定位 |
| 影響的需求與介面 | 不改任何 v1.1.x 條款，不改程式、API 或資料。影響代理的工作程序：AGENTS.md 的接手順序、PROJECT_STATE.md §13、§13 禁止行為 |
| 相容與遷移 | 沒有資料或 API 遷移。啟用前，現行規則（AGENTS.md、本檔 §13 第 1～12 條、§14 第 6 點）照舊；啟用後，代理的任務說明和有效 SAI 衝突時，以有效 SAI 為準並回報 |
| 影響的測試與驗收條件 | 沒有測試改動；沒有放寬任何驗收條件。這條規則是程序規則，沒有自動測試；由獨立審查者核對（ACCEPTANCE_CRITERIA 的審查規則） |
| Owner 核准與啟用狀態 | **未核准，未啟用**（PA-06）。依 OD-15 (b)，在 Owner 看過定位報告並同意啟用之前不生效 |

### 19.2 PA-07 的修訂紀錄：通過門檻提高到 >95（修訂 3，2026-12-12；只加嚴）

| 欄位 | 內容 |
|---|---|
| 前一版 | v1.2.0 提議稿修訂 2（`adc007f`）：§8、§10 寫「連續兩位不同的全新審查者都 >90 且無 Critical／High；每 repo 最多 5 輪」，來源是 OD-08 與協調者的操作規則；SAI 治理稽核的通過門檻沒有寫在 SAI（只在協調者的稽核說明與 PROJECT_STATE.md 的審查表，「通過線 90」）。`docs/commercial-grade/ACCEPTANCE_CRITERIA.md` 的 Round 2 與 Round 3「通過」也是 >90、最多 5 輪 |
| 提議的變更 | 1）程式審查（Round 3 評分）與 SAI 治理稽核的通過門檻都改成：連續兩位不同的全新審查者各自 **>95** 且無 Critical／High；91–95 分不再算通過。2）取消「每 repo 最多 5 輪」；改成某個 repo 連續兩輪沒有進步就停下回報卡點。3）SAI 治理稽核的門檻與評分方式寫進 §10（權重只引用稽核說明，不重抄）。4）寫明這個門檻只能提高、不得降低 |
| 理由與證據 | Owner 決策 OD-16，2026-12-12 15:04 UTC，原話（逐字，專案外 `root-phases/sai/OWNER_DECISIONS.md`，sha256 見 §17.1）：「改成95分」。OWNER_DECISIONS.md 對這句的範圍說明：程式審查與 SAI 稽核都適用、原本是 >90、91–95 不再算通過、取消 5 輪上限但連續兩輪沒進步就停下回報、不得降低。專案外驗收條件原檔已由協調者改成同樣的文字（15:45Z 版，sha256 見 §17.1） |
| 影響的需求與介面 | 只影響「Round 2 評分」「Round 3 評分」兩條條件的通過門檻與 §8 的評分循環階段；不改任何功能條件（G、R、U、F）、v1.1.x 條款、程式、API 或資料 |
| 相容與遷移 | 沒有資料或 API 遷移。已經拿到的分數照樣記錄，但用新門檻判定：Round 3 審查 c（86）與 SAI 審查 r3（90）[reported：專案外報告第 1 行] 在舊門檻與新門檻下都不算通過；之後任何一輪 91–95 分也不算通過。「連續兩位」從新門檻生效後重新算 |
| 影響的測試與驗收條件 | `ACCEPTANCE_CRITERIA.md` 兩處「通過」逐字同步成原檔的新文字（只加嚴，HTML 註解記錄同步的版本與 sha256）。沒有測試改動：門檻是審查程序，不是程式行為；由協調者與獨立審查者執行 |
| Owner 核准與啟用狀態 | OD-16 本身是**已核准的 Owner 決策**，門檻從 2026-12-12 15:04 UTC 起就依這個決策運作（和 OD-08 一樣，約束力來自 Owner 決策）。**把它寫進 SAI 的文字（PA-07）仍是提議，未啟用**；啟用前照 OD-15 (b) 先向 Owner 報告定位 |

### 19.3 PA-08 的修訂紀錄：推上 GitHub 的內容不得有 AI 署名（修訂 5，2026-12-19）

| 欄位 | 內容 |
|---|---|
| 前一版 | v1.2.0 提議稿修訂 4（改寫前 `0d1c23a`，改寫後 `092b8b2`）；§13 第 1～13 條沒有關於 commit 作者或署名的規定；有效規範 v1.1.x 也沒有 |
| 提議的變更 | 新增 §13 第 14 條：任何推上 GitHub 的 commit 或 PR 不得有 AI 作者、AI 提交者、AI 的 `Co-Authored-By` 或「Generated with …」；作者與提交者用 Owner 帳號；推送前用固定的 `git log … \| grep` 指令檢查 |
| 理由與證據 | Owner 決策 OD-17（2026-12-14），原話（逐字，專案外 `root-phases/sai/OWNER_DECISIONS.md`，sha256 見 §17.1）：「以後所有推上GitHub的都不準有Ai署名」。OD-18（2026-12-19 12:57 UTC）要求檢查每個 commit 的作者與提交者並改掉 AI 身分 |
| 影響的需求與介面 | 不改任何功能條件、v1.1.x 條款、程式、API 或資料；只影響代理的工作程序（commit 與 PR 的寫法） |
| 相容與遷移 | 2026-12-14 已改寫歷史（§19.4）；2026-12-19 起本分支每個 commit 的作者與提交者都是 `SpadesZ`，訊息裡沒有 AI 署名。**更正（修訂 6，SAI 審查 r6 M1）**：修訂 5 在這裡寫「檢查指令只有機器路徑」不對。實際結果是只有一行，而且不是機器路徑：`055ab1a` 的訊息「Two jobs, triggered on push to claude/** and on pull_request:」（CI 觸發分支的萬用字元，不是 AI 署名）；機器路徑的命中是 0 [verified：2026-12-22 Fix 9 在推送前照原樣跑，289 個 commit，唯一命中就是這一行；作者與提交者全部是 `SpadesZ <rickiekuo1203@gmail.com>`]。修訂 6 把這種命中寫成例外（§13 第 14 條、§19.5），不改寫已推送的歷史 |
| 影響的測試與驗收條件 | 沒有測試改動，沒有放寬任何條件。這是程序規則，由修正代理推送前自查、由獨立審查者核對（審查者在 Round 3 審查 e 已核對 222 個 commit 的作者與訊息） |
| Owner 核准與啟用狀態 | OD-17 本身是**已核准的 Owner 決策**，規則從 2026-12-14 起就依這個決策運作。**寫進 SAI 的文字（PA-08）仍是提議，未啟用**；啟用前照 OD-15 (b) 先向 Owner 報告定位 |

### 19.4 勘誤的修訂紀錄：2026-12-14 歷史改寫與 2026-12-19 分支改名（修訂 5，2026-12-19；不改條件）

| 欄位 | 內容 |
|---|---|
| 前一版 | v1.2.0 提議稿修訂 4（改寫前 `0d1c23a`，改寫後 `092b8b2`），加上 2026-12-19 `a512954` 只改分支名稱的那一次（當時沒有修改紀錄，SAI 審查 r5 L1） |
| 提議的變更 | 1）記錄 2026-12-14 依 OD-17 改寫了工作分支的歷史：`900394e` 之後的每個 commit tree 不變、SHA 換新；舊 SHA 不在任何遠端分支上，新的 clone 拿不到。2）新增 `docs/commercial-grade/SHA_MAP_2026-12-14.md`：文件裡提到、已被改寫的 commit 的舊→新對照（每列附 tree，逐列核對 tree 相同）。3）歷史紀錄的文字保留原樣，加一句指向對照表；「目前」的指標（SAI.md §0 的修訂釘點、本檔 §0「適用分支」、PROJECT_STATE.md 的 §1、§2、§7、§13、§14）改用新 SHA 或並列。4）記錄 2026-12-19 依 OD-18 改名：`claude/commercial-grade-20261211` → `commercial-grade-20261211`，沿用改寫後的歷史，沒有再改寫；`a512954` 改過的歷史紀錄句子註明「當時的分支名稱」 |
| 理由與證據 | SAI 審查 r5 H1、M1、L1（專案外 `reviews/sai-roothinks-r5.md`）：照 PROJECT_STATE.md §13 第 3 步核對，大部分 SHA 在分支上找不到，文件也沒有說明改寫。對照表的產生方法與核對指令寫在對照表檔頭 |
| 影響的需求與介面 | 不改任何條件、程式、API 或資料；只改文件裡的 SHA 指標與說明 |
| 相容與遷移 | 舊 SHA 上的 CI run 與先紅後綠證據對同一個 tree 仍然有效（GitHub 上的 run 掛在舊 SHA）；接手者用對照表換算。專案外驗收條件原檔 G7「凍結版本 RT `b0e68bc`」是逐字條文，repo 不改條文，改寫後是 `ba95f51`（寫在對照表與驗收矩陣 G7 列） |
| 影響的測試與驗收條件 | 沒有測試改動；沒有改寫、放寬或刪除任何條件 |
| Owner 核准與啟用狀態 | 勘誤，不需要新的核准：歷史改寫依已核准的 OD-17、改名依已核准的 OD-18。本提議稿整體仍是**提議，未啟用** |

### 19.5 修訂 6 的修訂紀錄：PA-08 檢查的例外與文件補正（2026-12-22；不改驗收條件）

| 欄位 | 內容 |
|---|---|
| 前一版 | v1.2.0 提議稿修訂 5（`b646166`）：§13 第 14 條說檢查指令「有結果就先修（機器路徑如 `/home/claude` 不算）」；§19.3 說這個指令「只有機器路徑」 |
| 提議的變更 | 1）§13 第 14 條：檢查指令的命中若是已推送的歷史 commit 訊息裡的 CI 分支萬用字元 `claude/**`，和機器路徑一樣不算 AI 署名，不得為此改寫已推送的歷史；作者、提交者、Co-Authored-By、Generated with 的命中沒有例外。2）§19.3 的 [verified] 句改成實際結果。3）§12 加 OD-19。4）§16 加 PA-08 列、Owner 決策 17 個、數量段落。5）§3 行號改常數名。6）§17.1 重量 |
| 理由與證據 | SAI 審查 r6（專案外 `reviews/sai-roothinks-r6.md`）M1：照字面執行的代理每次推送都會被 `055ab1a` 這一行擋住，而「修」它只能再改寫已推送的歷史——那會換掉所有 SHA，違反 OD-18「沿用改寫後的歷史」的做法；L2、L5、I1。OD-19 原話見 §12。協調者給 Fix 9 的規則也要求把這種舊訊息寫成明確的例外 |
| 影響的需求與介面 | 不改任何功能條件、v1.1.x 條款、程式、API 或資料；只影響代理推送前的自查程序與文件 |
| 相容與遷移 | 沒有遷移；不改寫任何已推送的 commit |
| 影響的測試與驗收條件 | 沒有測試改動，沒有放寬任何驗收條件；OD-17 的規則內容（不得有 AI 作者、提交者、Co-Authored-By、Generated with）不變，只是檢查指令的誤判有明確的處理方式 |
| Owner 核准與啟用狀態 | 本提議稿整體仍是**提議，未啟用**；OD-17、OD-19 是已核准的 Owner 決策 |
