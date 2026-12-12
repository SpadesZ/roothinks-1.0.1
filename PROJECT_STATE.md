# Roothinks 專案狀態（PROJECT_STATE）

> 這是 Roothinks **唯一的動態進度入口**（Owner 治理規則 OD-12，2026-12-12）。規格不寫在這裡：規格看 [docs/SAI.md](docs/SAI.md)。
> 每次重大的實作、研究、審查、整合或 Owner 決策之後都要更新本檔。
>
> 標記：**[verified]** 本次親自核對（附指令或證據）；**[reported]** 來自報告（註明哪份）；**[assumed]** 推定；**[proposed]** 提議；**[unknown]** 不知道。
> 沒有證據不寫 PASS。測試數字不手抄，連到 CI 紀錄或報告。
>
> 為什麼選本檔、不用 SAI.md §3：SAI.md §3 停在 R7（2026-11-02），而且規格和進度混在同一檔，每次更新進度都會改到規格檔的 SHA。
> 現在規格（SAI.md）與進度（本檔）分開，SAI.md §3 留作 R7 時點紀錄，並在檔頭指向這裡。只有一個進度入口。

## 1. 有效 SAI 版本、啟用狀態與規格 SHA

- **有效規格**：SAI v1.1.0（凍結）＋ v1.1.1 ＋ v1.1.2（已核准），入口 [docs/SAI.md](docs/SAI.md) §0 [verified：讀 SAI.md §0]。
- **規格 SHA**：`docs/spec/` 與 `docs/SAI.md` 的規格內容最後變更在 `a0f0c32` [verified：`git log -1 --format=%h -- docs/spec`]；
  blob：v1.1.0 `0650fc330713`、v1.1.1 `46c4b75d98bc`、v1.1.2 `75b9e3195080` [verified：`git rev-parse HEAD:<path>`]。
  （本次對 SAI.md 只加入口指引與 PA-05 一列，不改任何條款。）
- **提議中**：v1.2.0 商用等級修訂 [docs/spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md](docs/spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md)（SAI.md §8 PA-05）——**未啟用，等 Owner Gate** [verified]。
  另有 PA-01～PA-04 仍是提議 [verified：SAI.md §8]。
- **實驗性科學候選**：NOUS PTSC Track 1 / EXP-PTSC-T1-001，未啟用（只有模擬）[verified：`experiments/EXP-PTSC-T1-001/prereg.md` 檔頭]。Track 2 與 NOUS Core：HOLD。

## 2. 目前階段、里程碑、分支與實作 SHA

- **階段**：商用等級 Round 3（前端與 UX）。Fix 3 已完成；**Round 3 評分還沒開始** [reported：專案外 `root-phases/fix3-roothinks-report.md`]。
- **工作分支**：`claude/commercial-grade-20261211`。**實作 HEAD**：看該分支的 `git log -1`；最後記錄：`a730263`，2026-12-12T08:58Z
  [verified：`git ls-remote origin claude/commercial-grade-20261211` 回 `a730263f6c08…`]。
- **分支起點**：`codex/integration-hotfix-r7-20261102` @ `a0f0c32`（R7＋熱修 H1–H10 的整合候選）[verified：`git merge-base HEAD origin/codex/integration-hotfix-r7-20261102`]。
- **main**：`9655546`，沒有包含任何 SAI v1.1.x 或商用等級工作；**沒有任何功能是 RELEASED** [verified：`git rev-parse origin/main`；SAI.md §3]。
- **本次 SAI 候選**：本機分支 `sai/rt-candidate`（只改文件，待協調者 cherry-pick 到工作分支）[verified]。

## 3. 已完成的工作與已驗證的交付

| 範圍 | 內容 | 狀態與證據 |
|---|---|---|
| SAI v1.1.x 與 R1–R7 | 研究流程、證據錨點、審閱範圍、出處、多篇比較矩陣、雙語閱讀、權限矩陣、熱修 H1–H10 | 已實作並測於隔離分支，未合併 [reported：SAI.md §3、ACCEPTANCE_MATRIX] |
| CG Phase 0（R0-1、R0-2） | 網址 token 預設關、open redirect、shell=True、docx zip bomb、範本金鑰 | Round 2 第二位審查者判定達成 [reported：專案外 `reviews/roothinks-r2.md`] |
| CG Phase 1（R1-1～R1-7） | 每次 attempt 落帳、取消一路傳到 adapter、單層重試、不可信資料包裝、`app/orchestration/`、PTSC 實驗框架 | 同上 [reported] |
| CG Round 2（G6–G11、R2-1～R2-7） | Gemini SDK 重試關閉、翻譯器單一請求鏈、全部外部文字包裝、dev 模式保護與 compose 改名、Study 取消到 provider、PTSC 接帳本與真實 provider 模式、CSRF 導向 | 第二位審查者 94 分（舊標準），無 Critical／High [reported：roothinks-r2] |
| Round 2 審查 #2 的 L1～L5 | 不可見填充字元、PTSC 繞過快取、弱 SECRET_KEY、Compose 版本、過時文件 | 已提交（`dd54f72`、`539040e`、`99c2a94`），**尚未經獨立審查** [reported：commit 訊息] |
| CG Round 3（U1–U7、F1–F8） | 非阻塞提示與確認框、PAQ 先預覽、導覽列與進度、白話錯誤頁、Study 比較進度與停止、解析／翻譯可停止、快速篩選、`[n]` 出處標記、axe 與 390px、上傳檔名 XSS、登入保留輸入、UX_TASKS／UX_BENCHMARK | 已提交；**未評分** [reported：Fix 3 報告]；CI 全綠（見 §7） |
| CI | 五個 job：security-regressions、unit、e2e（Chrome，必跑）、frontend-js、dependency-audit | run 48955097118 @ `a730263` 全部 success [verified：§7] |

## 4. 目前的工作、負責 agent 與寫入權

- **現在沒有修正代理在改 Roothinks 的程式**；Fix 3 已結束 [reported：協調者指示、Fix 3 報告]。
- **Round 3 評分**：還沒開始。舊分數在 Round 3 標準下作廢 [reported：專案外 `root-phases/phase-results.md`「規則變更」]。
- **SAI agent**（本次）：在 `sai/rt-candidate` 只改文件，不 push [verified]。
- **寫入權**：

| 檔案 | 擁有者 |
|---|---|
| 程式、測試、`.github/` | 協調者指派的修正代理（目前沒有） |
| docs/SAI.md、docs/spec/*、PROJECT_STATE.md、docs/commercial-grade/REPORT.md、HANDOFF.md | SAI 維護者（修正代理不改，見 Fix 3 報告最後一節） |
| docs/commercial-grade/ACCEPTANCE_CRITERIA.md、PHASE_RESULTS.md、AUDIT_PROMPT.md | 協調者（條件只能加嚴，不能放寬） |
| docs/commercial-grade/UX_TASKS.md、UX_BENCHMARK.md | Round 3 修正代理 |
| 合併、分支保護、部署、憑證 | **只有 Owner** |

## 5. 待辦與優先順序

1. **Owner Gate**：決定 v1.2.0 提議（PA-05）是否啟用、啟用哪些部分 [proposed]。
2. **Round 3 評分循環**：協調者派全新獨立審查者，依 Round 3 評分（含前端與 UX 25 分，要跑真畫面截圖）；連續兩位 >90 且無 Critical／High 才算過；最多 5 輪 [reported：ACCEPTANCE_CRITERIA Round 3]。**這是下一個已授權的工作。**
3. Owner 把 `e2e`（與其他 job）設為 `main` 的必要狀態檢查 [reported：Fix 3 報告；verified：`gh api repos/SpadesZ/roothinks-1.0.1/branches/main/protection` 回 404 Branch not protected]。
4. 依審查結果修 Fix 3 留下的缺口（§6）。
5. 更正 REPORT／HANDOFF 的過時說法（§6 D-1）[proposed]。
6. 評分循環通過後：Owner 外部 audit → Owner 決定合併方式（見 SAI v1.2.0 提議 §18 C-01、C-02）。

## 6. 已知缺陷、未解風險與外部阻礙

**來自 Fix 3（未修）** [reported：Fix 3 報告「Still not done」]
- CSP 仍允許 `'unsafe-inline'`，模板裡還有 inline onclick（F7 部分）。
- `e2e` 不是必要檢查（`main` 沒有分支保護；Owner 動作）。
- 沒有 e2e 覆蓋：AI 找文獻、真 PDF 上傳與解析（處理狀態是合成的）、Manuscript 寫作與引用、真 Word 下載、`/setup` provider 流程、PAQ cube 與 promote（F1／F2 部分）。
- 對標做法：20 項中 8 項未做、8 項部分（[UX_BENCHMARK.md](docs/commercial-grade/UX_BENCHMARK.md) §2）。
- Dashboard 建立表單中英混雜；註冊頁出錯後不保留輸入。
- `a730263` 加的鍵盤焦點測試沒有在舊程式上證明先紅；原始缺陷只有 CI run 48954291404 的證據。
- 有樣式的權威截圖只在 CI artifact `roothinks-ux-screenshots`（保存 30 天）；本機那份沒有樣式、而且早於 `4d7508e`／`a730263`。

**文件缺陷**
- D-1：REPORT.md §1、§6 說 Round 3 的 commit「在本機、未推送」，並指向不存在的「Roothinks Round 3」一節；HANDOFF §3 的本機數字過時 [verified：`grep -n '^#' docs/commercial-grade/REPORT.md` 沒有該節；`git ls-remote` 顯示已推送]。
- D-2：README 寫 Python 3.10+、依據「SAI v1.1.0」，與 3.12 基線和 v1.1.2 不一致 [verified：README 開頭]。

**延續的風險（SAI.md §4 仍有效，不重抄）**：科學推論品質未通過、Study 與翻譯品質 NOT MEASURED、歷史暴露未知、Python 3.12 正式遷移 NO-GO、NLLB 非商業授權 [reported：SAI.md §4]。
**其他**：`google-generativeai==0.8.6` 停止支援（AUD-F9，延後）；Study 取消登錄表每個 process 一份，多 worker 時可能無效；
這台工作機下載不到 torch，torch 相關程式沒在本機跑過；runtime lock 只改三個套件的版本，沒有整份用 uv 重建 [reported：REPORT §5、§7]。

**外部阻礙**：沒有產品模型憑證（Study 真模型評估 BLOCKED）；pytorch 下載主機被擋；本機 CDN 被擋（本機 e2e 有 17 個依 CDN 的檢查會略過，CI 嚴格跑）[reported：SAI.md §4、Fix 3 報告]。

## 7. 最新測試結果、CI、審查分數與證據連結

- **CI run 48955097118**（`a730263`，2026-12-12T08:58Z）：security-regressions、unit、e2e、frontend-js、dependency-audit 五個 job 都是 success
  [verified：`gh api repos/SpadesZ/roothinks-1.0.1/actions/runs/48955097118/jobs`；job id 150571149505／150571149687／150571149725／150571149733／150571149823]。
  測試數量看 unit 與 e2e job 的 log，或 Fix 3 報告的「Test counts」表 [reported]。
- 這個分支較早的 run：48954291404（`4d7508e`）success、48953581297（`c8058bd`）failure、48952670667（`fda04ac`）success、48952086819（`a168c5f`）API 回報 `cancelled`（Fix 3 報告寫 failure）[verified：`gh api .../actions/runs?branch=claude/commercial-grade-20261211`]。
- **UX 截圖**：CI artifact `roothinks-ux-screenshots`（run 48955097118，30 天）[reported]；檔名對照 [UX_TASKS.md](docs/commercial-grade/UX_TASKS.md)。
- **審查紀錄（歷史，Round 3 下作廢）**：

| 輪 | HEAD | 分數（舊 Round 2 標準） | C/H/M/L | 報告（專案外） |
|---|---|---|---|---|
| 獨立 audit | `16fd3da` | 未打分；Phase 0 部分、Phase 1 不通過 | High 2、Medium 4、Low 6 | `root-review/audit-work/roothinks.md` |
| Round 2 審查 #1 | `74d15e0` | 89 | 0/0/1/5 | `root-phases/reviews/roothinks-r1.md` |
| Round 2 審查 #2 | `83914fb` | 94 | 0/0/0/5 | `root-phases/reviews/roothinks-r2.md` |
| Round 3 | — | 未開始 | — | — |

## 8. 待決與已核准的 Owner 決策

**已核准**：OD-01～OD-10、OD-12（對本 repo 有效的部分見 SAI v1.2.0 提議 §12）；NOUS PTSC v0.2.1（Track 1 GO、Track 2 與 NOUS Core HOLD）；v1.1.0 凍結、v1.1.1／v1.1.2 核准 [reported：專案外 `root-phases/sai/OWNER_DECISIONS.md`；SAI.md §0]。

**待決**：
1. 啟用 v1.2.0 提議（PA-05）——全部或部分。
2. PA-01～PA-04（SAI.md §8）。
3. SAI v1.2.0 提議 §18 的 C-01（合併順序和 SAI.md §5 的關係）、C-02（起點已含未核准的 PA 實作）、C-03（截圖證據放哪裡、保存多久）。
4. 把 `e2e` 等 job 設為 `main` 的必要檢查。
5. 正式站 VM 何時照 [HANDOFF §5](docs/commercial-grade/HANDOFF.md) 搬遷。
6. 取消發生在 provider 回傳後仍記為取消、token 照記；prereg K4 門檻暫定 0.05；樣本數規則 [reported：REPORT §5]。
7. EXP-PTSC-T1-001 真實 provider run 的 Owner Gate（前置見 SAI v1.2.0 提議 §15）。
8. SAI.md §3.1 發佈前五項 Owner 動作；SAI.md §3.5 的 H10 日誌權限是否在上線後重新開放；Gate D 新模型與相依。

## 9. 研究結果（含負結果）

| 研究 | 結果 | 證據 |
|---|---|---|
| EXP-PTSC-T1-001 | **沒有任何真實結果**。只用假 provider 跑通框架；輸出帶 `simulation: true`，不代表任何效果 [verified：prereg 檔頭] | prereg.md |
| 科學建議引擎 `advisory-rules-4` | 產品 SUPPORT TP 1、CONTRADICT TP 0、UNKNOWN 299／300；科學品質**未通過** [reported：SAI.md §3] | SAI.md §3 |
| I11 WordNet 語意擴充 | **負結果，不採用**（130 → 130） [reported] | ACCEPTANCE_MATRIX「I11」、`docs/engineering/SAI_I11_SEMANTIC_NEGATIVE_RESULT_2026-10-24.json` |
| I13 Gate A（VerbNet／PropBank 謂詞框架） | **FAILED RESEARCH**：決定性 2／300，未過 G6／G7 [reported] | `docs/engineering/SAI_I13_GATE_A_RESULT_2026-10-25.json` |
| I12 語意資源可行性 | 未整合 [reported] | `docs/engineering/SAI_I12_DELIVERY_2026-10-25.md` |
| 科學天花板分析（Cloud R1） | 188 個主張：結構可救 149、沒檢索到 28、閘門擋下 10、已正確 1；依規則 Gate D 值得做（待 Owner）[reported] | `docs/engineering/SCI_HEADROOM_RESULT_2026-10-26.json` |
| Study 真模型回答品質、翻譯品質 | NOT MEASURED／BLOCKED [reported] | SAI.md §4 |
| 翻譯工具比較（只用公開來源） | 見 §11 [reported] | `docs/engineering/TRANSLATION_RESEARCH_2026-10-26.md` |

## 10. 改進待辦與未解假說

分類用 Owner 的詞：Hypothesis／Proposed／Under evaluation／Validated／Rejected／Deferred／Approved for implementation／Implemented and verified。

| 項目 | 分類 | 來源 |
|---|---|---|
| CSP 拿掉 `'unsafe-inline'`，改掉剩下的 inline onclick | Proposed | Fix 3 報告 |
| 補 e2e：AI 找文獻、PDF 解析、Manuscript、Word 下載、`/setup`、PAQ cube／promote | Proposed | Fix 3 報告 |
| 對標第 8、10、11、13、16、17、18、20 項（未做）；第 1、3、4、5、9、12、15、19 項（部分） | Proposed | UX_BENCHMARK §2 |
| 建立表單統一語言；註冊頁出錯保留輸入 | Proposed | Fix 3 報告 |
| 為鍵盤焦點測試補先紅證據 | Proposed | Fix 3 報告 |
| 有樣式截圖的長期保存（或在 repo 記雜湊） | Proposed（待 Owner，C-03） | 本次 SAI 工作 |
| Round 2 審查 #2 L1～L5 的修正 | Under evaluation（已實作，待 Round 3 審查） | commit `dd54f72`、`539040e`、`99c2a94` |
| 比較矩陣可見的停止按鈕（AUD-F5 剩餘限制） | Under evaluation（已實作，CI e2e 通過，待審查） | Fix 3 報告；`128cd4a` |
| `google-generativeai` → `google-genai`（AUD-F9） | Deferred | REPORT §5 |
| Study 取消在多 worker 下有效 | Deferred | REPORT §5 |
| PTSC E 組「等資源」從等呼叫次數改為等 token；fixture-v2（獨立的錯誤假說標註）；樣本數規則 | Under evaluation | REPORT §5；prereg |
| 沒有斜線的開頭標記只靠同形字表 | Hypothesis（殘餘風險） | REPORT §7 |
| 整份 lock 用 uv 重建、含 torch、重建映像；`validation/python312/requirements.lock` 升級 | Proposed（被下載主機擋） | REPORT §5、§7 |
| NOUS：假說產生器＋LLM 反證檢索器在檢查點交換（EXP-PTSC-T1-001 的產品化方向） | Hypothesis（需 Owner Gate 與 SAI 修訂） | 專案外產品藍圖 2026-12-11 |
| Track 1 控制層接進產品流程 | Hypothesis（需 SAI 修訂） | SAI v1.2.0 提議 §15 |
| Gate D（spaCy／依存剖析） | Deferred（待 Owner 授權新模型與相依） | SAI.md §4、§5 |
| Study 真模型評估（協議 v2 已登記） | Deferred（缺憑證） | SAI.md §5 階段 2 |
| NLLB 授權或換引擎 | Deferred（OD-01） | SAI.md §4 |
| Python 3.12 正式遷移 | Deferred（NO-GO） | SAI.md §4 |

## 11. 被否決的做法與理由

只列報告或證據裡有的；沒有量測的欄位寫「無量測」。

| 做法 | 測試版本與環境 | 原假說 | 評估條件 | 基準 | 結果 | 否決理由 | 剩下的不確定 | 何時值得重評 |
|---|---|---|---|---|---|---|---|---|
| WordNet 擴充謂詞詞表（I11） | `780e1e1`，WordNet 3.0（nltk_data），產品引擎 `advisory-rules-4` | 擴充謂詞能把棄權 130 降到 ≤115 | I11_PROTOCOL 先提交後量測；dev 300 案；四個硬閘門 | 凍結基線 `9deaa94`（130） | 130 → 130，dev 300 案逐案位元相同 | 未達預先固定的效果門檻；瓶頸是謂詞覆蓋與單謂詞紀律互相抵銷 | dev 已曝光；只試了詞表法 | 有真正的句法剖析或語意關係模型（Gate D）且有新預先登記 |
| 謂詞框架規則（I13 Gate A，VerbNet＋PropBank） | `5b02f3c`；協議 `87f7b39` | 框架規則能產生 ≥6 個正確的決定性判定 | 預先登記 G6／G7；dev 300 案；盲稽核抽 40 | 決定性 1／300 | 決定性 2／300；框架 2／2 錯 | 未過 G6（TP 2 < 6）與 G7 | 稽核者是實作者；dev 已曝光 | 依存剖析獲授權、新預先登記、sealed holdout |
| deep-translator 套件 | Cloud R1 `cfd488c`，Python 3.12 | （否決的是相依）有 advisory PYSEC-2022-252 | 差異測試 2,000＋23 案 | 原套件行為 | 自有客戶端 0 差異；pip-audit 1 → 0 | 安全 advisory 與兩個缺陷 | 線上 Google 沒實測（403） | 上游維護並解除 advisory，且有比自有客戶端更好的理由 |
| 引文比對用 NFKC | Study R2 `4fb65e9` | — | 測試 B7–B10 | — | 無量測（設計決定） | 會改變科學記號（PA-02） | 無 | 有不改符號、可逆的正規化方法 |
| 雙語閱讀渲染行內數學 | R7 | — | — | — | 無量測（設計決定） | 渲染會改文字，引文對不上伺服器錨點 | 無 | 有能保留文字位移對照的渲染方式 |
| 翻譯器失敗時換三個 task_id 重打（AUD-F4） | `b0e68bc`，假 provider | — | 先紅測試 | — | 一次翻譯 6 次送出（應 2）；每段 4 次；失敗後 11 次逐塊呼叫 | 重試相乘、帳本失真 | 無 | 新的備援必須先通過單一請求鏈測試 |
| Gemini SDK 內建重試（AUD-F1） | `16fd3da`，gRPC 假 stub 永遠 503 | — | max_retries=1、逾時 6 秒 | 帳本 2 列 | 實際送出 15 次，返回後 12 秒累計 22 次 | 隱藏重試、不落帳 | 只在假 stub 量 | 換 SDK（AUD-F9）時，新 SDK 的重試也要關掉並落帳 |
| 自動載入的 `docker-compose.override.yml`（開發模式）（AUD-F2） | `16fd3da` | — | 讀 compose 與舊 HANDOFF（推測） | — | dev 模式會跳過金鑰檢查、關驗證 | 正式站可能跑在 dev 模式 | 看不到 VM 上的實際檔案 | 不重評；開發設定只能用 `-f` 明確指定 |
| 超限訊號直接丟掉（AUD-F12） | `16fd3da` | — | 讀程式 | — | 同片段第二個有效反例會遺失 | 改為延後並交回 | 無 | 不重評 |
| e2e 把 CDN 改導到本機 npm 副本 | WIP `be86275` | 讓被擋的 CDN 頁面在本機也能測 | — | — | 等於繞過被擋的主機 | 違反「不繞過被擋主機」；已移除並有測試防止回來（`6b2db1d`） | I11 曾在測試裡用本機副本加 SRI 核對，兩種做法的界線沒有寫成規則 | Owner 授權把資產隨產品一起提供（vendoring＋SRI）時 |
| 用 `str.replace("<head>")` 注入 JS 錯誤收集 | WIP `be86275` | — | 在 WIP 伺服器實測 | — | "/" 與 "/submit" 沒裝上，只有 "/literature" 裝上 | 注入到 header 註解裡 | 無 | 不重評 |
| Immersive Translate、REA | 只讀公開來源，沒安裝 | — | 2026-10-26 研究 | — | — | Immersive 會把整份 PDF 上傳給第三方；REA 不安裝，也不逆向專有軟體 | 多數來源只讀到摘要 | 有不外傳文件的自架版本或授權改變時 |
| BabelDOC | 同上 | — | 同上 | — | — | **延後，不是否決**：AGPL-3.0，整合前要授權審查 | 同上 | Owner 處理授權問題時（OD-01） |

## 12. 重新評估被否決做法的條件

見 §11 最後一欄。共通規則：模型能力、硬體、科學知識、相依、價格或可用證據改變，可以成為重評理由；
但**沒有新的假說或改變的條件，不得重跑失敗的實驗**；歷史否決不代表技術永遠較差（Owner 治理規則第 5 點）。

## 13. 交接資訊

**接手順序**（Owner 治理規則第 6 點）：
1. 讀 [docs/SAI.md](docs/SAI.md)（§0 有效版本、§4 限制、§8 提議）與它引用的規格；提議稿 [v1.2.0](docs/spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md) 只當提議讀。
2. 讀本檔。
3. 核對分支與 SHA：
   ```
   git fetch origin claude/commercial-grade-20261211
   git rev-parse origin/claude/commercial-grade-20261211      # 與 §2 的最後記錄比對
   gh api repos/SpadesZ/roothinks-1.0.1/actions/runs?branch=claude/commercial-grade-20261211\&per_page=3
   ```
   和本檔不同時，先回報差異，再用證據更正本檔。
4. 看 §8 待決的 Owner 決策與 §4 寫入權。
5. 看程式、測試與證據（下面）。
6. 確認下一個授權的工作（§5）。不要把對話摘要當成規格。

**怎麼跑測試**（Python 3.12；細節與環境變數見 [HANDOFF §3](docs/commercial-grade/HANDOFF.md)）：
```
PYTHONPATH=$PWD PYTHON_DOTENV_DISABLED=1 SOCKETIO_ASYNC_MODE=threading HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 EASYOCR_DOWNLOAD_ENABLED=0 \
  python -m pytest tests test/unit -q -p no:cacheprovider --tb=short
```
瀏覽器 e2e 在 `test/e2e/`（本機用 WebKitGTK＋xvfb；CI 用 Chrome 並設 `ROOTHINKS_REQUIRE_E2E=1`）；Node 測試在 `test/js/`。
完整 CI 定義在 `.github/workflows/ci.yml`。app 的資料目錄要放在 clone 外面，否則 `data/` 守門測試會讓整次失敗。

**證據在哪裡**：
- CI 紀錄與 artifact：GitHub Actions（run id 見 §7）。
- 規格證據：[docs/ACCEPTANCE_MATRIX.md](docs/ACCEPTANCE_MATRIX.md)、`docs/engineering/`。
- 商用等級：`docs/commercial-grade/`（條件、報告、UX）；先紅後綠的失敗訊息在各 commit 訊息裡。
- 專案外（審查者與協調者的紀錄，不在 repo）：`/mnt/project-files/root-phases/`（reviews、phase-results、fix3 報告、OWNER_DECISIONS）、`/mnt/project-files/root-review/`（audit、產品藍圖、NOUS PTSC 文件、本機截圖）。

**不能做的事**：見 SAI v1.2.0 提議 §13；最重要的是不合併、不推 `main`、不自行啟用提議、不降低條件、不用真實 provider。

## 14. 最後核對時間

2026-12-12T09:15Z（UTC），由 SAI agent 依上面標 [verified] 的指令核對；實作 HEAD 當時是 `a730263`。
