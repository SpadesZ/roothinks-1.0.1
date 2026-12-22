# Roothinks 現行規格與進度入口（唯一入口）

更新日期：2026-11-02（R7）；最後修改 2026-12-12（入口指引、§0 加 v1.2.0 提議一列、§8 PA-05 一列與 §8.1 PA-01～PA-04 修訂紀錄；`a1b315b` 在 §7 加「對齊有效 SAI」提議段落；Fix 5 依 SAI 審查 r2：§0 每個版本釘固定 SHA、寫明 v1.1.1／v1.1.2「已核准」的實際依據，§4 導覽列一句改為現況，§7 的提議段落移到 PA-06（v1.2.0 提議稿修訂 2），§8 加 PA-06 一列；Fix 6 依 Owner 決策 OD-16：§0 的 v1.2.0 列寫修訂 3、§8 加 PA-07 一列，PA-06 列的時間標 UTC；Fix 7 依 SAI 審查 r4：§0 加商用等級驗收條件 ACCEPTANCE_CRITERIA.md 一列、v1.2.0 列寫修訂 4；都不改任何條款）。本文件是 SAI 的**唯一維護入口**：說明產品願景、目前真實狀態、未完成事項、路線圖與發佈邊界。
補記（2026-12-19，Fix 8 依 SAI 審查 r5）：2026-12-14 Owner 規則 OD-17「以後所有推上GitHub的都不準有Ai署名」之後，工作分支的歷史被改寫（每個 commit 的 tree 不變、SHA 全換新）；本檔與 v1.2.0 提議稿裡改寫前的 SHA 保留原文，新舊對照在 [SHA_MAP_2026-12-14.md](commercial-grade/SHA_MAP_2026-12-14.md)。2026-12-19 的分支改名 commit `a512954`（OD-18）把 §3 註的分支名稱改成新名稱，當時沒有修改紀錄（SAI 審查 r5 L1）；Fix 8 把 §3 註改回歷史寫法並註明當時的分支名稱、§0 的 v1.2.0 列加上改寫後的 SHA（修訂 5，勘誤）、§8 加 PA-08（推上 GitHub 的內容不得有 AI 署名，提議）。都不改任何條件。
補記（2026-12-22，Fix 9 依 SAI 審查 r6）：§8 刪掉 PA-08 列前多出來的空行（原本在 GitHub 上 PA-08 不在表格裡，只改格式，r6 L1）；PA-08 列寫明檢查指令的例外（機器路徑與已推送歷史訊息裡的分支萬用字元 `claude/**` 不算 AI 署名，不得為此改寫已推送的歷史；v1.2.0 提議稿修訂 6，r6 M1）；§0 的 v1.2.0 列寫修訂 6。都不改任何條件。
不另立 SAI_v1.3、SAI_FINAL 等競爭文件。

> **2026-12-12 起（依 Owner 治理規則 OD-12）**：動態進度的唯一入口是 repo 根目錄的 [PROJECT_STATE.md](../PROJECT_STATE.md)。
> 本檔保留規格權威：§0 版本登錄、§1 願景、§2 狀態標記、§4 限制、§5 路線、§6 規則、§8 提議修訂。
> §3 是 R7（2026-11-02）時點的進度紀錄，不再更新。商用等級修訂 v1.2.0 是**提議稿**（§8 PA-05），未經 Owner 核准前不是規範。

## 0. 文件權威與版本關係

| 文件 | 角色 | 狀態 | 固定版本（commit；內容 blob） |
|---|---|---|---|
| [SAI v1.1.0](spec/roothinks_SAI_v1.1.0_2026-10-23.md)（[PDF](spec/roothinks_SAI_v1.1.0_2026-10-23.pdf)） | 原規格：需求 ID（UX／COC／RES／COL／SUB／REL／GOV）、狀態契約、驗收案例 T01–T15 | **凍結**，不覆寫 | `60cf9f7`（2026-10-23）；md `0650fc3307133df081184b9f73cc1e7aee598026`、pdf `f7caf683fda3c890557d7539fb96788b31ecebee` |
| [v1.1.1 修訂條款](spec/roothinks_SAI_v1.1.1_2026-10-24.md) | 三種研究流程、P0-AUT 身分與權限、COC-05、REL-05、SCI-BASE | 規範，標「已核准」（依據見下） | `52f7287`（2026-10-24）；`46c4b75d98bc4c0203cecc49f8eb81f9c228f7bc` |
| [v1.1.2 科學完整性建議](spec/roothinks_SAI_v1.1.2_2026-10-24.md) | SCI-ADV：科學比較只作建議，不阻擋寫作／保存／匯出；I09 評估補充 | 規範，標「已核准」（依據見下） | `900394e`（2026-10-24；首次提交 `582e646`）；`75b9e319508062b97e69101410890bfba9d69a85` |
| [驗收矩陣](ACCEPTANCE_MATRIX.md) | 逐需求的證據、SHA、限制 | 隨證據更新 | 不釘（證據登錄，隨證據改） |
| [商用等級驗收條件](commercial-grade/ACCEPTANCE_CRITERIA.md) | 現行運作的量化條件（Round 1～3、評分、通過門檻）；v1.2.0 提議 §9、§17 引用它 | **提議納入 SAI（PA-05）；依 Owner 決策 OD-08、OD-09、OD-10、OD-16 運作中**；只能加嚴（PROJECT_STATE.md §4 寫入權） | 釘在 PROJECT_STATE.md §1（最後改動它的 commit 與 blob；SAI 審查 r4 L1）。驗收矩陣不釘：它是證據登錄，每次加測試都會改 |
| [v1.2.0 商用等級修訂（提議稿）](spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md) | 商用等級驗收納入 SAI、架構與契約整理、NOUS Track 1 實驗候選、需求對照與文件權威表；修訂 2 加 PA-06；修訂 3 加 PA-07（通過門檻 >95，依 OD-16，只加嚴）；修訂 4 補專案外來源雜湊（不改條件）；修訂 5 記錄 2026-12-14 歷史改寫與 2026-12-19 分支改名（勘誤，不改條件）並加 PA-08（不得有 AI 署名，OD-17）；修訂 6 寫明 PA-08 檢查的例外、記入 OD-19、補 §16 的 PA-08／OD-17～OD-19、重量專案外來源 sha256（不改條件） | **提議（PA-05、PA-06、PA-07、PA-08）；未啟用，等 Owner Gate** | 改寫前（歷史紀錄，2026-12-14 前）：修訂 1 `5efcb78`、修訂 2 `adc007f`、修訂 3 `2b9832a`、修訂 4 `0d1c23a`。**改寫後（本分支上可查）**：修訂 1 `b492f0a`、修訂 2 `f7696d2`、修訂 3 `dd0b246`、修訂 4 `092b8b2`（tree 相同，見 [SHA 對照表](commercial-grade/SHA_MAP_2026-12-14.md)）；2026-12-19 `a512954` 只改分支名稱；修訂 5（Fix 8，勘誤＋PA-08）是 `b646166`；修訂 6（Fix 9）：commit 與 blob 記在 PROJECT_STATE.md §1 |
| 本文件 §8「提議修訂」 | 實作中發現需要改契約之處 | **待 Owner 核准；未核准前不是規範** | — |
| [PROJECT_STATE.md](../PROJECT_STATE.md) | 唯一動態進度入口（分支、SHA、CI、審查、待辦、交接） | 每次重大變更後更新；不是規範 | 不釘（動態） |

- **v1.1.1／v1.1.2「已核准」的實際依據**（SAI 審查 r2 RT-SAI2-03）：repo 裡**沒有** Owner 的原話、日期或核准範圍；唯一的紀錄是三份條款檔都由 repo 擁有者的 `SpadesZ` 帳號提交（上表的 commit）。這不符合 v1.2.0 提議稿 §14 第 2 點「核准要留下原話、日期、範圍」。在 Owner 確認前**不改變**它們的效力（這是 2026-10 起的既有狀態），只寫明依據；已請 Owner 確認（PROJECT_STATE.md §8）。
- 固定版本欄：條款檔用「最後改動它的 commit」與內容 blob（`git rev-parse <commit>:<路徑>`）釘住，不會因為之後的 commit 改變。
- 原始基底：`C:\Users\Franky Kuo\Desktop\ai-system\文件\roothinks_SAI_v1.0.1.pdf`（2026-07-08，17 頁，原件保留）。
  **這份 PDF 不在 repo，sha256 未記錄**；是否放進 `docs/spec/` 或記錄雜湊與保存位置，待 Owner 決定（PROJECT_STATE.md §8）。repo 內可重現的最早版本是 v1.1.0。
- 規格程式基線：`76edddf`。`main` 目前為 `9655546`（2026-10-02），**以下所有 SAI v1.1.x 工作都不在 `main`**（2026-10-26 以 `git merge-base --is-ancestor` 逐一核對）。
- 文件版號不代表應用程式已升版、已部署、全面安全或研究品質已驗收。

## 1. 產品願景與端到端體驗

RootThinks 的目標是一個**整合的人機協作科學研究工作區**：AI 幫助研究者理解、質疑、比較與發展科學想法；**科學判斷與決定權永遠在人**。

研究者預期的一天：

1. **建立研究、收集文獻**：從問題或一份 PDF 開始。系統保留原件、記錄為什麼納入或排除，不自動替研究者決定。
2. **雙語閱讀**：PDF 被轉成保留版面、公式與圖表位置的原文／譯文對照；可依頁碼與段落導覽，譯文永遠標示為機器翻譯。
3. **以證據為本的 Study**：在原文選一句，請 AI「解釋」或「批判」。AI 的回答把三件事分開——原文中逐字找得到的引文（可點回原處）、AI 自己的解讀、不確定性；
   系統只檢查引文是否存在，**不替研究者判斷引文是否支持論點**。
4. **跨文獻比較**：研究矩陣依研究者選定的基準與維度比較多篇論文；不相容的條件明示，缺資料不排名。
5. **研究者控制的證據筆記**：AI 回答只會成為草稿；研究者改寫、標示自己的假說與「是否支持」的判斷後，**明確接受**才成為筆記。原文事實鎖定不可改寫。
6. **人類回饋**：團隊成員留言或提出可追溯的修改建議，作者決定是否接受；作者可選擇請指導教授審閱特定筆記與稿件。教授只是選用角色，不是前置條件。
7. **寫作與輸出**：寫作時帶著被確認的主張、條件與來源；科學建議（含 UNKNOWN）只提示、不阻擋；稿件有版本，可輸出 DOCX 與研究紀錄。

**不變條件**：UNKNOWN 科學建議、缺少證據、或沒有教授，**都不能阻擋**研究者獨立寫作、保存或匯出（v1.1.1 三流程、v1.1.2 SCI-ADV §1）。

**最終產品的樣子**（完成的定義；目前尚未全部達成，見 §3 與 §4）：

1. **可追溯**：稿件的每一段都能說清楚來源。連到哪一則證據筆記、筆記引用原文哪一頁哪一段、這段是研究者自己的推論，或位置不明確需要重新連結。出處指到確定的位置，系統不猜。
2. **標示清楚**：原文、機器翻譯、AI 解讀、研究者假說、研究者的支持判斷，五種東西在畫面、匯出和研究紀錄裡都分開標示。「在原文中找到」永遠不等於「支持論點」。
3. **會重新核對**：原文重跑、筆記修改、段落改寫之後，系統用目前的資料重新核對，並如實提示。不會把過去的核對結果當成現在的狀態。
4. **研究者自主**：所有核對結果只是提示，不阻擋寫作、保存或匯出。決定權永遠在研究者。
5. **隱私與分工**：教授、協作者、限定編輯只看到研究者分享給他們的內容。Socket、HTTP、匯出、反向連結等路徑都一樣，沒有側門。
6. **可重現、可量測**：研究紀錄可以離線重現。AI 回答和翻譯的品質，要用預先登記的協議和真模型量測後才可以宣稱（目前 **NOT MEASURED**）。

## 2. 狀態標記

| 標記 | 意義 |
|---|---|
| IMPLEMENTED | 程式在指定分支存在 |
| TESTED | 有自動測試或真瀏覽器證據（指出 SHA 與結果）；不代表品質量測 |
| NOT MEASURED | 品質或效果沒有用代表性資料量測 |
| FAILED RESEARCH | 預先登記的實驗未過門檻，保留為負結果，不整合 |
| DEFERRED | 已規劃、刻意延後 |
| BLOCKED | 缺授權、憑證、網路或 Owner 決定 |
| RELEASED | 已合併進 `main` **且**部署；分支測試通過不算 |

## 3. 目前實作狀態（2026-11-02，R7）

> 時點紀錄（R7，2026-11-02），不再更新。之後的進度（含商用等級工作分支；當時的分支名稱是 `claude/commercial-grade-20261211`，2026-12-19 改名為 `commercial-grade-20261211`，OD-18）見 [PROJECT_STATE.md](../PROJECT_STATE.md)。本節的 SHA 是 2026-12-14 歷史改寫前的寫法，對照見 [SHA_MAP_2026-12-14.md](commercial-grade/SHA_MAP_2026-12-14.md)。

全部位於隔離分支上，**沒有任何一項是 RELEASED**。`main` 仍是 `9655546`。

| 分支 | 最新 SHA | 內容 | 狀態 |
|---|---|---|---|
| `codex/security-hotfix-log-isolation-20261027` | `8fd515f` | **直接從 `main` 開出**，只含安全修補：H1／H2 日誌外洩、H6 調查工具只給計數、H7 網址 token、第三輪發佈準備、H8 寫作 AI 對話章節隔離、H9 章節結構只有 editor 以上能改、**H10 Flow B 診斷快照不給一般成員全站日誌原文、不含伺服器路徑** | 候選；見 [熱修文件](engineering/SECURITY_HOTFIX_LOG_ISOLATION_2026-10-27.md)（只在該分支與整合分支） |
| `codex/study-r6-20261101` | `d5382c5` | R6（§3.3） | 候選（已被 R7 包含） |
| `codex/study-r7-20261101` | `8831f8b`（程式；之後只改文件） | R7：多篇比較矩陣、雙語閱讀介面、Flow B 日誌出處加強、遷移演練、端到端驗收（§3.5） | **最新開發候選** |
| `codex/integration-hotfix-r7-20261102` | `ea7772d`（程式與測試；之後只合併文件） | R7 ＋ 熱修（含 H10）：發佈 R 堆疊時要用的版本 | 整合候選 |
| 較早的線 | — | R4 後續 `00558b8`、R5 `81789fc`、R6 整合 `2b6db4b`、R5 整合 `24ae014` | 都已被上面兩條包含 |

- 發佈順序與 Owner 動作：見 [R6 發佈就緒評估](engineering/RELEASE_READINESS_R6_2026-11-01.md) 與 [遷移演練](engineering/MIGRATION_REHEARSAL_R7_2026-11-02.md)。
- 較早的線：`codex/study-coresearch-r4-20261027` 是 I09 → Study R4 的線性堆疊（下表）；R4 後續的證據見 [第二輪交付](engineering/SECURITY_ROUND2_DELIVERY_2026-10-31.md)。

### 3.2 R5：研究流程整合（2026-11-01）

| 功能 | 研究者得到什麼 | 狀態與證據 |
|---|---|---|
| 段落出處覆蓋 | Manuscript 面板列出最新版本的每一段：連到證據、需要重新核對、自由寫作、尚未標記；一鍵「選這段」；匯出開頭有各章統計。只提示，不擋保存與匯出 | TESTED：`test_paragraph_provenance` 覆蓋案例；瀏覽器 4 項 |
| 證據筆記搜尋與篩選 | Study 依文字（陳述、引文、留言）、研究者判斷、是否已用在稿件、論文篩選；只在瀏覽器端 | TESTED：瀏覽器 1 項（6 種條件） |
| 文獻庫 → Study 直達 | Literature 文獻庫條目一鍵「在 Study 閱讀」，直接打開該論文的雙語閱讀器 | TESTED：瀏覽器 1 項 |
| 原文引文插入稿件＋自動出處 | 出處面板只列伺服器在原文中找得到的引文；「插入原文引文」把引文連同頁碼**附加**到 2B 本章末尾（不覆蓋）；下一次保存後自動把這段連到證據筆記；保存前若改寫了引文，伺服器拒絕並提示手動連結 | TESTED：瀏覽器 2 項 |
| Socket 權限矩陣 | Manuscript 14 個 Socket 指令 × 7 個角色（98 次），正向控制（owner 存檔／讀自己的草稿）必須觸發。**發現並修補**：`cmd_load_chat` 只檢查專案成員——coauthor 可讀別章的寫作 AI 對話；教授審閱身分可讀寫作 AI 對話（依 PA-01 一致處理，提議中） | TESTED：修補前 2 → 後 0；鎖定測試。**coauthor 這一項 `main` 也有，已加入熱修（H8）** |
| 授權：限定編輯寫入、科學建議報告 | 寫入矩陣加入 coauthor（87 次，0 發現）；**發現並修補** viewer（教授、舊導師、團隊 viewer）可新增科學建議報告到研究歷史——現在需要本章寫入權，審閱者仍可讀報告 | TESTED：紅測試；矩陣 87 路由／536 請求，0 非設計發現。`main` 沒有這個路由，熱修不受影響 |

共研瀏覽器旅程 66／66（R5 新增 8 項）；完整回歸 1,736 通過／50 略過／0 失敗（Python 3.12，`bf5716e`，含 Socket 矩陣與引文插入）。

### 3.3 R6：出處位置、引文核對、流程接縫（2026-11-01）

| 功能或修補 | 研究者得到什麼 | 狀態與證據 |
|---|---|---|
| 段落出處的位置 | 同一段文字可能出現多次（重複段落、共用句子、短片段）。每筆連結記錄「第幾處、前後文、段落雜湊」。只有能確定是哪一處，那一段才算有出處；無法確定時標「位置不明確」，不算覆蓋。新連結無法確定是哪一處時，伺服器拒絕並說明（不猜）。「選這段」送段落編號，編輯器選取送前後文。出處只覆蓋一部分文字時標「部分」。跨兩段的選取兩段都算，不再被算成「已不在最新版本」 | TESTED：6 個紅測試在 R5 失敗、R6 通過；瀏覽器「重複插入的引文」 |
| 舊連結 | R6 以前的連結沒有位置。讀取時用當時的 S.Ver 文字推導，不寫回、不需資料遷移。當時文字就出現多處的，位置無法得知，一律標「位置不明確」 | TESTED |
| 引文插入 | 每次打開都用**目前原文**重新核對。找不到或讀不到的引文仍會列出，但不能插入，並寫明原因。譯文一律標「機器翻譯，非原文」：插入時不加引號，加上「［機器翻譯，非原文引文］」。頁碼寫成「PDF 第 N 頁」。連結會記錄原文或譯文、頁碼、段落、來源版本，以及伺服器連結當下重新核對的結果（用戶端送來的核對結果一律忽略）。引文被改寫後不能再宣稱是引文 | TESTED：5 個紅測試；瀏覽器 3 項 |
| 證據筆記的錨點說明 | 面板與匯出分清原文和機器翻譯，依建立時的核對結果用字。「找到」只用在真的找到的錨點 | TESTED |
| 「原文已改版」誤報 | 只有原文真的改版，或核對結果比建立筆記時更差，才提示。建立時就是「同段多處」或「找不到」的錨點，不再永遠被標成需要重新核對 | 缺陷修補，TESTED |
| Study 匯出 | 證據筆記匯出會重新核對目前原文，同時印出建立時和目前的狀態；原文重跑後不再印成 exact | 缺陷修補，TESTED（5 個紅測試） |
| Study「用在稿件」 | 段落已不在最新版本的連結會另外列出，不算「已用在稿件」；位置不明確的會提示重新連結 | 缺陷修補，TESTED |
| 出處匯出的覆蓋統計 | 每個有保存版本、而且讀得到的章節都列出，包括沒有任何出處的章節 | 缺陷修補，TESTED |
| 教授審閱身分 | 段落出處只顯示「目前分享的版本」，不顯示連結當時的快照（快照可能有被取代的草稿和舊判斷），並標明「連結後已修改」。Manuscript 段落脈絡、引用決定、導師工作台不再給文獻庫閱讀筆記 | 缺陷修補，TESTED；屬 PA-01 範圍（提議中） |
| 章節結構權限（H9） | 只有 editor 以上能改章節結構。原本 viewer、coauthor、教授都能刪除或改名整份稿件的章節。`main` 也有這個問題，已加入熱修 | 缺陷修補，TESTED（熱修與 R6 都有紅測試） |
| 保存按鈕 | 只有伺服器確認保存（`save_ack`）才顯示成功；被拒絕、出錯或逾時要照實顯示 | 缺陷修補，TESTED（真 Socket 測試＋在 Node 執行真的前端程式；修補前沒有回應或被拒絕也顯示成功） |
| coauthor 的修訂紀錄、離線證據包 | coauthor 看得到自己章節的修訂紀錄。沒有 git 時，證據包的工作樹狀態寫成「未知」，不再寫成「乾淨」 | 缺陷修補，TESTED（紅測試） |
| 對抗測試 | Socket 矩陣加入「用自己的專案連線、指令帶別專案 pid」：14 個指令 × 8 個角色，共 112 次請求，0 個發現，正向控制有觸發。段落出處另測：跨專案 note_id、pid 不一致、偽造位置與核對結果，以及最差的出處狀態也不擋保存、DOCX 匯出、出處匯出 | TESTED：`socket-matrix-after.json`、`test_provenance_adversarial.py` |

R6 完整回歸：**1,777 通過／50 略過／0 失敗**（Python 3.12，程式 `da27392`；R5 是 1,736）。共研瀏覽器旅程：**69／69**（R5 是 66；新增 3 項 R6 檢查；`study_r6_evidence/browser-journey-after.json`，程式 `da27392`）。

### 3.4 熱修與 R 堆疊的整合（2026-11-01）

- 熱修可以乾淨併入 R 堆疊。5 個檔案衝突，都保留 R 堆疊那一邊（相同或更嚴的修補）；每個 helper 只留一份。
- 熱修測試的日誌夾具改成結構化出處格式；斷言全部保留，另外加了排除檢查。
- 證據、測試結果、發佈順序和 Owner 動作，見 [發佈就緒評估](engineering/RELEASE_READINESS_R6_2026-11-01.md)。
- R6 整合分支完整回歸 **1,796 通過／50 略過／0 失敗**；熱修真瀏覽器在整合樹上三種模式全過（token 4／4、session 3／3、正式 cookie 4／4）。
- 建議順序：熱修先合併到 `main` 並部署；R 堆疊之後用整合分支 `codex/integration-hotfix-r6-20261101` 發佈，並等 PA-01～04 的決定。

### 3.5 R7：多篇比較、雙語閱讀、日誌出處、遷移演練（2026-11-02）

| 功能或修補 | 研究者得到什麼 | 狀態與證據 |
|---|---|---|
| 多篇比較矩陣 | 勾選的每一篇論文都是一欄，順序就是研究者勾選的順序（基準明確、重新整理後不變）。比較維度可以勾選或自己輸入。每格標「有報告／未報告／不確定／不可比較（附原因）／失敗」。**缺資料不排名、不補值**。模型的每段引文都用閱讀器的全文逐字核對（不用 NFKC）：找不到、太短或出現多處的引文，列在「已排除（不是證據）」；找得到的引文可以點開閱讀器到那一段。每欄寫明「比較依據」：模型實際讀到哪些頁和段落，並說明沒讀到不代表論文沒有。畫面清楚說明 AI 協助整理，判斷由研究者決定。舊的單一比較紀錄照常顯示 | 修補前只畫第一個比較（4 篇顯示 2 篇）；只讀每篇前 2,500 字（Methods／Results 常常 0 字）；模型輸出被默默截斷；缺資料被排名。修補後：單元測試 15 個（含突變測試）；瀏覽器 **33／33**；稽核 `study_r7_evidence/matrix-audit.md` |
| 比較的輸入範圍 | 依章節挑段落（方法、結果、限制優先），每篇在預算內（預設 9,000 字），並記錄給了哪些段落 | TESTED。**模型比較品質 NOT MEASURED**（只用合成替身） |
| 雙語閱讀介面 | 在真瀏覽器以 4 種寬度實看，修了 16 個缺陷：長網址／DOI 不再被切掉；DOI 數字不再誤報「數字不一致」；標題、圖說、短句的譯文會顯示；每段都有原文錨點；KaTeX 不支援的公式改顯示原始 LaTeX 加 OCR 文字和說明，不再出現紅色錯誤；閱讀器文字改成繁體中文；寬表格和公式可以用鍵盤捲動；平板和手機改成上下排列；選字工具列不會超出畫面；可以跳到指定頁；缺譯會明確標示 | 閱讀檢查修補前 42／89，修補後 **89／89**；缺陷清單 `reading-defects.md`。**翻譯品質 NOT MEASURED** |
| Flow B 混合專案日誌 | R 堆疊：一行只有在所有出處來源都一致時才標成某個專案；同一請求綁兩個專案就標成混合；共用元件標成全站；出處欄位只認行首，續行和換行偽造無效；被切斷的第一行不給；快照不含伺服器路徑 | 紅測試 13 個 → 修補後 23／23；熱修 H10：一般成員拿不到全站日誌原文 |
| 資料庫遷移演練 | 用 `main` 的模型建立代表性合成資料（17＋5 張表都有資料），升級到 R 堆疊，再驗證資料不變、冪等、沒有 5xx、新功能可寫入、可以回滾 | **13／13**；發現 `alembic.ini` 預設網址不是應用程式的資料庫，以及未 stamp 的資料庫要先 stamp。見 [遷移演練](engineering/MIGRATION_REHEARSAL_R7_2026-11-02.md) |
| 專案流程狀態 | 舊問卷欄位型別不對時不再整頁 500（`main` 會） | 紅測試 |
| 端到端驗收 | 四段真瀏覽器旅程，每段都用全新的合成站：匯入文獻 → 雙語閱讀 → 證據筆記與協作 → 多篇比較 → Manuscript 寫作與匯出；包含負向控制（格式錯誤的匯入、外人、教授審閱身分）和研究者自主（有不確定與缺資料仍可匯出） | 共研 **69／69**、閱讀 **89／89**、矩陣 **33／33**、匯入與權限 **7／7**；runner `test/integration_e2e/r7_acceptance.sh`；證據 `study_r7_evidence/acceptance-*.json` |

R7 完整回歸：**1,819 通過／50 略過／0 失敗**（Python 3.12，程式 `8831f8b`；R6 是 1,777）。整合分支完整回歸：**1,848 通過／50 略過／0 失敗**（`ea7772d`；也就是 R7 的 1,819，加上 29 個熱修專屬測試）。熱修真瀏覽器在 R6 整合樹上三種模式全過。

**整合分支的一個決定**：熱修 H10 規定一般成員拿不到全站日誌原文；R 堆疊有結構化出處，原本讓成員看得到自己專案的行。整合分支採較嚴的 H10 規則（成員只拿行數，管理員看到過濾後的行），所以 `test_acl_cross_module.py` 的期待值在整合分支刻意改了。要不要在 R 堆疊上線後重新開放給成員，由 Owner 決定。

### 3.1 安全發佈就緒（2026-10-31，第三輪）

獨立稽核**有條件接受** H6、H7、F1。第三輪處理發佈前的條件；兩條分支的修補內容相同，彼此隔離：

| 條件 | 狀態 | 證據 |
|---|---|---|
| 票證 cookie 在正式 HTTPS／反向代理下是 `Secure` | **缺口已確認並修補**：沒有 ProxyFix，`request.is_secure` 在代理後面是 False；現在跟隨 `SESSION_COOKIE_SECURE`（正式預設 1）。`deploy_preflight.py` 在 token 認證＋`SESSION_COOKIE_SECURE=0` 時 FAIL | 紅測試（舊程式在代理情境失敗）；真瀏覽器 `browser-token-secure.json` |
| `API_QUERY_TOKEN_ALLOWED=0` 的相容遷移 | 環境變數原本沒有接上（**缺口已修**），Socket 網址 token 也受控；runbook：盤點 → 重疊輪替 → 切換 → 金絲雀驗證上游日誌 → 回滾；驗證腳本切換前與切換後都測過 | `RUNBOOK_QUERY_TOKEN_SHUTOFF.md`、`query_token_shutoff_check.py` |
| 歷史稿件 token 清理 | 可逆、以版本檔為單位、預設演練、先備份後改、可還原；**只在合成資料上執行過** | `RUNBOOK_MANUSCRIPT_CREDENTIAL_CLEANUP.md`、`test_manuscript_credential_cleanup.py` |
| 暴露調查只給涵蓋範圍與計數 | 新增 `coverage` 段（涵蓋範圍、能否下結論、缺少的輸入）；對抗測試 0 洩漏 | `test_log_exposure_audit.py`（5） |

**發佈前仍需 Owner 完成**（工程端不能代做）：
1. 核准合併並部署熱修候選；
2. 部署環境走 HTTPS，`SESSION_COOKIE_SECURE=1`，`deploy_preflight.py` 通過，並至少有一個 `system_role=admin` 帳號；
3. 在授權的日誌與稿件副本上跑 `log_exposure_audit.py`，依結果決定 token 輪替；
4. 依 runbook 輪替 token，並切到 `API_QUERY_TOKEN_ALLOWED=0`，同時記錄上游日誌的金絲雀結果；
5. 是否在維護窗口清理舊稿件檔。

| 里程碑 | 狀態 | 證據與 commit |
|---|---|---|
| Batch A／B、段落主張→證據→版本師生審閱、研究者自主三流程（I01–I06） | IMPLEMENTED、TESTED（指定切片） | [驗收矩陣](ACCEPTANCE_MATRIX.md) I05／I06 段、[Batch A/B 交付](engineering/SAI_DELIVERY_2026-10-23.md) |
| 科學完整性建議（SCI-ADV，I07–I08） | IMPLEMENTED、TESTED；科學品質 **未通過** | [I07 交付](engineering/SAI_SCIENTIFIC_ADVISORY_DELIVERY_2026-10-24.md)、[I08 交付](engineering/SAI_I08_DELIVERY_2026-10-24.md) |
| I09 專家完整性與範圍棄權 | TESTED（`2937722`，1,415／2／0）；SciFact 矛盾 TP 2→0、UNKNOWN 99.67%：**科學未通過** | [I09 交付](engineering/SAI_I09_DELIVERY_2026-10-24.md) |
| I10 證據鏈獨立重現、custody 修補 | TESTED（`ce9dc8c`，1,466／3／0） | [I10 交付](engineering/SAI_I10_DELIVERY_2026-10-24.md) |
| I11 真瀏覽器驗證；WordNet 語意實驗 | 瀏覽器 TESTED（`780e1e1`）；語意實驗 **FAILED RESEARCH**（不採用） | [I11 交付](engineering/SAI_I11_DELIVERY_2026-10-24.md)、[負結果](engineering/SAI_I11_SEMANTIC_NEGATIVE_RESULT_2026-10-24.json) |
| I12 瀏覽器範圍擴大、語意資源可行性 | TESTED（`567e630`，1,470／16／0）；語意資源 **未整合** | [I12 交付](engineering/SAI_I12_DELIVERY_2026-10-25.md) |
| I13 Gate A（擴充謂詞規則） | **FAILED RESEARCH**：決定性 2／300，未過 G6／G7，不整合 | [I13 交付](engineering/SAI_I13_DELIVERY_2026-10-25.md)、[Gate A 結果](engineering/SAI_I13_GATE_A_RESULT_2026-10-25.json) |
| I13 Python 3.10 上傳缺陷（每次上傳 503） | IMPLEMENTED、TESTED（`5b02f3c`） | 同上 |
| Python 3.12 開發環境 | TESTED：整合分支 `29e87c6` 1,506／50／0；本機正式映像建置 `84b0ea9` | [本機交付](engineering/PY312_LOCAL_FIRST_DELIVERY_2026-10-26.md) |
| Cloud R1：移除 deep-translator、Google 翻譯客戶端、測試資料隔離、科學天花板分析 | TESTED（`cfd488c`，1,525／50／0）；線上 Google **BLOCKED**（雲端 403） | [R1 交付](engineering/CLOUD_PRIMARY_R1_DELIVERY_2026-10-26.md) |
| R2-1／R2-2 資料防護：寫入 repo `data/` 前阻擋、執行前拒跑、Flow B debug fail closed | TESTED（`aa8ff3e`，1,553／50／0） | [接手文件](engineering/CLOUD_PRIMARY_HANDOFF.md)、`test/unit/test_data_safety_guard.py` |
| Study 共研 R1：伺服器錨點、解釋／批判、拒絕假引文、研究者接受的證據筆記、留言與審閱請求、頁碼順序修正 | TESTED（`1e06c9f`，1,588／50／0；瀏覽器 29／29） | [Study R1 交付](engineering/STUDY_CORESEARCH_DELIVERY_2026-10-26.md) |
| Study R2：教授審閱範圍、字面相符與主張支持分開、同段重複引文、筆記所有權與建議、真模型評估預先登記 | IMPLEMENTED、TESTED（程式 `4fb65e9`，1,620／50／0；瀏覽器 40／40 於 `c100ac3`）；PA-01／02／03 **待核准** | [Study R2 交付](engineering/STUDY_R2_DELIVERY_2026-10-26.md)、[設計](engineering/STUDY_R2_DESIGN_2026-10-26.md)、[證據](engineering/study_r2_evidence/) |
| Study R3 安全：跨模組權限矩陣（90 路由 × 6 角色）；修補 2 個 P1 跨專案洩漏（runtime log、Flow B 探針）；Literature／PAQ AI 對話納入審閱範圍；R2 審閱副本洩漏與過期建議覆寫 | IMPLEMENTED、TESTED（`ff71c07`；矩陣 19 → 1 筆，剩下的是待決定項目；完整回歸 `8808665` 1,683／50／0） | [R3 交付](engineering/STUDY_R3_DELIVERY_2026-10-26.md)、[矩陣證據](engineering/study_r3_evidence/) |
| Study R3 共研 UX：繁中用語、譯文標示機器翻譯、證據筆記帶出處寫入研究筆記、筆記卡顯示 AI 不確定性、修訂前內容、矩陣不再重複請求 | IMPLEMENTED、TESTED（`fba0c46`；瀏覽器 48／48） | 同上 |
| 翻譯保護層原型（公式／URL／DOI 佔位符容錯還原、遺失補回並標示、數字變動回報） | IMPLEMENTED、TESTED（`994ee33`）；真引擎品質 **NOT MEASURED**（只有模擬） | [比較研究](engineering/TRANSLATION_RESEARCH_2026-10-26.md) |
| Study R4 安全：寫入／匯出／間接存取權限矩陣（84 條寫入路由 × 對抗角色，434 次請求）；不可復原的刪除只限 owner（論文）或建立者／owner（Study 對話）；日誌每行帶結構化專案出處；教授審閱身分看不到文獻庫閱讀筆記（PA-01 擴充，提議中） | IMPLEMENTED、TESTED（`a31e271`、`f7fba36`；寫入矩陣修補前 2 個非設計寫入 → 0；間接 GET 0 洩漏；完整回歸 `457d887` 1,705／50／0） | [R4 交付](engineering/STUDY_R4_DELIVERY_2026-10-27.md)、[證據](engineering/study_r4_evidence/) |
| Study R4 寫作出處：Manuscript 段落連到 Study 證據筆記或標成自由寫作；段落／筆記／原文改變時提示重新核對（不阻擋）；Markdown 出處匯出；Study 與教授工作台顯示「用在稿件哪一段」 | IMPLEMENTED、TESTED（`2683386`、`165a8a1`；瀏覽器 58／58） | 同上 |
| Study R4 閱讀：機器翻譯數字不一致與遺失片段提示（只提示、不改寫）；翻譯保護層修正重複公式、改壞的佔位符與還原位置 | IMPLEMENTED、TESTED（`165a8a1`、`b9d9bc8`）；真引擎品質仍 **NOT MEASURED** | 同上 |
| Study R4 可重現性：離線證據包（重跑比對雜湊）、正式資料副本的唯讀就緒檢查 | IMPLEMENTED、TESTED（`7c235b0`、`457d887`）；就緒檢查**未在正式資料上執行**（需要 Owner 提供副本） | 同上 |
| Study 真模型回答品質 | **NOT MEASURED／BLOCKED**：協議 v2（`34ab1df`）、資料集（`e4ef1759…`）、工具與成本估計已登記；負向控制 6／6 只是**工具自我檢查**，不是模型驗證；環境沒有產品模型憑證 | [協議 v2](engineering/STUDY_EVAL_PROTOCOL_V2_2026-10-26.md)、[v1](engineering/STUDY_R2_EVAL_PROTOCOL_2026-10-26.md) |

科學引擎 `advisory-rules-4`（`4c2034bf…`）自 I09 起未改；產品 SUPPORT TP 1、CONTRADICT TP 0、UNKNOWN 299／300（I13 記錄）。

## 4. 尚未完成與限制（必須保留）

- **科學推論品質未通過**必要門檻；真人專家 0 人、sealed holdout 未開封。單元測試數量或低誤報不得當作科學通過。
- **Study 真模型回答品質未量測**；R1／R2 只證明功能正確與假引文會被擋（用模型替身）。
- **Gate D（spaCy／依存剖析）未授權、未執行**；只有協議草案。不得下載新模型或整合剖析器。
- **翻譯比較研究已完成（只用公開來源）**，但：BabelDOC 是 AGPL-3.0，整合前要做授權審查；Immersive Translate 會把整份 PDF 上傳（Mathpix）；
  REA 不安裝。**NLLB 權重是 CC-BY-NC-4.0（非商業）**，商業使用前要法務確認。翻譯品質在真引擎上未量測。
- **線上 Google 翻譯與 Google OAuth 未驗證**（雲端請求 403）。
- **Python 3.12 正式環境遷移 NO-GO**：需要可重現的正式映像建置、真 Google OAuth、獨立稽核、相依檢查與回滾驗證。開發可用 ≠ 正式可遷移。
- **隔離分支不等於已合併或已部署**；本文件第 3 節沒有任何 RELEASED。
- **歷史暴露未知**：兩個日誌外洩從 main 初始 commit（2026-06-30）就存在。工程端沒有、也不應取得正式日誌，所以**不能宣稱沒有發生過**。
  Owner／維運需要在正式日誌副本上執行 `scripts/security/log_exposure_audit.py`（熱修分支）。
- **網址 token 已修，但過去的暴露未知**：舊前端把 token 寫進圖片網址與稿件 HTML。修補後不再產生，存檔／讀取會去除，存取日誌會遮罩；
  但已存的舊稿件檔與過去的存取日誌仍可能有 token 原文。**應視為已暴露**，是否輪替、是否清理舊檔要 Owner 決定。
- 審閱範圍：依 Owner 建議，R4 起教授審閱身分看不到文獻庫閱讀筆記；**仍屬 PA-01 提議**，未核准前不是規範。舊 MentorLink 導師預設維持現有存取（`keep`）。
- R4 改變了 editor 的權限：不能再刪除論文（會刪原始 PDF）或別人的 Study 對話（§8 PA-04 提議）。
- **段落出處的位置（R6）**：
  - 位置靠文字、前後文和段落雜湊判斷，不是語意比對。
  - 段落被大幅改寫，會標「已不在最新版本」，需要人工重新連結。
  - 同一段文字被複製到自己旁邊時，兩處都無法確定，會標「位置不明確」。這是刻意的保守做法。
  - 編輯器選取的前後文和伺服器的純文字有些差異（例如清單符號），對不上時會拒絕連結，請改用「選這段」。
- **頁碼**：「PDF 第 N 頁」是解析出的 PDF 頁序，可能和期刊印刷頁碼不同。
- **多篇比較矩陣（R7）**：
  - 比較由模型產生，品質 **NOT MEASURED**。測試只用合成替身，證明的是流程：引文核對、狀態、排序、不排名。
  - 每篇論文只給模型預算內的段落（預設 9,000 字）；沒給的段落已在畫面上列出。
  - 「不可比較」的判斷來自模型，研究者要自己確認。
  - 引文找得到，只代表那段文字存在，不代表它支持比較結論（`claim_support: not_assessed`）。
- **雙語閱讀（R7）**：
  - 行內數學（例如 `$\kappa$`）仍顯示原始 LaTeX。渲染它會改變文字，使引文對不上伺服器錨點。
  - 表格只有 OCR 文字和圖片，沒有結構化表格。
  - （2026-12-12 更正）全站導覽列已改成中文研究步驟（「1 定題目…5 投稿」，商用等級 Round 3）；「仍是英文」的舊句已過時。剩下的英文或內部代碼見 PROJECT_STATE.md §6。
- **Flow B 日誌（R7）**：
  - 專案 id 不分大小寫比較。
  - 全站元件只在 Flow B 的呼叫點標成全站；其他模組第一次啟動共用元件時，啟動行會標成那個專案（內容只有設定，沒有其他專案的資料）。
  - 一般狀態 API 的 `process_log` 仍可能含伺服器路徑（只限本專案的成員看得到）。
- **引文插入只核對字面相符**：不判斷引文是否支持論點；支持與否仍只記錄研究者的判斷。
- 其他：Study 的 `localStorage` 標記尚未遷移到伺服器錨點；Reflow 與圖／表／公式錨點不完整；
  段落出處是輕量紀錄，與既有嚴格段落契約（文獻已納入＋證據已索引＋PDF 指紋）尚未合併成一個流程；
  翻譯數字提示只比對有小數點或兩位數以上的數字（避免中文數字誤報），單位數字的錯誤不會提示。

## 5. 路線圖與發佈邊界（依相依順序）

| 階段 | 內容 | 前置條件 | 現況 |
|---|---|---|---|
| H 安全熱修 | 審查並合併 `codex/security-hotfix-log-isolation-20261027`；部署前確認有 `system_role=admin` 帳號；部署後在授權的日誌與稿件副本跑暴露調查工具，再決定 token 輪替 | Owner 審查 | **候選已備妥（H1–H10；發佈條件見 §3.1 與 [發佈就緒評估](engineering/RELEASE_READINESS_R6_2026-11-01.md)）**；不得自行 merge／部署／輪替 |
| H+ 整合 | R 堆疊發佈時用 `codex/integration-hotfix-r7-20261102`（已含熱修 H1–H10）；照 [遷移演練](engineering/MIGRATION_REHEARSAL_R7_2026-11-02.md) 的步驟升級資料庫（一定要設 `DATABASE_URL`；沒有 alembic 版本的要先 stamp） | 熱修已進 `main`；PA-01～04 決定 | 整合候選已備妥，合成資料演練 13／13；正式資料副本**未演練** |
| 0 獨立審查 | 對隔離堆疊（I09 → Study R4）做獨立稽核；Owner 核准 §8 提議修訂 | — | 等待 Owner／稽核 |
| 1 合併候選 | 選定要進 `main` 的範圍（例如資料防護、3.12 開發環境、Study R1–R4）；合併前在正式資料副本跑 `scripts/repro/data_readiness.py`；在乾淨環境重跑完整回歸與瀏覽器 | 階段 0、H | 未開始；**不得自行 merge** |
| 2 品質量測 | Study 真模型評估（協議 v2 已登記）＋人類評分；翻譯保護層在真 NLLB 上量測佔位符損壞率 | 產品憑證與預算；評分者；可執行 NLLB 的環境 | BLOCKED（憑證、環境） |
| 3 正式遷移 | 3.12 正式映像、真 OAuth、回滾演練、相依稽核 | 階段 1；可連網環境 | NO-GO |
| 4 科學能力 | Gate D 或其他方法，先預先登記；真專家 gold 與 holdout | Owner 授權新模型／相依；專家 | DEFERRED／BLOCKED |
| 5 RELEASED | 合併＋部署＋部署後檢查 | 階段 1–3 | 無 |

每一階段只依其證據宣告完成；科學能力（階段 4）不阻擋前面的工程與寫作功能，但在通過前不得對外宣稱科學驗證。

## 6. 優化與交付規則（沿用）

實作前先讀需求 ID、現況證據與驗收案例；重用既有能力；不得以刪除原文、弱化納入規則、放寬權限或移除測試來達成新規格。
模型、網路、新相依與付費行為依 Owner 授權；測試只用合成或獲授權樣本與隔離資料。

## 7. 接手

接手順序：本檔（含有效規格與 §8 提議）→ [PROJECT_STATE.md](../PROJECT_STATE.md)（目前狀態與交接）→ 核對分支與 SHA → 待決的 Owner 決策與寫入權 → 程式、測試、證據 → 下一個授權的工作。

**對齊有效 SAI**：提議中，見 §8 PA-06（全文與修訂紀錄在 [v1.2.0 提議稿](spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md) §13 第 13 條、§19.1；依據 Owner 決策 OD-15）。Owner 核准啟用前不生效。

[接手文件](engineering/CLOUD_PRIMARY_HANDOFF.md) 是 R7 時點的歷史紀錄。

## 8. 提議修訂（待 Owner 核准；未核准前不是規範）

Study R2–R4 實作時發現下列契約需要明確化或修改。程式已在隔離分支實作與測試，**只有 Owner 核准後才成為規範並可合併**。

| 編號 | 影響條款 | 提議內容 | 理由 |
|---|---|---|---|
| PA-01 | v1.1.1 P0-AUT「教授邀請只給全專案 viewer／審閱權」 | 教授邀請的審閱權包含：稿件審閱（不變）、論文本身、研究者**明確請求審閱**的 Study 證據筆記。**不包含**研究者的 Study 自由筆記、AI 對話、研究矩陣與未分享的證據筆記。一般團隊 viewer、被 owner 改成 editor 的教授不受影響。**R3／R4 擴充（同樣待核准）**：AI 對話的排除也適用於 Literature 與 PAQ；依 Owner 建議也排除 Literature 文獻庫閱讀筆記（書目與篩選決定仍可見）；段落出處中未請求審閱的證據筆記只顯示「有連結」；舊 MentorLink 導師預設不變，由 `REVIEW_SCOPE_LEGACY_MENTORS` 選擇是否收窄 | 改版前探針：教授可讀私人筆記、對話與所有筆記；導師 API 也回傳筆記與整段對話（P1）；R3 權限矩陣另發現 Literature／PAQ 對話可讀 |
| PA-02 | v1.1.2 SCI-ADV §2（文字對齊不是科學證明） | 把「引文在原文中找到」（`quote_match`／`text_match`）與「引文支持陳述」（`claim_support`）定為兩個欄位；後者只能由研究者設定並記錄設定者；禁止用「verified／已驗證」描述引文比對；比對不得改變科學記號（不用 NFKC）；同段多處無法唯一定位時不得給精確位置 | 落實既有原則的資料契約 |
| PA-03 | v1.1.0 COL-03（可分辨誰的意見、誰可確認） | Study 證據筆記只有作者能直接改寫與請求審閱；其他成員提出只追加的建議，由作者接受或不採用；被取代的內容保留在修訂紀錄 | 改版前 editor 可覆寫 owner 已接受的解讀 |
| PA-04 | P0-AUT（HTTP DELETE → owner） | 無法復原的刪除不論用哪個 HTTP 方法都比照 DELETE：刪除論文（含原始 PDF）只限 owner；Study 對話只限建立者或 owner，沒有建立者紀錄的舊對話只限 owner | R4 寫入矩陣：editor 可用 POST 刪除論文與 owner 的對話，繞過 DELETE → owner 的規則 |
| PA-05 | 全體（新增 v1.2.0，不改 v1.1.x 條款） | 把商用等級驗收（G1–G11、R0／R1／R2、U1–U7、F1–F8、Round 3 評分）與 Owner 決策 OD-01～OD-13（OD-11 屬 ASR，不適用；OD-13 於 2026-12-12 依 SAI 審查 r1 補入）納入 SAI；整理架構、資料契約、科學不變條件、安全、發佈關卡、禁止行為與啟用程序；NOUS PTSC Track 1（EXP-PTSC-T1-001）列為實驗性科學候選，Track 2 與 NOUS Core 維持 HOLD。全文：[v1.2.0 提議稿](spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md) | Owner 2026-12-12 治理規則；商用等級條件原本只在專案外，Round 2／3 沒有進 repo |
| PA-06 | 全體（代理的工作程序；不改 v1.1.x 條款） | Owner 核准啟用 SAI 的版本之後，每一個做實作或審查的代理先讀**有效的** SAI 並對齊；不一致時只能當缺陷修（附先紅的測試）或寫成提議修訂，不得默默改變行為或規格、不得放寬條件。全文與第 7 節欄位：[v1.2.0 提議稿](spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md) §13 第 13 條、§19.1。啟用前先依 OD-15 (b) 向 Owner 報告定位 | Owner 決策 OD-15 (c)（2026-12-12 12:30 UTC）；2026-12-12 `a1b315b` 曾把它直接寫進本檔 §7，沒走提議登錄（SAI 審查 r2 RT-SAI2-02），Fix 5 改登錄為 PA-06 |
| PA-07 | ACCEPTANCE_CRITERIA 的 Round 2／Round 3「通過」；v1.2.0 §8、§10（審查程序；不改功能條件與 v1.1.x 條款） | 程式審查與 SAI 治理稽核都要連續兩位不同的全新審查者各自 **>95** 且無 Critical／High 才算通過（原本 >90）；取消 5 輪上限，連續兩輪沒有進步就停下回報；門檻不得降低。**只加嚴**。全文與第 7 節欄位：[v1.2.0 提議稿](spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md) §10、§19.2 | Owner 決策 OD-16（2026-12-12 15:04 UTC），原話「改成95分」。門檻本身依 OD-16 即時運作；寫進 SAI 的文字是提議 |
| PA-08 | v1.2.0 §13 禁止行為（代理的工作程序；不改功能條件與 v1.1.x 條款） | 推上 GitHub 的任何 commit 或 PR 都不得有 AI 署名：作者與提交者不得是 AI 身分，訊息與 PR 說明不得有 `Co-Authored-By`（AI）或「Generated with …」之類字樣。推送前用 `git log origin/main..HEAD --format='%an %ae %cn %ce %B' \| grep -iE 'co-authored\|generated with\|anthropic\|claude'` 檢查。**不算 AI 署名的命中（例外）**：機器路徑（如 `/home/claude`），以及已推送的歷史 commit 訊息裡的 CI 觸發分支萬用字元 `claude/**`（目前唯一的這種命中是 `055ab1a`）；不得為了這種命中改寫已推送的歷史（修訂 6）。全文與第 7 節欄位：[v1.2.0 提議稿](spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md) §13 第 14 條、§19.3 | Owner 決策 OD-17（2026-12-14），原話「以後所有推上GitHub的都不準有Ai署名」；規則本身依 OD-17 即時運作，寫進 SAI 的文字是提議 |

### 8.1 PA-01～PA-04 的修訂紀錄（2026-12-12 補；欄位同 v1.2.0 提議稿 §19）

這四個提議的程式**已在商用等級分支上執行**（起點 `a0f0c32` 含 Study R2–R4 的實作），CI 與審查都在這個行為上評分，但它們**仍是提議、不是規範**。
合併商用等級分支前，Owner 必須逐一決定核准或排除（PROJECT_STATE.md §8；v1.2.0 提議稿 §18 C-02）。
下表的實作與測試位置是 2026-12-12 在 `ff2a0bf` 上用 `grep` 核對過的；「相容與遷移」「回退方式」是依交付文件與程式整理的 [reported：各交付文件]，沒有實際演練過回退。

| 欄位 | PA-01 教授審閱範圍 | PA-02 引文比對 ≠ 支持 | PA-03 證據筆記所有權 | PA-04 不可復原的刪除比照 DELETE |
|---|---|---|---|---|
| 前一版 | v1.1.1 P0-AUT（教授邀請＝全專案 viewer／審閱權） | v1.1.2 SCI-ADV §2 | v1.1.0 COL-03 | v1.1.1 P0-AUT（HTTP DELETE → owner） |
| 提議的變更 | 見上表 PA-01（含 R3／R4 擴充：Literature、PAQ 對話與文獻庫閱讀筆記也排除；`REVIEW_SCOPE_LEGACY_MENTORS` 決定舊導師是否收窄，預設 `keep`） | 見上表 PA-02 | 見上表 PA-03 | 見上表 PA-04 |
| 理由與證據 | Study R2 改版前探針：教授可讀私人筆記與對話（P1）（[R2 交付](engineering/STUDY_R2_DELIVERY_2026-10-26.md) §1）；R3 權限矩陣 | 同上 P2：NFKC 把 `10²` 判成 `102`、沒有字界、「verified」用詞 | 同上：editor 可覆寫 owner 已接受的解讀 | [R4 交付](engineering/STUDY_R4_DELIVERY_2026-10-27.md) §2：editor 用 POST 刪論文與 owner 的對話 |
| 影響的需求與介面 | COL-01、P0-AUT；`app/security.py`（審閱範圍判斷、`REVIEW_SCOPE_LEGACY_MENTORS`）；Study、Literature、PAQ、Manuscript 的讀取路由與 Socket；導師 API | SCI-ADV §2；Study 證據筆記欄位 `quote_match`／`claim_support`；回答卡用詞 | COL-03；Study 證據筆記的寫入與建議 API、修訂紀錄 | P0-AUT；論文刪除（含原始 PDF）、Study 對話刪除 |
| 相容與遷移 | 沒有資料庫遷移；舊 MentorLink 導師預設不變（`keep`） | 舊筆記可讀（`test_study_r2.py::test_b9_no_verified_vocabulary_and_legacy_notes_are_readable`）；欄位改名在讀取時相容 | 被取代的內容保留在修訂紀錄；沒有資料庫遷移 | 新對話記錄 `created_by`；沒有建立者紀錄的舊對話只有 owner 能刪 |
| 影響的測試與驗收條件 | `test/unit/test_study_r2.py::test_b1_professor_review_scope_cannot_read_private_study_work`～`::test_b6_owner_promoting_professor_to_editor_restores_full_access`；`test/unit/test_acl_cross_module.py`；`test/unit/test_study_r6_seams.py`、`test/unit/test_manuscript_r6_seams.py`、`test/unit/test_paragraph_provenance.py`（教授部分）；驗收矩陣「Study 共研 R1／R2」COL-01 列、R3 PA-01 列 | `test/unit/test_study_r2.py::test_b7_strict_matching_does_not_change_scientific_meaning`、`::test_b8_duplicate_quote_in_one_paragraph_is_not_silently_resolved`、`::test_b9_no_verified_vocabulary_and_legacy_notes_are_readable`、`::test_b10_claim_support_is_set_only_by_the_researcher_and_needs_evidence`；矩陣 SCI-ADV §2 列 | `test/unit/test_study_r2.py::test_b11_non_author_cannot_overwrite_but_can_suggest`、`::test_b11_declined_suggestion_leaves_note_unchanged_and_author_edits_keep_history`、`::test_b12_only_the_author_requests_review`；矩陣 COL-03 列 | `test/integration_e2e/test_acl_write_matrix.py::test_irreversible_deletes_need_owner_or_creator`（**不在 CI**；`ci.yml` 只跑 `tests`、`test/unit`、`test/e2e`、`test/js`）；矩陣 R4「P0-AUT 寫入」列 |
| 要排除時的回退方式 | 把審閱範圍判斷改回「教授邀請＝全專案 viewer」；上列 B1–B6 等測試要改成 v1.1.1 的期望（這是 Owner 決定後的規格變更，不是放寬） | 回到 v1.1.2 原文的單一欄位語意；B7–B10 改期望；**不建議**回到 NFKC（會改科學記號） | 回到 editor 可直接改寫；B11–B12 改期望 | 回到只有 HTTP DELETE 限 owner；`test_irreversible_deletes_need_owner_or_creator` 改期望 |
| Owner 核准與啟用狀態 | **未核准**；程式已在分支執行 | **未核准**；程式已在分支執行 | **未核准**；程式已在分支執行 | **未核准**；程式已在分支執行 |
