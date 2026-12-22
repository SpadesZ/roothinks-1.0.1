# Roothinks 專案狀態（PROJECT_STATE）

> **2026-12-22（UTC）證據檢查（Fix 9 的每個修正）**：依 Owner 的證據規則（專案外 `root-phases/evidence-rule.md`，2026-12-22，由主聊天室轉述：問題與修法要有多個去重的來源和論證、不准亂修、程式要讓人看得懂），Fix 9 的 14 個發現（審查 f 的 H1、M1、M2、L1～L3 各一部分、L5；SAI 稽核 r6 的 M1、L1～L5、I1）在 [docs/commercial-grade/EVIDENCE.md](docs/commercial-grade/EVIDENCE.md) 各有一節：問題與重現、來源（標題、發布者、網址、讀取日期）、論證、為什麼選這個修法。每項都有至少 2 個獨立來源（資安的 M1 有 5 個、M2 有 6 個）；**沒有任何修正因為找不到來源而還原，也沒有放寬任何安全收緊**。照來源調整了兩處（行為對使用者相同）：PAQ 的離開提醒只在有未儲存的修改時掛上（MDN、Chrome Page Lifecycle），「儲存分類軸」不用 inline `onclick`（MDN、web.dev、OWASP 的 CSP 建議；SAI 稽核 r7 L1 也指出這一顆）；另有只改可讀性的小修（README 的程式碼區塊沒關好、`collaboration.js`、`lava_setup.js`、兩處註解）。改程式的是這次的證據檢查 commit **`ef498b8`**，CI run **51054637944** 五個 job 都是 success（§2）。
> **第 7 輪報告（都在 `3824ad1` 上，分數照報告檔，reported）**：程式審查 g **78**（0/1/3/13，有 High 所以上限 80）；SAI 稽核 r7 **96**（0/0/1/4）、r8 **97**（0/0/1/4）。**程式審查循環暫停，等 Owner**：依 OD-16，程式審查連續兩輪沒有進步（第 5～7 輪 85→80→78），停下回報；要不要繼續修由 Owner 決定（§5、§8 第 19 項）。SAI 稽核 r7、r8 是連續兩位不同的全新稽核者各自 >95 且沒有 Critical／High，**依報告分數符合 OD-16 的 SAI 稽核通過條件**；啟用仍要先做定位報告（OD-15 (b)）再過 Owner Gate（§8）。第 7 輪的發現這次沒有處理（範圍只限 Fix 9 的證據；r7 L1 的 Fix 9 那一顆 inline handler 除外），列在 §6 與 §10。

> **2026-12-22（UTC）Fix 9**：Owner 在 2026-12-22 05:35 UTC 選擇繼續修（OD-19，「Great 那你可以繼續做了 root那邊的」，方案 1：四個系統都繼續修；OD-16 的「連續兩輪沒進步就停下回報」已回報，Owner 選擇繼續）。Fix 9 處理了第 6 輪的兩份報告（分數照報告檔，reported）：程式審查 f **80**（0/1/2/6，High 上限），SAI 稽核 r6 **95**（0/0/1/5，未 >95）。程式：H1 PAQ 手寫分類軸的「儲存分類軸」、未儲存狀態與離開提醒（`d006bd6`）；M1 /setup 不再把遮罩過的 API key 存回去（`0b5abea`）；M2 `flask create-user` 建立帳號與第一個管理者（`27f45c8`）；L1～L3 各一部分（`b33707b`）。SAI 文件：r6 的 M1、L1～L5、I1（v1.2.0 修訂 6）。逐項見 §7；沒修的進 §10。最後一個改程式或 SAI 的 commit `6954d6e`，CI run 50989405259 五個 job 都是 success；dependency-audit（只報告）新找到 `pillow`、`transformers` 兩個 advisory，相依沒改（§6、§10）。下一步：全新的審查 g 與 SAI 稽核 r7（§5）。

> **2026-12-14 歷史改寫與 2026-12-19 分支改名（SAI 審查 r5 H1；Fix 8 更正本段）**：2026-12-14 Owner 在主聊天室訂了規則「以後所有推上GitHub的都不準有Ai署名」（OD-17），主聊天室隨後**改寫了整條工作分支的歷史**：每個 commit 的檔案內容（tree）不變，但 `900394e` 之後的 SHA 全部換新。本檔與 SAI 文件在 2026-12-14 以前寫下的 SHA 是改寫前的，不在任何遠端分支上；歷史紀錄保留原文，新舊對照（逐列核對 tree 相同）在 [docs/commercial-grade/SHA_MAP_2026-12-14.md](docs/commercial-grade/SHA_MAP_2026-12-14.md)。tree 相同，所以舊 SHA 上的 CI 與先紅證據對同一份內容仍然有效。2026-12-19 工作分支從 `claude/commercial-grade-20261211` 改名成 `commercial-grade-20261211`（OD-18，Owner 主頻道 12:57 UTC「同意 改完就可以開始你剛剛要做的動作了」），從改寫後的 `7a34a35` 開出，**沿用改寫後的歷史，沒有再改寫**；舊分支先保留，等 Owner 確認後再刪。改名 commit 是 `a512954`（只改分支名稱、CI 觸發條件與文件），CI run 50490279514 五個 job 都是 success [verified：2026-12-19 `gh api .../actions/runs/50490279514/jobs`]。所有 commit 的作者與提交者都是 Owner 帳號，沒有 AI 署名。**更正（Fix 9，SAI 審查 r6 M1）**：Fix 8 在這裡寫檢查指令「只有機器路徑」不對；照原樣跑 `git log origin/main..HEAD --format='%an %ae %cn %ce %B' | grep -iE 'co-authored|generated with|anthropic|claude'`，實際只有一行，而且不是機器路徑：`055ab1a` 的訊息「Two jobs, triggered on push to claude/** and on pull_request:」（CI 觸發分支的萬用字元，不是 AI 署名）；機器路徑的命中是 0 [verified：2026-12-22 Fix 9 推送前，289 個 commit，作者與提交者全部是 `SpadesZ <rickiekuo1203@gmail.com>`]。PA-08 已把這種命中寫成例外（v1.2.0 提議 §13 第 14 條、修訂 6）：不為它改寫已推送的歷史。

> 這是 Roothinks **唯一的動態進度入口**（Owner 治理規則 OD-12，2026-12-12）。規格不寫在這裡：規格看 [docs/SAI.md](docs/SAI.md)。
> 每次重大的實作、研究、審查、整合或 Owner 決策之後都要更新本檔。
>
> 標記：**[verified]** 本次親自核對（附指令或證據）；**[reported]** 來自報告（註明哪份）；**[assumed]** 推定；**[proposed]** 提議；**[unknown]** 不知道。
> 沒有證據不寫 PASS。測試數字不手抄，連到 CI 紀錄或報告。
>
> 為什麼選本檔、不用 SAI.md §3：SAI.md §3 停在 R7（2026-11-02），而且規格和進度混在同一檔，每次更新進度都會改到規格檔的 SHA。
> 現在規格（SAI.md）與進度（本檔）分開，SAI.md §3 留作 R7 時點紀錄，並在檔頭指向這裡。只有一個進度入口。
>
> 本版（2026-12-22，UTC）由證據檢查代理更新：記錄 EVIDENCE.md、照來源做的兩個調整、第 7 輪的分數與程式審查循環暫停。前一版（2026-12-22）由 Fix 9 修正代理更新：記錄 Round 3 審查 f、SAI 審查 r6、OD-19、Fix 9 的程式修正與 SAI 文件修正（v1.2.0 修訂 6）。再前一版（2026-12-19）由 Fix 8 修正代理更新。本檔凡標 [verified] 的，都是 Fix 9 或更早的版本在完整歷史的 clone 上重跑過的（各處註明）；2026-12-14 以前寫的 SHA 見檔頭的對照表。
> **不會過時的記法**（SAI 審查 r2 RT-SAI2-01）：§1、§2 記的是「**最後一個改程式或 SAI 的 commit**」與它的 CI run。之後只改本檔、REPORT.md、HANDOFF.md 的 commit 不會讓這兩節過時；任何改到程式、測試、`.github/`、`docs/SAI.md`、`docs/spec/` 或 `docs/commercial-grade/ACCEPTANCE_CRITERIA.md`（Fix 7 起，SAI 審查 r4 L1）的 commit，都要在同一個 commit 更新 §1、§2、§7、§14（commit 自己的 SHA 量不到，所以由下一個只改本檔的 commit 補上 SHA 與 CI）。

## 1. 有效 SAI 版本、啟用狀態與規格 SHA

- **有效規格**：SAI v1.1.0（凍結）＋ v1.1.1 ＋ v1.1.2，入口 [docs/SAI.md](docs/SAI.md) §0 [verified：讀 SAI.md §0]。
  v1.1.1／v1.1.2 在 SAI.md §0 標「已核准」，但 **repo 裡沒有 Owner 原話**，實際依據是 repo 擁有者 `SpadesZ` 帳號的提交（`52f7287`、`582e646`、`900394e`）；已請 Owner 確認（§8 第 3 項）。在確認前效力不變 [verified：`git log --format='%h %ad %an' -- docs/spec/…`]。
- **規格 SHA（固定）**：SAI.md §0 每個版本都釘了固定的 commit 與 blob（不是會變的指令）：v1.1.0 `60cf9f7`、v1.1.1 `52f7287`、v1.1.2 `900394e`。
  有效條款檔整體最後一次改動是 **`900394e`**（2026-10-24）[verified]；重跑方法（要完整歷史，`git rev-parse --is-shallow-repository` 必須是 `false`）：
  `git log -1 --format=%h -- docs/spec/roothinks_SAI_v1.1.0_2026-10-23.md docs/spec/roothinks_SAI_v1.1.0_2026-10-23.pdf docs/spec/roothinks_SAI_v1.1.1_2026-10-24.md docs/spec/roothinks_SAI_v1.1.2_2026-10-24.md` → `900394e`。
- **條款檔 blob**（`git rev-parse 900394e:<路徑>`，與 HEAD 相同）[verified]：v1.1.0 md `0650fc3307133df081184b9f73cc1e7aee598026`、v1.1.0 pdf `f7caf683fda3c890557d7539fb96788b31ecebee`、
  v1.1.1 `46c4b75d98bc4c0203cecc49f8eb81f9c228f7bc`、v1.1.2 `75b9e319508062b97e69101410890bfba9d69a85`。
- **入口與登錄表 `docs/SAI.md`**：最後改動是 **`6954d6e`**（Fix 9 的 SAI 文件 commit），blob `b67c11bf40d16d94b700e953797259fa8e1889ee` [verified：`git log -1 --format=%h -- docs/SAI.md`；`git rev-parse 6954d6e:docs/SAI.md`]：檔頭補記、§0 v1.2.0 列寫修訂 6、§8 刪掉 PA-08 列前的空行（SAI 審查 r6 L1）、PA-08 列寫明檢查的例外（r6 M1）。前一版 **`b646166`**（Fix 8：檔頭補記歷史改寫與改名、§0 v1.2.0 列加改寫後的 SHA（修訂 5）、§3 註改回歷史寫法、§8 加 PA-08），blob `6115733c560de8e6ec0673fbfd5b894358e3ac24` [verified：`git rev-parse b646166:docs/SAI.md`]。再前一版 `a512954`（2026-12-19 分支改名，只改 §3 註的分支名稱），blob `a1c2335f3a1013ded0631cd1720015919ae452e5` [verified：`git rev-parse a512954:docs/SAI.md`]；再前一版是 Fix 7 的 `0d1c23a`（改寫後 `092b8b2`），blob `5f67bb90d65ca0ad482a15eba3ddaba522aa7508` [verified：`git rev-parse 092b8b2:docs/SAI.md`]。更早的（`2b9832a`→`dd0b246`、`adc007f`→`f7696d2`）見對照表。
- **商用等級驗收條件 `docs/commercial-grade/ACCEPTANCE_CRITERIA.md`**（現行運作的量化條件，SAI.md §0 已登錄）：最後改動是 **`6954d6e`**（Fix 9），blob `e37347585a44d3b5edf4e5b67ea9fd8891c5d363` [verified：`git rev-parse 6954d6e:docs/commercial-grade/ACCEPTANCE_CRITERIA.md`]：G7 照專案外原檔 2026-12-19 15:08Z 版（sha256 `153944d0…`）逐字補上加註「（12-14 改寫歷史後同內容的 commit 是 ba95f51）」，HTML 註解記錄同步（SAI 審查 r6 I1）；只加註，條件不變。前一版 **`b646166`**（Fix 8：只在 HTML 註解補記 G1 改名的同步與 G7 `b0e68bc`→`ba95f51`；條件文字不變），blob `d24a0f4b867aefb0e7cbc984449212ae62c6ffd6` [verified：`git rev-parse b646166:docs/commercial-grade/ACCEPTANCE_CRITERIA.md`]。再前一版 `a512954`（G1 分支名稱照專案外原檔同步），blob `d54ce09dff1ea30ae8d564df56cbb71e586c2995`；再前一版是 Fix 6 的 `2b9832a`（改寫後 `dd0b246`），blob `f65e7d20d906f035d5378620665db04677a7a4bc` [verified：`git rev-parse <commit>:docs/commercial-grade/ACCEPTANCE_CRITERIA.md`]。去掉 repo 版的 HTML 註解後，和專案外原檔（15:08Z 版）`diff` 沒有差異 [verified：2026-12-22 Fix 9]（SAI 審查 r6 I1 指出 2026-12-19 的說法在原檔加註後不再成立）。驗收矩陣不釘：它是證據登錄，每次加測試都會改。
- **提議中**：v1.2.0 商用等級修訂 [docs/spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md](docs/spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md)，**修訂 6**（Fix 9：PA-08 檢查的例外、§12 加 OD-19、§16 補 PA-08 與 OD-17～OD-19、§17.1 重量、§3 行號改常數名、§19.3 更正、§19.5；不改任何條件；最後改動是 **`6954d6e`**，blob `760a85aa6fc1ee0fe04c2efe671142468248bd7c` [verified：`git rev-parse 6954d6e:<路徑>`]）。修訂 5（Fix 8：歷史改寫與改名的勘誤、§12 加 OD-17／OD-18、§13 第 14 條 PA-08、§17.1 重量四份 sha256、§19.3／§19.4；不改任何條件）——**未啟用，等 Owner Gate**；
  修訂 5 是 **`b646166`**，blob `c882053a5047e48ad401fb6b86cf06903c11cf10` [verified：`git rev-parse b646166:<路徑>`]；前一版 `a512954`（只改「適用分支」名稱），blob `aee7072f0d819b2bdbe87465aa0b9103326f9f5a`；修訂 4 是 `0d1c23a`（改寫後 `092b8b2`，blob `12d610ca41ea25cc5c4fc3f1e3d2590bce5d917f`），修訂 3 `2b9832a`（改寫後 `dd0b246`），修訂 2 `adc007f`（改寫後 `f7696d2`），修訂 1 `5efcb78`（改寫後 `b492f0a`）[verified：`git rev-parse <commit>:<路徑>`；對照表]。
- **PA-01～PA-04**：仍是提議 [verified：SAI.md §8]，但**程式已在本分支執行**（起點 `a0f0c32` 帶進來；改寫後同一個 tree 是 `1b5c2ac`）；各自的修訂紀錄在 SAI.md §8.1。合併前必須由 Owner 逐一決定（§8）。
- **PA-05**（v1.2.0 全文）、**PA-06**（Owner 核准啟用後，代理要對齊有效 SAI；OD-15 (c)）、**PA-07**（程式審查與 SAI 稽核的通過門檻 >95，只加嚴；OD-16）、**PA-08**（推上 GitHub 的內容不得有 AI 署名；OD-17，Fix 8 登錄，v1.2.0 §13 第 14 條、§19.3）：提議，未啟用 [verified：SAI.md §8；v1.2.0 §13 第 13 條、§19.1、§19.2]。
  PA-07 的門檻本身依已核准的 Owner 決策 OD-16 即時運作（2026-12-12 15:04 UTC 起），`docs/commercial-grade/ACCEPTANCE_CRITERIA.md` 兩處「通過」已逐字同步成專案外原檔的新文字 [verified：`diff`，只差 repo 版的 HTML 註解]。
- **證據狀態**（Owner 證據規則，2026-12-22）：Fix 9 的每個修正都有 EVIDENCE.md 的一節與來源 [verified：讀 `docs/commercial-grade/EVIDENCE.md`]；更早的修正（Fix 3～Fix 8）不在這次範圍，還沒有 EVIDENCE.md 的節。這次沒有改 `docs/SAI.md`、`docs/spec/`、`ACCEPTANCE_CRITERIA.md`，上面三份的最後改動與 blob 不變（仍是 `6954d6e`）。
- **實驗性科學候選**：NOUS PTSC Track 1 / EXP-PTSC-T1-001，未啟用（只有模擬）[verified：`experiments/EXP-PTSC-T1-001/prereg.md` 檔頭]。Track 2 與 NOUS Core：HOLD。

## 2. 目前階段、里程碑、分支與實作 SHA

- **階段**：商用等級 Round 3（前端與 UX）。**程式審查循環暫停，等 Owner**（OD-16：連續兩輪沒有進步，85→80→78）。最近一輪（第 7 輪，都在 `3824ad1` 上）：Round 3 **審查 g 78 分**（0/1/3/13，有 High 所以上限 80）、**SAI 稽核 r7 96 分**（0/0/1/4）、**SAI 稽核 r8 97 分**（0/0/1/4）[reported：專案外 `root-phases/reviews/roothinks-r3g.md`、`sai-roothinks-r7.md`、`sai-roothinks-r8.md` 第 1 行]。前一輪：審查 f（第 6 輪）80（0/1/2/6）、SAI 審查 r6 95（0/0/1/5）[reported]；再前一輪：審查 e 85、SAI 審查 r5 80。
  依 **OD-16**（2026-12-12 15:04 UTC，「改成95分」）通過門檻是連續兩位不同的全新審查者各自 **>95** 且無 Critical／High，程式審查與 SAI 稽核都一樣。程式審查還沒有任何一輪 >95（最高 86）。SAI 稽核 r4 96、r5 80（有 High）、r6 95、**r7 96、r8 97**：r7 與 r8 是連續兩位全新稽核者各自 >95 且沒有 Critical／High，依報告分數符合 OD-16 的通過條件 [reported]。程式審查第 5、6 輪沒有進步（85→80）時依 OD-16 停下回報，Owner 選擇繼續修（OD-19，2026-12-22 05:35 UTC）；Fix 9 後第 7 輪是 78，**又連續兩輪沒有進步，再次停下回報、等 Owner**。
  **證據檢查**（2026-12-22）：Fix 9 每個修正的來源與論證在 `docs/commercial-grade/EVIDENCE.md`（§1）。
  **Fix 9**（2026-12-22）處理了審查 f 的 H1、M1、M2、L1～L3 各一部分、L5，SAI 審查 r6 的 M1、L1～L5 與資訊項 I1（§3、§7）；L4、L6 與 L1～L3 的其餘部分進待辦（§10）。下一步是全新的 Round 3 審查 g 與全新的 SAI 審查 r7（§5）。
  **Fix 8** 處理了審查 e 的 M1～M4、L1、L2、L4、L6、L8，SAI 審查 r5 的 H1、M1、L1～L3（§3、§7）；L3、L5、L7 與 M3 的「每人 AI 額度」進待辦（§10）。下一步是全新的 Round 3 審查 f 與全新的 SAI 審查 r6（§5）。
- **工作分支**：`commercial-grade-20261211`（origin＝`SpadesZ/roothinks-1.0.1`）。
- **最後一個改程式或 SAI 的 commit**：**`ef498b8`**（2026-12-22 證據檢查；改 `app/static/js/paq_initial.js`、`paq_interact.js`、`collaboration.js`、`lava_setup.js`、`app/templates/paq.html`、`app/llm_service/llm_routes.py`、`app/auth/cli.py`，新增兩個測試，加 `docs/commercial-grade/EVIDENCE.md`；沒有改 SAI 文件），CI run **51054637944 success**，五個 job 都是 success（unit 157635202784、dependency-audit 157635203306、security-regressions 157635203440、e2e 157635203565、frontend-js 157635203679）；unit job log「2311 passed, 51 skipped」，e2e（Chrome）「89 passed」且 `take_screenshots.py --strict`「91 screenshots, 0 failures」，security-regressions「63 passed」；dependency-audit（只報告）兩次都是「Found 2 known vulnerabilities」，就是 §6 已列的 `pillow` GHSA-rr9w-vmjp-9cg9 與 `transformers` GHSA-p9cj-vqc4-6qf6，相依沒改 [verified：2026-12-22 `gh api .../actions/runs/51054637944/jobs` 與 job log；`git log -1 --format=%h -- app test tests .github docs/SAI.md docs/spec docs/commercial-grade/ACCEPTANCE_CRITERIA.md` → `ef498b8`]。之後只改本檔、REPORT.md、HANDOFF.md 的 commit 不會讓這一行過時。
  前一個記錄：**`6954d6e`**（Fix 9 的 SAI 文件 commit；同一次推送的程式與測試 commit 是 `d006bd6` H1、`0b5abea` M1、`27f45c8` M2、`b33707b` L1～L3），CI run **50989405259 success**，五個 job 都是 success（e2e 157416107411、unit 157416107772、dependency-audit 157416107876、security-regressions 157416107909、frontend-js 157416107971）；unit job log「2309 passed, 51 skipped」，e2e（Chrome）「89 passed」且 `take_screenshots.py --strict`「91 screenshots, 0 failures」，security-regressions「63 passed」[verified：2026-12-22 gh api 與 job log；`git log -1 --format=%h -- app test tests .github docs/SAI.md docs/spec docs/commercial-grade/ACCEPTANCE_CRITERIA.md` → `6954d6e`]。**dependency-audit 這次找到 2 個已知漏洞**（這個 job 只報告、不擋，所以是 success）：`pillow 13.0.0` GHSA-rr9w-vmjp-9cg9（報告沒有列修正版本）、`transformers 5.10.4` GHSA-p9cj-vqc4-6qf6（修正版本 5.25.0）；`424e91e` 的 run 50505348254（2026-12-19）兩次都是 “No known vulnerabilities found”，Fix 9 沒有改任何相依，是之後新公布的 advisory（§6）。`3824ad1`（只改本檔、REPORT、HANDOFF）的 CI run 50991387833 五個 job 都是 success [reported：roothinks-r3g §5、sai-roothinks-r7 表頭]。
  前一個記錄：**`c6f3b77`**（只改 `test/e2e/test_e2e_paq_promote_guard.py` 與 `test/e2e/take_screenshots.py`：等轉正確認框淡入結束再操作），CI run **50500713991 success**，五個 job 都是 success（frontend-js 155823212049、security-regressions 155823212261、dependency-audit 155823212324、unit 155823212376、e2e 155823212407）；unit job log「2294 passed, 51 skipped」，e2e（Chrome）「85 passed」且 `take_screenshots.py --strict`「87 screenshots, 0 failures」，dependency-audit 兩次 “No known vulnerabilities found” [verified：2026-12-19T14:56Z gh api 與 job log；`git log -1 --format=%h -- app test tests .github docs/SAI.md docs/spec docs/commercial-grade/ACCEPTANCE_CRITERIA.md` → `c6f3b77`]。之後只改本檔、REPORT.md、HANDOFF.md 的 commit 不會讓這一行過時。原因：只改本檔的 `b70f1ad` 的 CI run 50499709087 **e2e 失敗**（e2e job 155820101145：1 failed、84 passed；其他 4 個 job 成功）——`test_e2e_paq_promote_guard.py` 第 3 步按「取消」後確認框沒有關。Bootstrap 在淡入動畫還沒結束時會忽略關閉（`hide()` 在 `_isTransitioning` 時直接 return），測試只等「看得見」就按，Chrome 上偶爾太快。改成等 `shown.bs.modal` 再操作；截圖腳本的同一步也改 [verified：gh api 與 job log；本機 WebKitGTK 連跑 3 次都過]。CI 的失敗截圖 artifact 這台機器下載不到（下載主機被擋，不繞過）。
  前一個記錄：**`b646166`**（Fix 8 的 SAI 文件 commit；同一次推送的 9 個程式與測試 commit（`abbb512`..`5fb7dc7`） 見 §3、§7 的 Fix 8 表），CI run **50497559082 success**，五個 job 都是 success（frontend-js 155813482648、e2e 155813482847、security-regressions 155813482855、unit 155813482869、dependency-audit 155813482937）；unit job log「2294 passed, 51 skipped」，e2e（Chrome）job log「85 passed」且 `take_screenshots.py --strict`「87 screenshots, 0 failures」，security-regressions「63 passed」，dependency-audit 兩次 pip-audit 都是 “No known vulnerabilities found” [verified：2026-12-19T14:25Z `gh api .../actions/runs/50497559082/jobs` 與 job log；`git log -1 --format=%h -- app test tests .github docs/SAI.md docs/spec docs/commercial-grade/ACCEPTANCE_CRITERIA.md` → `b646166`]。之後只改本檔、REPORT.md、HANDOFF.md 的 commit 不會讓這一行過時。
  前一個記錄：`a512954`（2026-12-19 分支改名：`ci.yml` 觸發條件、SAI.md、v1.2.0 提議稿、ACCEPTANCE_CRITERIA 的分支名稱），CI run **50490279514 success**，五個 job 都是 success（dependency-audit 155791221117、frontend-js 155791221297、security-regressions 155791221302、unit 155791221332、e2e 155791221368）[reported：sai-roothinks-r5 的表頭；Fix 8 用 `gh api .../runs/50490279514/jobs` 重查五個都是 success]。
- **Fix 7 最後一個改程式或 SAI 的 commit（歷史紀錄；改寫前 SHA）**：**`ae4b6a6`**（改寫後 `76a2ee0`，tree 相同；Fix 7 的第 4 個 commit，修 Chrome 上往回的鍵盤陷阱），CI run **49010248870 success**，五個 job 都是 success（unit 150747412879、dependency-audit 150747413017、frontend-js 150747413065、e2e 150747413122、security-regressions 150747413152）；unit job log「2274 passed, 51 skipped」，e2e job log「81 passed」，dependency-audit 兩次 pip-audit 都是 “No known vulnerabilities found” [verified：gh api 與 job log，2026-12-12T18:38Z UTC]。Fix 7 的第 1 個 commit `9241fd4` 改程式與測試（審查 d 的 H1、M1～M3、Low），第 2 個 `0d1c23a` 改 SAI 文件與本檔；`0d1c23a` 的 CI run 49007372213 **失敗**：e2e job 150738011534 在 Chrome 上 `test_keyboard_only_write_save_push_export_puts_the_new_text_in_the_docx` 失敗（1 failed、80 passed），其他 4 個 job 成功。原因：Chrome 把卡片內文（內層 contenteditable）當成自己的編輯根，Tab 直接落在 `.card-content`，測試只認 WebKit 的 `#editorCanvas`；第 3 個 commit `a4a287d` 讓測試兩種都認（要求不變：焦點在章節編輯、插入點在卡片內文），並讓 `manuscript_soed.js` 的插入點處理改聽 `focusin`。`a4a287d` 的 CI run 49008684806 仍失敗（e2e job 150742314669，同一個測試，其他 4 個 job 成功）：Chrome 上 Shift+Tab 在卡片內文與卡片按鈕之間繞圈，回不到「存成新版」——**這是 Fix 7 的 H1 修正在 Chrome 上造成的往回鍵盤陷阱**（Shift+Tab 從卡片按鈕退回畫布時，插入點處理把插入點搬回卡片內文，Chrome 的焦點跟著回去）。第 4 個 commit `ae4b6a6`：從畫布裡面退回畫布時不搬插入點，卡片動作列在 DOM 裡移到內文之後（畫面位置不變，CSS 絕對定位），各瀏覽器的 Tab 順序都是「內文 → 推送／儲存／引用 → 離開卡片」。本機沒有 Chrome（下載被擋，不繞過），Chrome 的結果以 CI 為準（run 49010248870 的 e2e job 用 Chrome，81 passed）。
  [verified 方法：`git log -1 --format=%h -- app test tests .github docs/SAI.md docs/spec docs/commercial-grade/ACCEPTANCE_CRITERIA.md`；`gh api repos/SpadesZ/roothinks-1.0.1/actions/runs/<run>/jobs` 與 job log]。之後只改本檔、REPORT.md、HANDOFF.md 的 commit 是正常的，不會讓這一行過時。
  前一個記錄：`2b9832a`（Fix 6），CI run 48995337119 五個 job 都是 success（dependency-audit 150699067950、unit 150699068204、security-regressions 150699068247、e2e 150699068347、frontend-js 150699068355）；審查 d 也報告 `006cb64` 的 run 48996476241 success [verified：gh api；reported：roothinks-r3d §6]。
  再前一個：`388badf`（Fix 5），CI run 48984877688 五個 job 都是 success [verified：`gh api repos/SpadesZ/roothinks-1.0.1/actions/runs/48984877688/jobs`]。
  之後只改本檔、REPORT.md、HANDOFF.md 的 commit 是正常的，不會讓這一行過時；分支最新的 HEAD 用 §13 第 3 步的指令看。
- **分支起點**：`codex/integration-hotfix-r7-20261102` @ `a0f0c32`（R7＋熱修 H1–H10 的整合候選；2026-12-14 改寫後同一個 tree 是 `1b5c2ac`，見對照表）[reported：前一版本檔以 `git merge-base` 核對]。
- **main**：`9655546`，沒有包含任何 SAI v1.1.x 或商用等級工作；**沒有任何功能是 RELEASED** [verified：`git ls-remote origin refs/heads/main`；SAI.md §3]。
- **SAI 候選的位置**：都在工作分支上；origin 沒有 `sai/*` 分支 [verified：`git ls-remote origin 'refs/heads/sai/*'` 沒有輸出]。

## 3. 已完成的工作與已驗證的交付

| 範圍 | 內容 | 狀態與證據 |
|---|---|---|
| SAI v1.1.x 與 R1–R7 | 研究流程、證據錨點、審閱範圍、出處、多篇比較矩陣、雙語閱讀、權限矩陣、熱修 H1–H10 | 已實作並測於隔離分支，未合併 [reported：SAI.md §3、ACCEPTANCE_MATRIX] |
| CG Phase 0、Phase 1、Round 2 | R0-1、R0-2；R1-1～R1-7；G6–G11、R2-1～R2-7 | Round 2 第二位審查者 94 分（舊標準）[reported：專案外 `reviews/roothinks-r2.md`]；Round 3 審查 a 判 Round 1／2 條件達成（依 CI 與抽查）[reported：`reviews/roothinks-r3a.md`] |
| CG Round 3 第一批（Fix 3） | 非阻塞提示與確認框、PAQ 先預覽、導覽列與進度、白話錯誤頁、Study 比較進度與停止、解析／翻譯可停止、快速篩選、`[n]` 出處、上傳檔名 XSS、登入保留輸入、UX_TASKS／UX_BENCHMARK | 審查 a 評過（見 §7） |
| **Fix 4**（`f55fc73..ff2a0bf`，17 個 commit） | 處理 Round 3 審查 a 的 H1、H2、M1～M6、L1～L7（逐項見下表） | 已推送；`ff2a0bf` 的 CI run 48969969274 五個 job 都成功 [verified：gh api]；審查 b 評過（79 分），它的發現由 Fix 5 處理 [reported：roothinks-r3b] |
| **SAI 審查 r1 的修正** | RT-SAI-01～14 的文件修正；對照 F3 時找到的後端缺陷（`a8eba27`）；R1-2 測試加斷言（`b63103d`） | 已推送；SAI 審查 r2 評過（83 分，見 §7） |
| **Fix 5**（`a1b315b..388badf`，7 個 commit，另有本檔的收尾 commit） | 處理 Round 3 審查 b 的 M1～M6、L1～L4、L6、L9、L10（L3 只做一部分），SAI 審查 r2 的 RT-SAI2-01～11（逐項見 §7 的兩張表） | 已推送；CI run 48984877688 成功（§7）；Round 3 審查 c（86 分）與 SAI 審查 r3（90 分）評過，它們的發現由 Fix 6 處理 [reported：兩份報告第 1 行] |
| **Fix 6**（`8283c8f`、`2b9832a`，收尾 `006cb64`） | 處理 Round 3 審查 c 的 M1、M2、L2～L8（L7 是文件更正），SAI 審查 r3 的 RT-SAI3-M1、L1～L5；記錄 Owner 決策 OD-16（通過門檻 >95）並登錄提議 PA-07（逐項見 §7 的兩張表） | 已推送；CI run 48995337119 success；審查 d（80 分）與 SAI 審查 r4（96 分）評過，它們的發現由 Fix 7 處理 [reported：兩份報告的分數表] |
| **Fix 7**（四個 commit：程式與測試 `9241fd4`、SAI 文件與本檔 `0d1c23a`、Chrome 鍵盤修正 `a4a287d` 與第 4 個；最後一個改程式或 SAI 的 commit 見 §2） | 處理 Round 3 審查 d 的 H1、M1～M3、L1～L6、L11、L12（L4、L6 各只做一部分），SAI 審查 r4 的 L1～L6（逐項見 §7 的兩張表） | 已推送；CI 見 §2、§7；Round 3 審查 e（85 分）與 SAI 審查 r5（80 分）評過，它們的發現由 Fix 8 處理 [reported：兩份報告第 1 行] |
| **Fix 8**（e2e 偶發失敗修正 `c6f3b77`；程式與測試：`abbb512` M1、`ccccdf8` M2、`cf82a85` M3、`3c78f52` L2、`cdcd81f` L1、`a0a0d2e` L4／L8、`bd91475` L6、`69565b3`、`5fb7dc7`（兩個測試／匯出修正）；SAI 文件與本檔：`b646166`；之後的收尾只改本檔與 REPORT、HANDOFF） | 處理 Round 3 審查 e 的 M1～M4、L1、L2、L4、L6、L8，SAI 審查 r5 的 H1、M1、L1～L3（逐項見 §7 的兩張表）；舊→新 SHA 對照表 `docs/commercial-grade/SHA_MAP_2026-12-14.md` | 已推送；CI 見 §2、§7；Round 3 審查 f（80 分）與 SAI 審查 r6（95 分）評過，它們的發現由 Fix 9 處理 [reported：兩份報告第 1 行] |
| **Fix 9**（程式與測試：`d006bd6` H1、`0b5abea` M1、`27f45c8` M2、`b33707b` L1～L3 部分；SAI 文件與本檔：Fix 9 的 SAI 文件 commit；之後的收尾只改本檔與 REPORT、HANDOFF） | 處理 Round 3 審查 f 的 H1、M1、M2、L1（部分）、L2（部分）、L3（部分）、L5，SAI 審查 r6 的 M1、L1～L5、I1；記錄 OD-19（逐項見 §7 的兩張表） | 已推送；CI 見 §2、§7；**待 Round 3 審查 g、SAI 審查 r7** |

**Fix 4 逐項**（每列的 commit 訊息都有先紅紀錄 [reported]；標 [verified] 的是 Fix 4 之後的 SAI 修正與 Fix 5 親自核對；行號以註明的 commit 為準，之後可能偏移，以函式名為準）：

| 審查 a 發現 | Fix 4 做了什麼 | 核對 |
|---|---|---|
| H1 Manuscript AI 起草對話的儲存型 XSS | `manuscript_soed.js` 的對話泡泡、草稿卡、系統訊息改成文字節點（`RtSafeHtml.appendText`），按鈕改 `addEventListener`；章節／全文 HTML 經 `RtSafeHtml.sanitize`（新檔 `app/static/js/safe_html.js`）；兩位使用者的 e2e | **部分**。渲染點修好 [verified：讀 `manuscript_soed.js` 的 `addBubble`／`addDraftCard`；`test/js/test_manuscript_chat_escaping.cjs` 在 `f55fc73` 的程式上紅（「使用者訊息泡泡：不可信文字被寫進 innerHTML」），在 HEAD 綠]。**審查要求的「拿掉 `'unsafe-inline'`」沒有做**：`script-src` 仍有 `'unsafe-inline'`（`app/__init__.py:656`），模板仍有約 99 個 inline `onclick` [verified：`grep -rn 'onclick=' app/templates \| wc -l`]。**既有測試期望的刻意改變**（SAI 審查 r2 RT-SAI2-11）：`test/unit/test_fusion_push_fidelity.py` 原本只接受 `content`，`2661461` 改成也接受 `window.RtSafeHtml.sanitize(content)`，因為 H1 的修正讓推送內容先經安全過濾；這不是放寬驗收條件，G3 核對者要知道這一處 |
| H2 Study 比較在手機寬度不能開始 | `study.html` 小於 768px 時側欄蓋滿畫面寬；`test_e2e_flows.py::test_study_compare_at_phone_width`；F4 測試改查主要控制項的位置 | 程式有 `@media (max-width: 767.98px)`（`app/templates/study.html:119`）[verified]；e2e 在 CI 綠 [verified：run 48969969274 e2e job]；本機缺 CDN 跳過 |
| M1 PAQ 三欄在窄螢幕不堆疊 | `paq.css` 小於 992px 時堆疊 | `app/static/css/paq.css:192` 有 media query [verified]；`test_key_controls_are_reachable_at_phone_width[paq-*]` 在 CI 綠 [reported：CI 通過，沒逐項看 log] |
| M2 沒帶 pid 時落到別人的專案、權限頁編造角色 | 只落在自己的專案，否則回 Dashboard；不存在的專案 404；不是成員就說不是成員 | `test/unit/test_own_project_fallback.py` 在 `f55fc73` 上 **5 failed**、HEAD 全過 [verified：2026-12-12 在 `f55fc73` 的 worktree 重跑] |
| M3 內部代碼與英文標籤 | 翻譯剩下的標籤；e2e 固定禁字清單擴到 29 個；`/setup` 功能名稱改白話（`test_setup_task_labels.py`） | 清單只抓清單上的字（UX_TASKS 已寫明不是「沒有內部用語」）[verified：讀 `test/e2e/test_e2e_pages.py` 的 `LEAKED_TERMS`] |
| M4 轉正是死路、立方體錯誤訊息誤導 | 轉正後開正式研究並提示「前往找文獻」；立方體失敗依原因說明、不顯示 HTTP 代碼（`paq_routes._cube_failure`） | `app/core_pro/paq/paq_routes.py:364` @ `ff2a0bf`（`_cube_failure`；之後的 commit 讓行號偏移，以函式名為準）[verified：`git show ff2a0bf:app/core_pro/paq/paq_routes.py`]；`test_paq_cube_errors.py`、`test_e2e_paq.py` 在 CI 綠 [reported：CI]。**沒有完全解決**：審查 b M1 發現「沒有立方體就轉正」的正式研究仍是死路（不能補生成、「定題目」永遠未完成），Fix 5 `e6684c7` 修正 |
| M5 文件誇大或過時 | REPORT、HANDOFF、UX_TASKS 更正（`0a18a6e`） | REPORT 不再說「在本機、未推送」[verified：`git show 0a18a6e`] |
| M6 寫作任務沒有驗證 | UX_TASKS 加 T9；`test_e2e_manuscript.py::test_writing_task_draft_import_save_and_cite`；正確的起草假 LLM | 測試存在 [verified：grep]；CI 綠 [reported：CI] |
| L1～L5 | 表單錯誤在欄位旁、跳到主要內容、提示不擋按鈕、導覽列一行、HTML 不帶開發註解 | 跳到主要內容的連結在 `app/templates/_navbar.html:17` [verified]；其餘 [reported：`1b6bfb5` 訊息] |
| L6 CSP connect-src 太寬 | 只放行本站與 Google API | `test/unit/test_csp_connect_src.py` [verified：本機 unit 全過] |
| L7 卡片顯示 Unknown | 顯示「未填寫負責人」 | `app/static/js/dashboard.js` 的 `renderTempCards`（`ff2a0bf` 時是第 274 行，Fix 7 時是第 279 行；SAI 審查 r4 L3）[verified] |
| L8 PAQ 生成不能取消 | **沒做** | 仍是待辦（§6、§10） |

## 4. 目前的工作、負責 agent 與寫入權

- **現在沒有 agent 在改 Roothinks**：證據檢查代理（2026-12-22，本次）推完收尾的本檔就結束；程式審查循環暫停等 Owner [verified：本次工作]。Fix 9 修正代理在 2026-12-22 06:33Z 推完 `3824ad1` 後結束。
- **2026-12-14 的歷史改寫**由 Owner 主聊天室的 Claude 依 OD-17 做；**2026-12-19 的改名**（`a512954`、`92b8ebf`）由協調者派的工作代理依 OD-18 做（OD-18 的內容就是「檢查作者、改分支名稱、然後繼續第 5 輪」）[reported：專案外 `root-phases/sai/OWNER_DECISIONS.md` OD-17、OD-18；兩個 commit 的訊息]。SAI 審查 r5 L3 指出本節當時沒有記錄這兩件事，Fix 8 補上。
- **Round 3 審查 f、SAI 審查 r6**：已做完（80、95 分，§7）。**審查 g、SAI 審查 r7、r8**：已做完（78、96、97 分，§7）[reported]。下一輪要不要派，等 Owner（§5）。
- **證據檢查**（2026-12-22）：依據是協調者的任務說明與專案外 `root-phases/evidence-rule.md`；只做 Fix 9 的證據、照來源的調整與可讀性小修，不加功能。
- **Fix 5～Fix 9 同時改了程式與 SAI 文件**：依據是協調者的修正規則（專案外 `root-phases/fix5-rules.md`、`root-phases/fix6-rules.md`、`root-phases/fix7-rules.md`、`root-phases/fix8-rules.md`；Fix 9 是 `root-phases/fix9-rules.md`（另外要求記錄 OD-19、把 PA-08 對舊訊息的例外寫明）；Fix 8 規則另有「History rewrite fix」一節，要求做 SHA 對照表、記錄 OD-17／OD-18、把禁止 AI 署名寫成提議的禁止行為；Fix 7 規則：「You fix one repo. You get two review reports for it」），規則要求修正代理處理程式審查與 SAI 稽核兩份報告；Fix 6 規則另外要求把 OD-16 記進 Owner 決策表、驗收條件與 SAI（提議、只加嚴）。改到的 SAI 文字都仍是提議（PA-06、PA-07、PA-08），沒有啟用任何東西 [verified：讀規則檔]。
- **寫入權**：

| 檔案 | 擁有者 |
|---|---|
| 程式、測試、`.github/` | 協調者指派的修正代理（目前沒有） |
| docs/SAI.md、docs/spec/*、PROJECT_STATE.md、docs/ACCEPTANCE_MATRIX.md、**README.md**（Fix 7 起，SAI 審查 r4 L6：README 是接手者最先看到的檔，它講的規格依據與 Python 版本要和 SAI 一致） | SAI 維護者（協調者指派；目前沒有） |
| docs/commercial-grade/REPORT.md、HANDOFF.md | SAI 維護者；**例外**：修正代理可以更正審查點名的 Roothinks 過時句子或標為歷史（協調者的 Fix 4 規則，專案外 `root-phases/round3-fix4-rules.md`「Docs」節）[verified：讀該檔] |
| docs/commercial-grade/ACCEPTANCE_CRITERIA.md、PHASE_RESULTS.md、AUDIT_PROMPT.md | 協調者（條件只能加嚴，不能放寬）。**例外**：SAI 維護者可以把專案外條件原檔**逐字、只加不改**地同步進來 |
| docs/commercial-grade/UX_TASKS.md、UX_BENCHMARK.md | Round 3 修正代理 |
| 合併、分支保護、部署、憑證、刪 GitHub 分支 | **只有 Owner** |

- **ACCEPTANCE_CRITERIA.md 在 `0f1b6e6` 被 SAI agent 修改的授權**（SAI 審查 r1 RT-SAI-07）：協調者給 SAI agent 的書面規則（專案外 `root-phases/sai/sai-agent-rules.md`「What to produce」第 1 點）寫：
  “If the repo's docs/commercial-grade/ACCEPTANCE_CRITERIA.md lacks the Round 3 criteria … bring the missing parts into the repo (one place only)” [verified：讀該檔]。
  SAI 審查 r1 核對過搬入的內容與原檔一字不差、沒有刪除 [reported：`reviews/sai-roothinks-r1.md`「放寬條件比對」]。這是協調者的授權，不是 Owner 的；上表把它寫成 SAI 維護者的例外權限。
- **2026-12-12 SAI 修正代理改了程式**：`app/project_portfolio/project_routes.py`（F3 後端驗證）與兩個測試檔，依據是協調者的 SAI 修正規則「code is the defect … change the code and tests to match the spec (with a red-first test)」[verified：讀 `root-phases/sai-fix-r1-rules.md`]。

## 5. 待辦與優先順序

1. **程式審查循環暫停，等 Owner 決定**（OD-16：連續兩輪沒有進步就停下回報；第 5～7 輪 85→80→78）。**現在沒有已授權的修正工作**：要不要修審查 g（78 分，H1 直接新增的正式研究不見、M1 正式研究分類軸伺服器不擋、M2 檢視者文獻頁、M3 引用與參考文獻）與 SAI 稽核 r7／r8 的 Medium，由 Owner 決定（§8 第 19 項）。SAI 稽核依報告分數已符合 OD-16 的通過條件（r7 96、r8 97），下一步是第 2 項的定位報告。
   之前的第 1 項（審查 g 與 SAI 審查 r7）已做完 [reported]。
   通過條件（**OD-16**，2026-12-12 15:04 UTC，Owner 原話「改成95分」）：程式審查與 SAI 稽核都要連續兩位不同的全新審查者各自 **>95** 且無 Critical／High；91–95 分不算通過；不設輪數上限，但連續兩輪沒有進步就停下回報。原本是 >90、最多 5 輪（OD-08）。審查 a～f 是第 1～6 輪，程式審查還沒有任何一輪 >95（最高 86）；SAI 稽核 r4 96、r5 80（有 High）、r6 95，連續兩位要重新算 [reported：各報告的分數]。
   **OD-16 的「連續兩輪沒有進步就停下回報」已觸發並由 Owner 覆蓋**：程式審查第 5、6 輪是 85→80（沒有進步）；協調者在第 6 輪後停下回報，Owner 在 2026-12-22 05:35 UTC 選擇繼續修（**OD-19**，原話「Great 那你可以繼續做了 root那邊的」，回答「1 全部繼續修 / 2 只修 Roothinks」，選方案 1）。所以 Fix 9 照常進行；之後再連續兩輪沒進步，仍照 OD-16 停下回報。
2. **Owner Gate 之前**：依 OD-15 (b)，先把 Roothinks 在 SAI 裡寫的**定位**報告給 Owner，讓 Owner 檢查有沒有偏離原本目標（OD-02）（§8 第 1 項）。
3. **Owner Gate**：v1.2.0 提議（PA-05）、PA-06、PA-07 與 PA-08 是否啟用、啟用哪些部分（PA-07 的門檻本身已依 OD-16 運作；SAI 審查 r4 L3）；PA-01～PA-04 逐一決定；v1.1.1／v1.1.2 核准依據的確認（§8）[proposed]。
4. Owner 把 `e2e`（與其他 job）設為 `main` 的必要狀態檢查 [reported：Fix 3 報告；本次未重查]。
5. 依審查 g 的結果修 §6 與 §10 的缺口；已知未做（都在 §6）：審查 f 的 L1 第二部分（上傳預設建立重複的候選文獻）、L2 其餘（首頁沒提到待接受的邀請、接受後沒有去研究的連結）、L3 其餘（Literature／Manuscript 只顯示研究代碼、Study 沒有已解析文獻時的空狀態沒指向找文獻步驟 4）、L4（引用匯入只收 CSL JSON）；每人 AI 額度（審查 e M3 的一部分）、CSP `'unsafe-inline'`（審查 b L5、審查 d L4）、PAQ 生成取消（審查 b L7、審查 c L1、審查 d L8）、狀態前後不一致（審查 d L7）、用詞（審查 b L3 剩餘、審查 d L9；「線路」「取消鎖定」與搜尋鈕已由 Fix 8 改，審查 e L6）、浮動鈕蓋住最後一列（審查 d L10）、引用採用後插入正文（審查 b L8）。
6. 評分循環通過後：Owner 外部 audit → Owner 決定合併方式（v1.2.0 提議 §18 C-01、C-02）。

## 6. 已知缺陷、未解風險與外部阻礙

**第 7 輪列出、還沒處理的缺陷（SAI 治理第 3 點：開著的缺陷要寫；證據檢查只處理 Fix 9 的證據，這些等 Owner 決定是否繼續修）** [reported：專案外 `root-phases/reviews/roothinks-r3g.md` §4、`sai-roothinks-r7.md`、`sai-roothinks-r8.md` 的發現表]：
- 審查 g H1：直接「新增正式研究」建立後清單看不到，建立者不是成員；M1：正式研究的「分類軸已固定」只在前端，伺服器的 `save_taxonomy` 照樣改寫；M2：檢視者在文獻頁看不到「唯讀」，按了得到英文「Forbidden」；M3：「加引用」採用只記錄，匯出的 Word 沒有參考文獻。另有 13 個 Low（L1～L13，其中 L13 已在 EVIDENCE.md §RT-R3F-M2 補上說明）。
- 本機觀察（證據檢查，2026-12-22，[verified]）：`test_e2e_flows.py::test_focus_lands_on_the_step_4_title_after_a_paper_is_deleted` 在 CPU 很忙時（unit 套件同時在跑）等文獻刪除確認框逾時一次；單獨重跑與整套重跑都通過。CI 的 run 都沒有出現過。可能是偶發（等待時間太緊），還沒查證原因，沒有改。
- SAI 稽核 r7：M1（v1.2.0 §11、§18 與 HANDOFF §5 對照 SAI.md §5 階段 3 的說法）、L1～L4（L1 的 Fix 9 那一顆 inline handler 已在證據檢查改掉，模板現在是 100 個 inline `onclick`；其他 L1 的數字句與 L2～L4 未處理）。SAI 稽核 r8：RT-SAI8-M1（歷史改寫的描述）、L1～L4，未處理。

**Round 3 審查 f 列出、Fix 9 前在本檔沒有寫的缺陷（SAI 治理第 3 點：開著的缺陷要寫）**：H1 PAQ 手寫分類軸沒有真正的存檔、看不出沒存、離開就不見；M1 /setup 重新載入後會把遮罩過的 API key 存回去；M2 邀請制或關閉註冊時沒有建立帳號或第一個管理者的方法。三項都在 Fix 9 修好（`d006bd6`、`0b5abea`、`27f45c8`，§7），**待審查 g 核對**。審查 f 的 Low 還開著的部分：
- Literature 上傳 PDF 時預設的對應「建立獨立候選文獻」，同一篇已經納入時仍會多一筆未篩的候選（審查 f L1 第二部分）[reported：roothinks-r3f `B09`]。
- 首頁沒提到待接受的協作邀請；接受邀請後沒有去該研究的連結，首頁停在空的「研究構想」分頁（審查 f L2 其餘）[reported：`D03`、`D07`、`D08`]。
- Literature 與 Manuscript 只顯示研究代碼；Study 在沒有已解析文獻時仍叫人勾選 2 篇，沒有指向 Literature 步驟 4（審查 f L3 其餘）[reported：`A12`、`B07`]。
- 引用匯入只收 CSL JSON，同一頁卻能匯出 BibTeX／RIS（審查 f L4；錯誤訊息清楚）[reported：`B02`]。
- CSP `'unsafe-inline'`（審查 f L6，下面已列）。

**前端與 UX（仍開著；Fix 7 後，依 Round 3 審查 d 逐條列出）**
- **狀態前後不一致**（審查 d L7）：Literature 步驟 3 的上傳紀錄顯示「待處理」，同一份文件在步驟 4 是「失敗」；投稿頁寫「已解析 0」，Study 卻有 2 篇「可閱讀」。三個畫面讀三種來源（`progress_state`、`workflow_status` 的 flow_a 計數、`paper_parse_state`），Fix 7 沒有改 [reported：roothinks-r3d §3、§4]。
- **PAQ AI 生成（10–30 秒）與立方體不能取消**（U5；審查 a L8、審查 b L7、審查 c L1、審查 d L8）；翻譯只在篇與篇之間停（UI 有說明）[reported：審查 d；Fix 4～Fix 7 都沒有處理，理由見 §7 Fix 7 表]。
- **CSP `script-src` 仍允許 `'unsafe-inline'`**，模板 100 個 inline `onclick`（2026-12-22 證據檢查 commit 量的，`git grep -n 'onclick=' -- app/templates | wc -l`；`92b8ebf` 99、`6954d6e` 101，SAI 稽核 r7 L1）；沒有測試擋 `'unsafe-inline'`（F7 部分；審查 a H1 的建議之一；審查 b L5；審查 d L4）[verified：`app/__init__.py` 的 CSP；grep]。Fix 7 補上了 KaTeX、bootstrap.bundle、403 頁 CSS 的 SRI；Google Drive 的兩個載入程式沒有版本，無法加 SRI（`test/unit/test_cdn_sri.py` 明列例外）。
- **用詞**（審查 d L9；審查 b L3 的剩餘部分）：專案／研究構想混用、「RPI Score」沒有說明、英文章節名、內部任務代碼；Literature 與 Manuscript 工具列「目前研究：<研究代碼>」、Manuscript 右側面板「已讀取伺服器版本／下載本機草稿／核對伺服器版本」[reported：審查 b、d]。設定頁的「線路」、Literature 的「取消鎖定」（改成「切換研究」）與搜尋鈕、Manuscript 沒有作用的「取消鎖定」鈕（改成「回到我的研究」）已由 Fix 8 改（審查 e L6，`bd91475`）。
- **沒有每人／每研究的 AI 額度**（審查 e M3 的一部分）：Fix 8 加了註冊開關（正式 compose 預設邀請制、沒設定邀請碼就等於關閉），陌生人不能再自己註冊來用共用的付費模型連線；但已有帳號的人用量沒有上限。理由與條件見 §10。
- **註冊仍可從「成功／失敗」看出 Email 是否已註冊**（審查 e M3 的剩餘部分）：Fix 8 把訊息統一成「無法用這個 Email 註冊…」，不再寫「已被使用」，也不把 Email 寫進錯誤；但成功會直接登入、失敗不會，要完全不透露得先做 Email 驗證信流程（G11 把完整帳號系統排除在外）。正式 compose 預設邀請制，只有拿到邀請碼的人碰得到這個差別。
- **PAQ AI 生成不能取消（審查 e L3）、CSP `'unsafe-inline'`（審查 e L5）、模型連線要逐一指派約 20 個功能（審查 e L7）**：Fix 8 沒有處理（§10）。
- **浮動的「AI 找文獻」鈕蓋住最後一列的連結和提示**（審查 d L10）：頁面底部已留白，但被蓋的連結在表格自己的捲動區裡 [reported：審查 d]。
- **create_app 在 checkout 裡寫出 `data/sys/llm_match.db`**（審查 d L6 的第二部分）：在 clone 裡直接跑 app，之後 e2e 與 unit 的資料守門會因為 `data/` 有內容而拒跑；這是守門刻意的行為（`data/` 可能是正式資料），但模型設定資料庫路徑寫死在 `app/llm_service/llm_model.py` 的 `get_db_path`，不跟資料目錄設定走 [verified：讀程式；測試用 `conftest.py` 把它改到 tmp]。
- 引用建議「採用」只記錄、不插入正文（審查 b L8；UX_BENCHMARK 第 10 項）。
- 建立研究對話框不能用 Esc 關（`data-bs-keyboard="false"`，刻意避免誤按丟掉已填的內容；審查 b L9 的一部分）。
- F5「焦點可見」沒有自動測試；只用鍵盤的 e2e 只有「寫→存→放進全文→匯出」一條任務 [verified：驗收矩陣逐條表]。
- F3 欄位旁錯誤的瀏覽器 e2e 只有「建立研究構想」與引用匯入；註冊頁是伺服器輸出的單元測試；成員、設定頁沒有 [verified：同上]。
- 沒有 e2e：AI 找文獻、真 PDF 上傳與解析（Literature 處理狀態是合成的）、`/setup` 的「取得模型」「測試」（會連真的供應商；Fix 9 補了重新載入後 key 不放進輸入框、換供應商不送回遮罩的 e2e）[reported：UX_TASKS v1.3]。
- 對標做法：20 項中 8 項未做、8 項部分 [reported：UX_BENCHMARK §2]。
- `a730263` 加的鍵盤焦點測試沒有在舊程式上證明先紅 [reported：Fix 3 報告]。
- 有樣式的權威截圖只在 CI artifact `roothinks-ux-screenshots`（保存 30 天）；修正代理的本機截圖在專案外 `root-review/ux/roothinks/fix4/`～`fix9/`（最新是 `fix9/`：`tool/` 是 `take_screenshots.py --strict` 的整套與 manifest），拍照時用了只在本機的代理送出與 CDN 同版本的 Bootstrap 等 npm 檔案（repo 的載入方式沒改）[reported：UX_TASKS v1.2]。這個做法和「不繞過被擋主機」（v1.2.0 提議 §13 第 8 條）的界線待 Owner 確認（§8）。

**依賴**：**有 2 個未處理的已知漏洞**（2026-12-22 新出現）：`6954d6e` 的 CI run 50989405259，dependency-audit job 157416107876 報告 `pillow 13.0.0` GHSA-rr9w-vmjp-9cg9（沒有列修正版本）與 `transformers 5.10.4` GHSA-p9cj-vqc4-6qf6（修正版本 5.25.0）[verified：job log]。相依沒有改（`git diff 424e91e..6954d6e -- requirements*` 是空的）；`424e91e` 的 run 50505348254 與 `c6f3b77` 的 run 50500713991（job 155823212324）都是 “No known vulnerabilities found”。Fix 9 沒有升級：`requirements-py312.lock` 有雜湊，要重新下載並驗證 transformers 5.25.0 的整組相依（含 torch，這台機器下載不到），而且是大版本範圍內的升級，要跑 OCR／翻譯路徑才算驗證；pillow 還沒有修正版。待辦見 §10。
`google-generativeai==0.8.6` 停止支援（AUD-F9，延後；不是 pip-audit 的漏洞）。

**文件缺陷**
- D-1（REPORT／HANDOFF 過時）：**已由 Fix 4 `0a18a6e` 更正** [verified：`git show 0a18a6e`]。
- D-2（README 寫 Python 3.10+、依據「SAI v1.1.0」）：**已由 Fix 7 更正**（SAI 審查 r4 L6）：README 指向 SAI.md §0 的有效規格，寫明 3.12 開發基線；README 的寫入權給 SAI 維護者（§4）。

**延續的風險（SAI.md §4 仍有效，不重抄）**：科學推論品質未通過、Study 與翻譯品質 NOT MEASURED、歷史暴露未知、Python 3.12 正式遷移 NO-GO、NLLB 非商業授權 [reported：SAI.md §4]。
**其他**：Study 取消登錄表每個 process 一份，多 worker 時可能無效；這台工作機下載不到 torch，torch 相關程式沒在本機跑過；runtime lock 只改三個套件的版本，沒有整份用 uv 重建 [reported：REPORT §5、§7]。
`test/integration_e2e/`（含 PA-04 的寫入矩陣測試）不在 CI [verified：`.github/workflows/ci.yml` 只跑 `tests`、`test/unit`、`test/e2e`、`test/js`]。其中 `test_user_journey_roothinks.py::test_roothinks_full_user_journey_e2e` 在這台工作機上於 `/api/llm/connection/fetch_models`（vendor google、假 key）回 500 而失敗；在 `92b8ebf`（Fix 8 之前）上同一步也失敗，和 Fix 8 無關 [verified：Fix 8 在 `92b8ebf` 的 worktree 與 HEAD 各跑一次]。Fix 8 把它轉正前要先存完整分類軸的步驟補上（M1）。

**外部阻礙**：沒有產品模型憑證（Study 真模型評估 BLOCKED）；pytorch 下載主機被擋；本機 CDN 被擋（本機 e2e 有一部分依 CDN 的檢查會說明原因並跳過，CI 用 `ROOTHINKS_REQUIRE_E2E=1` 嚴格跑）[reported：SAI.md §4、Fix 4 commit `4fd3681`]。
本機 `test_data_safety_guard.py::test_symlinked_data_and_real_databases_are_refused` 以前在 checkout 放在 `/tmp` 底下時失敗（審查 a、b、d 都看到）：測試拿 repo 的 `docs/` 當「非暫存目錄」、相對路徑的 SQLite 網址又以 checkout 為準。**Fix 7 已修**（審查 d L6 的第一部分）：改用 Python 標準函式庫目錄並固定工作目錄，在 `/tmp` 底下的 worktree 也通過 [verified：Fix 7 在 `/tmp/fix7-rt-l6wt`（`006cb64`）上先紅後綠]。

## 7. 最新測試結果、CI、審查分數與證據連結

- **證據**：Fix 9 每個修正的來源與論證在 [docs/commercial-grade/EVIDENCE.md](docs/commercial-grade/EVIDENCE.md)（14 節加可讀性一節；來源數、判定與調整見它的總表）。
- **最後一個改程式或 SAI 的 commit 的 CI**：**CI run 51054637944**（`ef498b8`，證據檢查）**success**，五個 job 都是 success（job id 見 §2）；unit「2311 passed, 51 skipped」，e2e（Chrome）「89 passed」，UX 截圖 `--strict`「91 screenshots, 0 failures」；dependency-audit（只報告）仍是 §6 的 2 個已知漏洞 [verified：gh api 與 job log]。
- **CI run 50989405259**（`6954d6e`，Fix 9 最後一個改程式或 SAI 的 commit）：見下一行起的 Fix 9 紀錄。
- **本機**（證據檢查，2026-12-22，Python 3.12 venv，一次性紀錄，不作為現況）：`pytest tests test/unit` 2310 passed、50 skipped（在加兩個新測試之前跑完整套件；新的 `test_paq_save_button_no_inline_handler.py` 另外跑 2 passed）；`test/js` 25 個檔全過；`test/e2e`（WebKitGTK＋`xvfb-run`、必跑模式、本機同版本 CDN 副本代理）全部改完後 **89 passed**；`take_screenshots.py --strict` **91 張、0 個失敗**。第一次 e2e（和 unit 套件同時跑、CPU 很忙）有 1 個失敗：`test_e2e_flows.py::test_focus_lands_on_the_step_4_title_after_a_paper_is_deleted` 等確認框逾時（文獻頁，證據檢查沒有改到）；單獨重跑與整套重跑都通過，記在 §6。先紅：`test_paq_leave_guard_only_while_unsaved.cjs` 與 `test_paq_save_button_no_inline_handler.py` 在 `3824ad1` 上因行為原因失敗、改完後通過（訊息見 EVIDENCE.md §RT-R3F-H1）。
- **第 7 輪審查分數**（reported，各報告第 1 行；都在 `3824ad1` 上）：Round 3 審查 g **78**（Critical 0、High 1、Medium 3、Low 13）；SAI 稽核 r7 **96**（0/0/1/4）；SAI 稽核 r8 **97**（0/0/1/4）。程式審查連續兩輪沒有進步（85→80→78），依 OD-16 暫停等 Owner。
- **CI run 50991387833**（`3824ad1`，Fix 9 的收尾，只改本檔、REPORT、HANDOFF）：五個 job 都是 success [reported：roothinks-r3g §5、sai-roothinks-r7 表頭]。
- **最後一個改程式或 SAI 的 commit 的 CI**：**CI run 50989405259**（`6954d6e`，Fix 9）**success**，五個 job 都是 success（job id 見 §2）；unit「2309 passed, 51 skipped」，e2e（Chrome）「89 passed」，UX 截圖 `--strict`「91 screenshots, 0 failures」；dependency-audit（只報告）找到 2 個新的已知漏洞（§6）[verified：gh api 與 job log]。
- **CI run 50505348254**（`424e91e`，暫停點，只改本檔）：五個 job 都是 success [verified：gh api]。
- **CI run 50500713991**（`c6f3b77`，Fix 8 最後一個改程式或 SAI 的 commit）**success**，五個 job 都是 success（job id 見 §2）；unit「2294 passed, 51 skipped」，e2e（Chrome）「85 passed」，UX 截圖 `--strict`「87 screenshots, 0 failures」，dependency-audit 兩次 “No known vulnerabilities found” [verified：gh api 與 job log]。SAI 文字最後改動仍是 `b646166`（§1）。
- **CI run 50499709087**（`b70f1ad`，只改本檔）：e2e **failure**（1 failed、84 passed；`test_empty_idea_promote_dialog_lists_what_is_missing_and_blocks` 的確認框淡入中按取消，原因與修正見 §2），其他 4 個 job success [verified：gh api 與 job log]。
- **CI run 50497559082**（`b646166`）**success**，五個 job 都是 success（job id 見 §2）；unit「2294 passed, 51 skipped」，e2e（Chrome）「85 passed」，UX 截圖 `--strict`「87 screenshots, 0 failures」，dependency-audit 兩次 “No known vulnerabilities found” [verified：gh api 與 job log]。
- **CI run 50491436971**（`92b8ebf`，審查 e 與 SAI 審查 r5 審的 HEAD）：五個 job 都是 success（security-regressions 155794721347、unit 155794721561、frontend-js 155794721583、e2e 155794721588、dependency-audit 155794721684）[verified：2026-12-19 `gh api .../runs/50491436971/jobs`]；unit「2274 passed, 51 skipped」、e2e「81 passed」[reported：roothinks-r3e §5]。
- **CI run 50490279514**（`a512954`，分支改名）：五個 job 都是 success（job id 見 §2）[verified：gh api]。
- **Fix 7（歷史紀錄；SHA 是改寫前的，`ae4b6a6`→`76a2ee0`，見對照表）**：**CI run 49010248870**（`ae4b6a6`）**success**，五個 job 都是 success（job id 見 §2）；unit job log「2274 passed, 51 skipped」，e2e（Chrome）job log「81 passed」，dependency-audit 兩次 pip-audit 都是 “No known vulnerabilities found” [verified：gh api 與 job log]。同一次 Fix 7 較早的兩個 run 失敗、已修：run 49007372213（`0d1c23a`）與 run 49008684806（`a4a287d`）的 e2e job 都是 Chrome 上的鍵盤測試（原因見 §2）。
- **CI run 48996476241**（`006cb64`，審查 d 與 SAI 審查 r4 審的 HEAD）：五個 job 都是 success；unit「2263 passed、51 skipped」、e2e「72 passed」[reported：roothinks-r3d §6]。
- **CI run 48995337119**（`2b9832a`，Fix 6 最後一個改程式或 SAI 的 commit）**success**，五個 job 都是 success（job id 見 §2）；unit job log「2263 passed, 51 skipped」，e2e job log「72 passed」，dependency-audit 兩次 pip-audit 都是 “No known vulnerabilities found” [verified：`gh api .../actions/runs/48995337119/jobs` 與 job log]。
- **CI run 48985790730**（`becc05e`，審查 c 與 SAI 審查 r3 審的 HEAD）：五個 job 都是 success [reported：roothinks-r3c、sai-roothinks-r3]。
- **CI run 48984877688**（`388badf`，Fix 5 最後一個改程式的 commit）**success**，五個 job 都是 success（job id 見 §2）；dependency-audit 兩次 pip-audit 都是 “No known vulnerabilities found” [verified：`gh api repos/SpadesZ/roothinks-1.0.1/actions/runs/48984877688/jobs` 與 job log]。測試數量看 unit 與 e2e job 的 log（不手抄）。
- **CI run 48983544756**（`adc007f`，Fix 5 第一次推送，2026-12-12T14:07Z）：unit、security-regressions、dependency-audit、frontend-js success；**e2e failure（4 failed, 58 passed）**：Fix 5 把 CI 的 axe 加上 wcag22aa 之後，Chrome 抓到 PAQ 區塊標頭的放大／收合／全螢幕按鈕小於 24×24（target-size），paq-temp／paq-formal × 1280／390 四個。本機 WebKitGTK 的 axe 沒報（落在間距例外），所以本機 e2e 全過卻在 CI 失敗。下一個 commit 把按鈕改成至少 24×24，並加不靠 axe 例外、直接量大小的 `test_e2e_states.py::test_paq_panel_header_buttons_are_at_least_24px`（修正前本機量到 14×19，紅）[verified：`gh api .../jobs/150661699715/logs`]。
- **CI run 48976866428**（`a1b315b`，審查 b 與 SAI 審查 r2 審的 HEAD，2026-12-12T12:56Z）：五個 job 都是 success [reported：roothinks-r3b §5；sai-roothinks-r2 RT-SAI2-01]。
- CI run 48972324422（`5efcb78`，2026-12-12T12:07Z 開始，12:15Z 完成）：security-regressions、unit、e2e、frontend-js、dependency-audit 五個 job 都是 success（job id 150625737285／150625737125／150625737270／150625736915／150625737183）；unit 的 log 含新的 `test_project_name_server_validation.py`；dependency-audit 兩次 pip-audit 都是 “No known vulnerabilities found” [verified：`gh api repos/SpadesZ/roothinks-1.0.1/actions/runs/48972324422/jobs`]。測試數量看 unit 與 e2e job 的 log。
- **CI run 48969969274**（`ff2a0bf`，Fix 4 最後一個 commit，2026-12-12T11:41Z）：dependency-audit、frontend-js、security-regressions、unit、e2e 都是 success
  [verified：gh api；job id 150618302838／150618303035／150618303116／150618303160／150618303220]。
- 這個分支較早的 run（當時的分支名稱是 `claude/commercial-grade-20261211`，SHA 是改寫前的；查詢要用舊分支名稱，Fix 8 補註，SAI 審查 r5 L1）：48969174962（`4fd3681`）e2e failure（manuscript 頁 axe image-alt 等，`ff2a0bf` 修好）；48957805340（`f55fc73`）success；48955097118（`a730263`）success；48954291404（`4d7508e`）success；48953581297（`c8058bd`）failure [verified：`gh api .../actions/runs?branch=commercial-grade-20261211`]。
- **本機**（Fix 9，Python 3.12 venv，一次性紀錄，不作為現況）：`pytest tests test/unit` 2310 passed、50 skipped；`test/js` 24 個檔全過；`test/e2e`（WebKitGTK＋`xvfb-run`、必跑模式、只在本機的同版本 CDN 副本代理）89 passed；`take_screenshots.py --strict` 91 張、0 個失敗（專案外 `root-review/ux/roothinks/fix9/tool/`）；Fix 9 改到的畫面（PAQ 未儲存／已儲存／轉正框未存項目／回去補分類軸的焦點、`/setup` 已設定 key、關閉註冊頁）在 1280 與 390 用 axe-core 4.14.1 檢查，0 個 critical／serious、0 個 JS 錯誤、沒有橫向捲動（`fix9/axe-fix9.json`）[verified：本次執行]。現況看 CI log。
- **本機**（Fix 8，Python 3.12 venv，一次性紀錄，不作為現況）：`pytest tests test/unit` 與 `test/e2e`（WebKitGTK＋`xvfb-run`、必跑模式、只在本機的同版本 CDN 副本代理）的數字寫在 Fix 8 的 commit 訊息與 REPORT，現況看 CI log；`take_screenshots.py --strict` 本機 87 張、0 個失敗。axe-core 4.14.1 在 Fix 8 改到的畫面（註冊關閉／邀請制、登入、帳號錯誤、文獻與寫論文頁首、設定、轉正確認框、首頁 390、Study 390）critical／serious 都是 0，截圖與 `axe-fix8.json` 在專案外 `root-review/ux/roothinks/fix8/`。
- **本機**（Fix 7，Python 3.12 venv，一次性紀錄，不作為現況）：`pytest tests test/unit`、`test/js`、`test/e2e`（WebKitGTK＋`xvfb-run`、必跑模式、只在本機的同版本 CDN 副本代理）的數字寫在 Fix 7 的 commit 訊息，現況看 CI log。本機沒有 Chrome（下載被擋，不繞過）：Chrome 只在 CI 跑，Fix 7 前兩次推送的 Chrome 失敗就是這樣才在 CI 看到的。axe-core 4.14.1 在 Fix 7 改到的 24 個畫面狀態（1280 與 390）上 critical／serious 都是 0，截圖與 `axe-fix7.json` 在專案外 `root-review/ux/roothinks/fix7/`。
- **本機**（Fix 6，Python 3.12 venv，一次性紀錄，不作為現況）：`pytest tests test/unit` 0 failed；`test/js` 全過；`test/e2e`（WebKitGTK＋`xvfb-run`、必跑模式、只在本機的同版本 CDN 副本代理）全過。數字寫在 Fix 6 的 commit 訊息，現況看 CI log。
- **本機**（Fix 5，Python 3.12 venv，一次性紀錄，不作為現況）：`pytest tests test/unit` 0 failed；`test/js` 全過；本機 e2e 用 WebKitGTK＋`xvfb-run`，並用只在本機的代理送出 SRI 相同的 CDN 檔案（不在 repo、不改 repo 的載入方式；§8 第 10 項），`test/e2e` 全過 [verified：本次執行]。
- **UX 截圖**：CI artifact `roothinks-ux-screenshots`（每次 e2e job，30 天）；修正代理的本機截圖在專案外 `root-review/ux/roothinks/fix4/`～`fix9/`，審查者的在 `r3-a/`～`r3-f/` [reported]；檔名對照 [UX_TASKS.md](docs/commercial-grade/UX_TASKS.md)。
- **需求→測試函式對照**：[ACCEPTANCE_MATRIX.md「商用等級條件逐條對照到測試函式」](docs/ACCEPTANCE_MATRIX.md)（G、R0、R1、R2、U、F 每條一列）。
- **審查紀錄**（分數依 Owner 規則第 4 點第 7 項記在這裡；專案外的報告路徑相對於 `/mnt/project-files/`）：

| 輪 | 審查的 HEAD | 標準 | 分數 | C/H/M/L | 報告（專案外） |
|---|---|---|---|---|---|
| 獨立 audit | `16fd3da` | — | 未打分；Phase 0 部分、Phase 1 不通過 | High 2、Medium 4、Low 6 | `root-review/audit-work/roothinks.md` |
| Round 2 審查 #1 | `74d15e0` | Round 2（舊） | 89 | 0/0/1/5 | `root-phases/reviews/roothinks-r1.md` |
| Round 2 審查 #2 | `83914fb` | Round 2（舊） | 94 | 0/0/0/5 | `root-phases/reviews/roothinks-r2.md` |
| **Round 3 審查 a**（第 1 輪） | `f55fc73` | Round 3 | **72**（有 High，上限 80） | **0/2/6/8** | `root-phases/reviews/roothinks-r3a.md` |
| **SAI 文件審查 r1** | `f55fc73` | SAI 治理（9 項，通過線 90） | **85** | **0/0/5/9** | `root-phases/reviews/sai-roothinks-r1.md` |
| **Round 3 審查 b**（第 2 輪） | `a1b315b` | Round 3 | **79** [reported：報告第 1 行] | **0/0/6/10** | `root-phases/reviews/roothinks-r3b.md` |
| **SAI 文件審查 r2** | `a1b315b` | SAI 治理 | **83** [reported：報告第 1 行] | **0/0/4/7** | `root-phases/reviews/sai-roothinks-r2.md` |
| **Round 3 審查 c**（第 3 輪） | `becc05e` | Round 3 | **86** [reported：報告第 1 行] | **0/0/2/8** | `root-phases/reviews/roothinks-r3c.md` |
| **SAI 文件審查 r3** | `becc05e` | SAI 治理 | **90** [reported：報告第 1 行] | **0/0/1/5** | `root-phases/reviews/sai-roothinks-r3.md` |
| **Round 3 審查 d**（第 4 輪） | `006cb64` | Round 3（通過門檻 >95，OD-16） | **80**（有 High，上限 80）[reported：報告 §1] | **0/1/3/12** | `root-phases/reviews/roothinks-r3d.md` |
| **SAI 文件審查 r4** | `006cb64` | SAI 治理（通過門檻 >95，OD-16） | **96** [reported：報告的分數表] | **0/0/0/6** | `root-phases/reviews/sai-roothinks-r4.md` |
| **Round 3 審查 e**（第 5 輪） | `92b8ebf` | Round 3（通過門檻 >95，OD-16） | **85** [reported：報告第 1 行] | **0/0/4/8** | `root-phases/reviews/roothinks-r3e.md` |
| **SAI 文件審查 r5** | `92b8ebf` | SAI 治理（通過門檻 >95） | **80**（有 High，上限 80）[reported：報告第 1 行] | **0/1/1/3** | `root-phases/reviews/sai-roothinks-r5.md` |
| **Round 3 審查 f**（第 6 輪） | `262a34c` | Round 3（通過門檻 >95） | **80**（有 High，上限 80；分項 83）[reported：報告第 1 行] | **0/1/2/6** | `root-phases/reviews/roothinks-r3f.md` |
| **SAI 文件審查 r6** | `262a34c` | SAI 治理（通過門檻 >95） | **95** [reported：報告第 1 行] | **0/0/1/5** | `root-phases/reviews/sai-roothinks-r6.md` |
| Round 3 審查 g | — | Round 3（通過門檻 >95） | 未開始 | — | — |
| SAI 文件審查 r7 | — | SAI 治理（通過門檻 >95；要和 r4～r6 不同的稽核者） | 未開始 | — | — |

  Round 2 的 89、94 在 Round 3 標準下不算「連續兩位」[reported：ACCEPTANCE_CRITERIA Round 3「評分」]。
  OD-16（2026-12-12 15:04 UTC）起，程式審查與 SAI 稽核的通過門檻都是連續兩位不同的全新審查者各自 >95 且無 Critical／High；上表中只有 SAI 審查 r4 >95；r5 是 80、r6 是 95，所以連續兩位要重新算；程式審查沒有任何一輪 >95。程式審查第 5、6 輪 85→80 沒有進步，依 OD-16 停下回報後 Owner 選擇繼續（OD-19，§5）。
  協調者對「分數要不要寫進本檔」前後有兩種規則：Fix 4 規則說不寫（避免錨定審查者），之後的 SAI 修正規則說要寫（Owner 規則第 4 點第 7 項）。本檔照較新的 SAI 修正規則 [verified：讀兩份規則檔]。

- **Round 3 審查 f 的發現與 Fix 9 的處理**（每個修正的 commit 訊息都有先紅紀錄：同一個測試在 `424e91e` 上因行為原因失敗、修正後通過；行號是 Fix 9 時的位置，之後可能偏移，以函式名為準）：

| ID | 嚴重度 | 處理 | 位置與測試 |
|---|---|---|---|
| H1 PAQ 手寫分類軸沒有真正的存檔（唯一的存檔是標成 AI 的按鈕，存完偷偷跑立方體）、看不出沒存、離開就不見；轉正框「回去補分類軸」焦點落在 AI 按鈕 | High | 已修（`d006bd6`）：分類軸下方固定的存檔列有白話的「儲存分類軸」（Ctrl+S 也可以），只存檔、不呼叫模型、不自動生成立方體，狀態行寫「已儲存（時間）」；一改就在標題顯示「未儲存」、狀態行寫「有未儲存的修改」；沒存就離開會先問（`beforeunload`）；轉正框的未存項目說怎麼存，「回去補分類軸」把焦點放在「儲存分類軸」；「AI 依我的修改優化」改回真的 AI 補強（帶你寫的內容），和全新生成一樣先預覽、按採用才存；正式研究隱藏存檔列、唯讀與檢視者鎖住 | `app/templates/paq.html`（`#tax-save-bar`、`#tax-dirty-badge`）；`paq_interact.js` `saveManualTaxonomy`、`runFreshPreview(mode)`；`paq_initial.js` `setDirty`、`setTaxSaveStatus`；`paq_project.js` `promoteMissingItems`、`backToFixTaxonomy`；`test_e2e_paq_manual_save.py` 三個測試；截圖 `02-paq-manual-unsaved`、`02-paq-manual-saved` |
| M1 /setup 把遮罩過的 key 放進輸入框，換供應商／模型或按「測試」時送回去，存著的 key 被換成星號 | Medium | 已修（`0b5abea`）：key 不放進輸入框（旁邊寫「已設定（…最後 4 碼）」），只有輸入新 key 才送 `api_key`；伺服器把空白或遮罩當成「保留存著的 key」，`/connection/test`、`/connection/fetch_models` 用 `conn_id` 找存著的 key，沒有就拒絕 | `app/llm_service/llm_routes.py` `_effective_api_key`、`update_connection`；`lava_setup.js` `renderConnection`；`test_setup_masked_key.py`（7 個）、`test_e2e_setup_key.py`；審查者的 `/tmp/r3f-roothinks-probe/test_r3f_masked_key.py` 也通過 |
| M2 邀請制或關閉註冊時沒有建立帳號或第一個管理者的方法，頁面與 HANDOFF 卻說「管理者建立」 | Medium | 已修（`27f45c8`）：`flask create-user EMAIL [--admin] [--password-stdin]`（規則同網頁註冊；已有帳號加 `--admin`＝升成管理者；密碼不能寫在命令列、不印出；失敗什麼都不建立、exit 1）；README 與 HANDOFF §4 寫第一次部署的步驟；關閉註冊頁不再叫人要邀請碼 | `app/auth/cli.py`；`app/__init__.py` 註冊；`test_create_user_cli.py`（7 個） |
| L1 上傳後步驟 3「已上傳的檔案」沒更新；上傳預設建立重複候選 | Low | 第一部分已修（`b33707b`：上傳成功也重新載入檔案清單，`test/js/test_literature_upload_refreshes_file_list.cjs`）；第二部分**待辦**（§10）：預設對應要先判斷同一篇是否已在文獻庫，不是一兩行 | `literature_app.js` `uploadFile` |
| L2 協作頁原始代碼與時間；首頁沒提邀請；接受後沒連結 | Low | 第一部分已修（`b33707b`：角色、事件、時間用白話與當地時間，`test/js/test_collaboration_words.cjs`）；其餘**待辦**（§10） | `collaboration.js` `render` |
| L3 新研究的用詞（「負責人 未填寫負責人」、只顯示研究代碼、Study 空狀態、「尚未開啟」） | Low | 第一、四部分已修（`b33707b`：頁首值寫「未填寫」、徽章寫「還沒打開文獻或比較」，`test_ui_copy_user_words.py::test_new_study_header_and_study_badge_use_plain_words`）；其餘**待辦**（§10） | `paq_project.js`、`study_view.js`、`study.html` |
| L4 引用匯入只收 CSL JSON | Low | **待辦**（§10，Proposed）：要加 RIS／BibTeX 解析器與測試，不是一兩行 | — |
| L5 UX_TASKS 停在 Fix 7 | Low | 已修（Fix 9 的 SAI 文件 commit）：UX_TASKS v1.3 寫 `fix9/`、T3 手寫分類軸與轉正被擋、T8 key、T9 插入或取代、U7 第一個管理者，補上 Fix 8 的截圖狀態 | `docs/commercial-grade/UX_TASKS.md` |
| L6 CSP `'unsafe-inline'` | Low | **待辦**（§10，既有一列）：約 100 個 inline handler，不是一兩行 | — |

- **SAI 審查 r6 的發現與 Fix 9 的處理**（全部在 Fix 9 的 SAI 文件 commit）：

| ID | 嚴重度 | 處理 | 位置 |
|---|---|---|---|
| RT-SAI6-M1 PA-08 檢查的 [verified]「只有機器路徑」不對；照字面執行會為舊訊息改寫已推送的歷史 | Medium | 已修：本檔檔頭與 v1.2.0 §19.3 改成實際結果（唯一命中是 `055ab1a` 的 `claude/**`）；PA-08 的例外寫明（機器路徑與已推送歷史訊息裡的分支萬用字元不算，不為此改寫歷史；作者、提交者、Co-Authored-By、Generated with 沒有例外），在 v1.2.0 §13 第 14 條、SAI.md §8 PA-08 列、本檔 §13 第 3 步；§19.5 有第 7 節欄位 | v1.2.0 §13、§19.3、§19.5；SAI.md §8；本檔檔頭、§13 |
| RT-SAI6-L1 SAI.md §8 PA-08 列前的空行 | Low | 已修：刪掉空行，SAI.md 檔頭補記 | SAI.md §8 |
| RT-SAI6-L2 v1.2.0 §16 沒有 PA-08、OD-17、OD-18，數量停在修訂 3 | Low | 已修：加 PA-08 列；Owner 決策列 OD-15～OD-19 共 17；數量段落補修訂 5、修訂 6 | v1.2.0 §16 |
| RT-SAI6-L3 本檔過時句（§4「本次」、PA-08 漏列；§6 依賴指 Fix 6；§7 截圖到 fix7；§10「待審查 e」） | Low | 已修 | 本檔 §4、§6、§7、§10 |
| RT-SAI6-L4 驗收矩陣 G8 列的 `::` 簡寫指錯檔；Fix 8 參照沒有反引號 | Low | 已修：G8 限制欄寫完整的 `test_deploy_entries_safe.py::test_real_compose_config_matches_model`；U3、U4、U6、F3、F4、F7 的 Fix 8 參照補上反引號；同時登錄 Fix 9 的測試 | `docs/ACCEPTANCE_MATRIX.md` |
| RT-SAI6-L5 v1.2.0 §3 寫 `workflow_status.py:18` 當現況 | Low | 已修：改成常數名，註明 `ff2a0bf` 時在第 18 行 | v1.2.0 §3 |
| RT-SAI6-I1（資訊）專案外驗收條件原檔在 HEAD 之後加註 G7 | — | 已處理：§17.1 重量（新 `153944d0…`，舊值保留）；repo 版照同步例外逐字補上 G7 加註，去掉 HTML 註解後和原檔沒有差異；本檔 §1、§8 第 17 項更新 | v1.2.0 §17.1；ACCEPTANCE_CRITERIA；本檔 §1、§8 |
| （規則要求，不是發現）OD-19 | — | 已記錄：v1.2.0 §12 加 OD-19 與逐字原話；本檔 §5、§8 | v1.2.0 §12；本檔 §5、§8 |

- **Round 3 審查 e 的發現與 Fix 8 的處理**（每個修正的 commit 訊息都有先紅紀錄：同一個測試在 `92b8ebf` 上因行為原因失敗、修正後通過；行號是 Fix 8 時的位置，之後可能偏移，以函式名為準）：

| ID | 嚴重度 | 處理 | 位置與測試 |
|---|---|---|---|
| M1 空的研究構想也能「定案並轉成正式研究」，轉了不能改 | Medium | 已修（`abbb512`，匯出行修正 `5fb7dc7`）：後端是把關點，三個軸都要有名稱、每軸至少一個標籤，否則回 400 `code=incomplete` 並列出缺什麼，原構想不鎖、不建正式研究；確認框先列出缺項、鎖住「定案」鈕、有「回去補分類軸」（焦點到第一個缺的欄位）；後端擋下時缺項留在確認框裡；瀏覽器上有還沒儲存的分類軸修改也要先存。兩個原本轉正空構想的測試改成先存完整分類軸（它們測的是 formal_pid 與題目留空，不是空分類軸） | `app/core_pro/paq/promote_readiness.py:16` `promote_missing_items`；`app/core_pro/paq/paq_routes.py` `promote_project`；`app/static/js/paq_project.js` `promoteMissingItems`、`renderPromoteMissing`、`backToFixTaxonomy`；`app/templates/paq.html`（`#promote-missing`）；`test_paq_promote_needs_axes.py`（4 個）、`test/js/test_paq_promote_missing.cjs`、`test_e2e_paq_promote_guard.py::test_empty_idea_promote_dialog_lists_what_is_missing_and_blocks` |
| M2 存過一次全文就顯示「寫論文 · 完成」 | Medium | 已修（`ccccdf8`）：完成＝每一章作者回報的完成度都是 100%（NOTE-036 的章節完成度）；有草稿只是「進行中」；說明寫「回報完成的章節 k/n」 | `app/core_pro/workflow_status.py` `build_workflow_status`（`section_progress`）、`load_section_progress`；`app/project_portfolio/project_routes.py` 兩個 workflow 路由；`test_workflow_manuscript_done.py`（5 個） |
| M3 開放註冊沒有開關、註冊訊息洩漏 Email 是否已註冊 | Medium | 已修（`cf82a85`）：`ROOTHINKS_REGISTRATION=open｜invite｜closed`（看不懂的值當 closed；沒設定＝open，本機開發與測試照舊）；邀請制要填對 `ROOTHINKS_INVITE_CODE`（沒設定邀請碼＝關閉）；關閉時註冊頁說明、送出回 403 不建帳號、登入頁不放「立即註冊」；正式 `docker-compose.yml` 預設 invite、dev overlay 預設 open；重複 Email 回統一訊息。兩個原本斷言「已被使用」的測試改成斷言統一訊息。**每人 AI 額度沒有做**（待辦，§10） | `app/env_flags.py` `registration_mode`；`app/auth/routes.py` `effective_registration_mode`、`register`；`app/templates/auth/register.html`、`login.html`；`docker-compose.yml`、`docker-compose.dev.yml`、`env.prod.template`；`test_registration_switch.py`（7 個） |
| M4 PROJECT_STATE 與 SAI.md 釘的 SHA 在分支上不存在 | Medium | 已修（`b646166`）：舊→新 SHA 對照表 `docs/commercial-grade/SHA_MAP_2026-12-14.md`（107 列，逐列核對 tree 相同）；本檔檔頭說明改寫與改名；§1、§2、§7、§13、§14 的「目前」指標改用新 SHA 或並列；SAI.md §0 修訂釘點並列新 SHA（v1.2.0 修訂 5） | 同 SAI 審查 r5 H1（下表） |
| L1 截圖腳本的寫作情境在 390 失敗 | Low | 已修（`cdcd81f`）：寫作情境等「匯入完成或跳出對話框」，有對話框就拍下來、選「取代」再繼續；轉正情境先存改過的分類軸（M1 之後必要）並多拍「空構想被擋」；`--strict` 讓任何情境失敗就結束碼 1，CI 用它，上傳步驟 `if: always()`。本機 `--strict` 87 張 0 失敗 | `test/e2e/take_screenshots.py` `_writing`、`promote_shots`、`main`；`.github/workflows/ci.yml`；`test_ci_workflow.py::test_ux_screenshot_failures_fail_the_e2e_job_but_still_upload` |
| L2 放進全文後沒存就離開，內容消失、沒有提醒 | Low | 已修（`3c78f52`，測試輔助函式改名 `69565b3`）：全文有還沒存成全文新版的變更（放進全文、直接打字、Word 匯入）時，離開前讓瀏覽器問一次；伺服器確認存檔或載入／還原全文版本後清掉 | `app/static/js/manuscript_soed.js` `markFusionDirty`；`app/static/js/manuscript_ws.js` `setupUnloadGuard`、`hasUnsavedFusion`；`app/static/js/manuscript_wsui.js`（Word 匯入）；`test_e2e_manuscript.py::test_leaving_after_push_to_full_text_without_saving_it_asks_first` |
| L3 PAQ 生成不能取消 | Low | **待辦**（§10，Approved for implementation）：要把取消事件傳到 PAQ 的 LLM 呼叫並加停止按鈕與測試，不是一兩行 | — |
| L4 手機寬度 Study 工具列擠壞 | Low | 已修（`a0a0d2e`）：工具列左組可換行、下拉不被壓縮、窄螢幕矩陣標題自己一行 | `app/static/css/study.css`（`.matrix-toolbar`）；`test_e2e_states.py::test_study_toolbar_is_readable_at_phone_width` |
| L5 CSP `'unsafe-inline'` | Low | **待辦**（§10）：約 99 個 inline handler，不是一兩行 | — |
| L6 用詞與帳號頁錯誤位置 | Low | 已修（`bd91475`）：帳號頁錯誤放在出錯的欄位旁（`aria-invalid`、`aria-describedby`、焦點）；「新增線路」→「新增連線」；文獻頁「取消鎖定」→「切換研究」、搜尋鈕→「AI 推薦文獻（另開 Google Scholar 分頁）」；寫論文頁沒有作用的「取消鎖定」鈕→可用的「回到我的研究」連結 | `app/auth/routes.py` `account`；`app/templates/auth/account.html`；`app/templates/lava_setup.html`、`app/static/js/lava_setup.js`；`app/templates/literature.html`；`app/templates/manuscript_workspace.html`；`test_account_errors_and_words.py`（3 個） |
| L7 模型連線要逐一指派約 20 個功能 | Low | **待辦**（§10，Proposed）：「全部用這條連線」要設計覆寫規則與鎖定的關係，不是一兩行 | — |
| L8 手機寬度首頁分頁標籤換行 | Low | 已修（`a0a0d2e`）：576 px 以下分頁不換行、第一個標籤只寫「研究構想」、頁面左右留白縮小 | `app/templates/dashboard.html`；`test_e2e_states.py::test_dashboard_tabs_stay_on_one_row_at_phone_width` |

- **SAI 審查 r5 的發現與 Fix 8 的處理**（全部在 `b646166`）：

| ID | 嚴重度 | 處理 | 位置 |
|---|---|---|---|
| H1 2026-12-14 歷史改寫讓文件裡的 SHA 幾乎全部失效，文件沒有說明 | High | 已修：對照表 `docs/commercial-grade/SHA_MAP_2026-12-14.md`（產生方法、核對指令、107 列逐列 tree 相同；不在表中的十六進位字串逐一分類）；本檔檔頭改寫成「12-14 改寫（tree 不變、SHA 換新）＋12-19 改名沿用改寫後的歷史」；「目前」指標換新 SHA（§1、§2、§7、§13、§14；SAI.md §0；v1.2.0 §0 起點與 §3）；歷史紀錄保留原文並指向對照表（本檔檔頭、SAI.md 檔頭與 §3、驗收矩陣「先紅證據」說明、G7 列）；寫成 v1.2.0 修訂 5 的勘誤（§19.4，第 7 節欄位）；G7「RT `b0e68bc`」是專案外原檔的逐字條文，repo 不改，註明新 SHA `ba95f51`（ACCEPTANCE_CRITERIA 註解、驗收矩陣、對照表），原檔要不要同步由協調者決定（§8） | 本檔；SAI.md；v1.2.0 §0、§3、§19.4；ACCEPTANCE_MATRIX；SHA_MAP |
| M1 PROJECT_STATE 沒有為 `a512954` 更新 §1、§2、§7、§14 | Medium | 已修：§1 記 `a512954` 改過的三個檔的 blob 為「前一版」、§2 與 §7 記 `a512954` 與 run 50490279514（五個 job id）、§4 記改名由誰做、§14 新時間；Fix 8 的 SAI commit 與 CI 由收尾 commit 寫入 | 本檔 §1、§2、§4、§7、§14 |
| L1 改名 commit 改了 SAI 文件與條件文字，沒有修訂紀錄 | Low | 已修：SAI.md 檔頭、v1.2.0 §0 修改紀錄、ACCEPTANCE_CRITERIA 註解都補記；改名改到的歷史句子（SAI.md §3 註、REPORT、HANDOFF、AUDIT_PROMPT、UX_BENCHMARK、本檔較早的 CI run 清單）註明「當時的分支名稱是 `claude/commercial-grade-20261211`」 | SAI.md；v1.2.0 §0；ACCEPTANCE_CRITERIA；docs/commercial-grade/* |
| L2 v1.2.0 §17.1 的專案外 sha256 有三份對不上 | Low | 已修：四份重量（OWNER_DECISIONS 也因 OD-17／OD-18 改了），舊值保留，寫明看得到的差異（分支名稱）與「沒有舊版可逐字比對」；有約束力的部分和現在的檔案一致 | v1.2.0 §17.1 |
| L3 §4／§5 的目前工作停在 12-12 | Low | 已修：§4 記 12-14 改寫、12-19 改名與本次 Fix 8；§5 第 1 項改成審查 f 與 SAI 審查 r6 | 本檔 §4、§5 |
| （規則要求，不是發現）OD-17、OD-18 與禁止 AI 署名 | — | 已記錄：v1.2.0 §12 加 OD-17、OD-18 與逐字原話；§13 第 14 條與 §19.3 是提議 **PA-08**（推上 GitHub 的內容不得有 AI 署名）；SAI.md §8 加 PA-08 一列；本檔 §8 | v1.2.0 §12、§13、§19.3；SAI.md §8；本檔 §8 |

- **Round 3 審查 d 的發現與 Fix 7 的處理**（全部在 `9241fd4`；它的 commit 訊息有每個修正的先紅紀錄：同一個測試在 `006cb64` 的程式上因行為原因失敗、修正後通過；行號是 Fix 7 時的位置，之後可能偏移，以函式名為準）：

| ID | 嚴重度 | 處理 | 位置與測試 |
|---|---|---|---|
| H1 寫論文卡片的「推送到全文」等鈕只在滑鼠懸停時出現，鍵盤到不了；匯出 Word 默默用舊的全文 | High | 已修：卡片動作一直顯示（不再只靠 `:hover`），有可見焦點；鍵盤 Tab 進編輯區時游標直接放進章節內容；工具列加一直看得到的「放進全文」（把開著的章節都放進全文）；匯出前比對全文和章節（開著的內容與伺服器最新存檔版本），全文比較舊時跳出「全文不是最新的」，可選「先放進全文再匯出」或「照目前全文匯出」；章節清單 API 回每章最新存檔版本。**後續（同一次 Fix 7）**：這個修正在 Chrome 上先造成往回的鍵盤陷阱（CI run 49008684806），`ae4b6a6` 修好：卡片動作列在 DOM 裡移到內文之後、從卡片退回畫布時不搬插入點（見 §2） | `app/static/css/manuscript.css:251`（`.card-actions`）；`app/static/js/manuscript_soed.js:930` `pushAllToFusion`、`:958` `fusionFreshness`、`:988` `_pushCardToFusion`；`app/static/js/manuscript_wsui.js:466` `exportFusionToWord`；`app/templates/manuscript_workspace.html:234`（`#btnPushToFusion`）；`app/core_pro/manuscript/manuscript_routes.py:928` `_latest_section_ver`；`test_e2e_manuscript.py::test_keyboard_only_write_save_push_export_puts_the_new_text_in_the_docx`（只用鍵盤，打開下載的 docx 檢查內容，並檢查 Tab 不會被困住）、`::test_export_warns_when_a_section_is_newer_than_the_full_text_and_can_merge_first`；`test_manuscript_sections_acl.py::test_sections_list_reports_each_sections_latest_saved_version` |
| M1 匯入 AI 草稿會蓋掉沒存的章節，不能復原 | Medium | 已修：章節有字時先問：同一章「插在游標處」（預設）或「取代目前內容」，不同章只有「換成『X』的草稿」；取消不動；取代或插入後的提示有「復原」 | `app/static/js/manuscript_soed.js:212` `importToEditor`、`:295` `_offerImportUndo`；`test_e2e_manuscript.py::test_importing_an_ai_draft_never_silently_wipes_unsaved_section_text` |
| M2 沒綁模型時顯示原始 `LLM_NOT_BOUND: Task … has no LLM binding`，還叫人稍後再試 | Medium | 已修：dispatcher 回白話訊息（代碼只進 log 與 `error_code`）；PAQ 立方體分類成「沒設定模型」（503，不叫人重試）；Study 比較每格寫原因；前端 `RtUI.notify` 把這類訊息換成白話說明，系統管理者多一顆「前往模型設定」（`/setup`） | `app/errors.py:67`；`app/llm_service/llm_dispatcher.py:90`；`app/core_pro/paq/paq_routes.py:386` `_cube_failure`；`app/llm_service/matching_tasks/task_6comp.py:132`；`app/static/js/rt_ui.js:108` `notify`；`app/static/js/manuscript_soed.js:1715`、`:2332`；`app/static/js/study_matrix_view.js:627`；`test_e2e_llm_not_bound.py`（3 個，用真的 dispatcher 錯誤字串）；`test_llm_not_configured_message.py`（3 個）；`test/js/test_rt_ui_llm_not_configured.cjs` |
| M3 Literature 步驟 4 在 390 寬破版 | Medium | 已修：手機寬度工具列換行、文件表改成一篇一張卡片（每格有標籤），沒有橫向捲動 | `app/templates/literature.html:31`（`@media (max-width: 767.98px)`）；`app/static/js/literature_app.js`（`data-label`、`.pipeline-actions`）；`test_e2e_states.py::test_literature_step4_fits_a_phone_width` |
| L1 註冊失敗清掉 Email、錯誤在頁首 | Low | 已修：保留 Email（密碼不放回）；錯誤放在出錯的欄位旁，設 `aria-invalid` 與 `aria-describedby`，焦點在該欄 | `app/auth/routes.py:138` `register`；`app/templates/auth/register.html`；`test_auth_form_keeps_input.py::test_register_mismatch_keeps_the_email_and_puts_the_error_beside_confirm`、`::test_register_bad_email_marks_the_email_field` |
| L2 登出後登入頁出現舊的「註冊成功，歡迎！」 | Low | 已修：登入後的頁面（導覽列下方）顯示並消耗 flash | `app/templates/_navbar.html`（`data-rt-flash`）；`test_auth_form_keeps_input.py::test_register_success_flash_does_not_reappear_on_the_login_page_after_logout` |
| L3 對話框關閉後焦點掉到 body | Low | 已修：`RtUI` 記住最後按到的按鈕（WebKit 用滑鼠按按鈕不給焦點）；任何 Bootstrap modal（包括 JS 開的轉正確認框）關閉後焦點回到開它的按鈕；刪除文件後那一列不見了，焦點放到步驟 4 標題 | `app/static/js/rt_ui.js:170` `returnFocusTarget`、`:176`；`app/static/js/literature_app.js:399` `deletePaper`；`test_e2e_flows.py::test_focus_returns_to_the_button_after_a_mouse_opened_dialog_is_cancelled`、`::test_focus_lands_on_the_step_4_title_after_a_paper_is_deleted` |
| L4 CSP `'unsafe-inline'`；KaTeX、bootstrap.bundle、403 頁 CSS 缺 SRI | Low | **部分**：SRI 已補（雜湊用和 CDN 同版本的 npm 檔案算，和既有的 Bootstrap 雜湊一致）並加測試擋所有樣板；`'unsafe-inline'` **待辦**（要先把約 99 個 inline handler 搬走，不是一兩行；§6、§10）；Google Drive 兩個沒有版本的載入程式不能加 SRI（測試明列例外） | `app/templates/study.html:141-143`、`collaboration.html:38`、`change_impact.html:35`、`errors/403_module.html:19,21`；`test_cdn_sri.py::test_every_cdn_script_and_stylesheet_has_sri` |
| L5 `/api/literature/system_profile` 任何登入者都能讀 | Low | 已修：只給系統管理者（`require_system_admin`）；一般使用者的頁面不再要求 | `app/core_pro/literature/literature_routes.py:1637` `system_profile`；`app/static/js/literature_app.js` `loadSystemProfile`；`test_security_r0_flask.py::test_system_profile_is_for_system_admins_only` |
| L6 資料守門測試在 checkout 放在 /tmp 時失敗；create_app 在 checkout 寫出 `data/sys/llm_match.db` | Low | **部分**：測試已修（用標準函式庫目錄、固定工作目錄），在 `/tmp` 底下的 worktree 先紅後綠；`llm_match.db` 的路徑**待辦**（要讓模型設定資料庫跟資料目錄設定走，牽動部署與既有資料位置；§6、§10） | `test/unit/test_data_safety_guard.py::test_symlinked_data_and_real_databases_are_refused` |
| L7 狀態前後不一致（步驟 3／4、投稿頁／Study） | Low | **待辦**（Proposed，§10）：三個畫面讀三種狀態來源，要統一成 `paper_parse_state`，不是一兩行 | — |
| L8 PAQ 生成不能取消 | Low | **待辦**（Proposed，§10）：要把取消事件從頁面傳到 PAQ 的 LLM 呼叫並加停止按鈕與測試 | — |
| L9 用詞（專案／研究構想、RPI Score、英文章節名、「線路」、任務代碼） | Low | **待辦**（Proposed，§10）：跨多頁的用詞整理，要先定詞表 | — |
| L10 浮動「AI 找文獻」鈕蓋住最後一列的連結與提示 | Low | **待辦**（Proposed，§10）：被蓋的連結在表格自己的捲動區，要在那個捲動區留白並調整提示位置，不是一兩行 | — |
| L11 Study 左側欄只有圖示，空狀態卻叫人按「文獻選取」 | Low | 已修：提示裡直接放「打開文獻選取」按鈕（畫出同一個圖示），鍵盤可按 | `app/templates/study.html:305`；`test_e2e_states.py::test_study_empty_hint_is_not_cut_off_when_the_paper_sidebar_is_open`（加上用 Enter 按提示裡的按鈕打開側欄） |
| L12 登入失敗後 `?next` 掉了 | Low | 已修：表單網址用 `url_for` 編碼 `next`，含 `?`、`&` 的站內網址不會被切斷（舊版 `/study/view?pid=E2E-p&tab=papers` 失敗一次後剩 `/study/view?pid=E2E-p`） | `app/templates/auth/login.html:43`；`test_auth_form_keeps_input.py::test_failed_login_keeps_the_whole_next_url_and_success_goes_there` |

- **SAI 審查 r4 的發現與 Fix 7 的處理**：

| ID | 嚴重度 | 處理 | 位置 |
|---|---|---|---|
| RT-SAI4-L1 ACCEPTANCE_CRITERIA.md 不在 SAI.md §0、沒釘版本、不在 pathspec | Low | 已修：SAI.md §0 加一列（提議納入；依 OD 運作）；本檔 §1 記它最後改動的 commit 與 blob；檔頭與 §13 第 3 步的 pathspec 加上它；驗收矩陣維持不釘並寫明理由 | SAI.md §0；本檔檔頭、§1、§13 |
| RT-SAI4-L2 稽核說明沒有 sha256 | Low | 已修：v1.2.0 提議 §17.1 加一列（路徑、sha256、有約束力的部分、為什麼不放進 repo；修訂 4） | v1.2.0 提議 §17.1 |
| RT-SAI4-L3 §6 依賴指向舊 run、§5 漏 PA-07、`dashboard.js:274` 偏移 | Low | 已修：§6 改指向 run 48995337119 的 dependency-audit job；§5 第 3 項加 PA-07；§3 改用函式名 `renderTempCards` 並註明兩個時點的行號 | 本檔 §3、§5、§6 |
| RT-SAI4-L4 §11「不重評」沒有條件、「—」沒寫「無量測」 | Low | 已修：三列寫出具體的重評條件；「基準」與其他空欄改成「無量測」或實際基準（AUD-F4 的基準是「應 2 次」） | 本檔 §11 |
| RT-SAI4-L5 §10 把未達成的運作條件標成 Proposed | Low | 已修：U5、F7、F5、F3 的缺口改為「Approved for implementation」，並寫出對應的未達成條件與 OD | 本檔 §10 |
| RT-SAI4-L6 README 仍寫 SAI v1.1.0、Python 3.10+，沒有人負責 | Low | 已修：§4 寫入權表把 README 給 SAI 維護者；README 改指向 SAI.md §0（v1.1.0＋v1.1.1＋v1.1.2）並寫明 3.12 開發基線；v1.2.0 §18 C-06 標已處理 | README.md:17、:31、:86；本檔 §4；v1.2.0 提議 §18 |

- **Round 3 審查 c 的發現與 Fix 6 的處理**（每個修正的 commit 訊息都有先紅紀錄：同一個測試在 `becc05e` 上因行為原因失敗、修正後通過；行號是 Fix 6 時的位置）：

| ID | 嚴重度 | 處理 | 位置與測試 |
|---|---|---|---|
| M1 Study「文獻選取」側欄 axe critical／serious | Medium | 已修（`8283c8f`）：每個勾選框有寫出論文標題的 `aria-label`；深色側欄上的「閱讀全文」「收合」「加入」改成對比足夠的樣式；維度勾選框至少 24 px 高；e2e 的 axe 用**真的點擊**打開側欄，掃「勾了兩篇」「比較完成」與 390 寬三種狀態 | `app/static/js/study_core.js:275` `renderPaperList`（`:329` aria-label）；`app/static/css/study_matrix.css`；`app/templates/study.html`；`test_e2e_states.py::test_loaded_states_have_no_serious_accessibility_issues[study-sidebar-papers-picked]`、`[study-sidebar-matrix-compared]`、`::test_study_paper_sidebar_at_phone_width_has_no_serious_accessibility_issues` |
| M2 剛上傳、還沒解析的 PDF 顯示成「全文／處理中」 | Medium | 已修（`8283c8f`）：新的 `paper_parse_state`（ready／processing／not_parsed／failed，停住超過 600 秒且沒有執行中的鎖算失敗）給 Study 側欄與文獻庫共用；Study 寫「可閱讀／解析中／尚未解析／解析失敗」並附到文獻頁的連結，文獻庫只有解析完成才顯示「全文／去研讀」，否則「已上傳，待解析」；`escapeHtml` 也跳脫引號 | `app/core_pro/paper_parse_state.py:55`；`app/core_pro/study/study_routes.py:1441`；`app/core_pro/literature/literature_library_routes.py:42` `_annotate_parse_state`；`app/static/js/literature_library.js:106`；`test_paper_parse_state.py::test_parse_state_rules`、`::test_study_paper_list_tells_uploaded_from_running`、`::test_library_rows_carry_the_parse_state_of_their_pdf`；`test/js/test_paper_parse_state_ui.cjs` |
| L1 PAQ 生成與立方體不能取消 | Low | **待辦**（Proposed，§10）：要把取消事件從頁面一路傳到 PAQ 的 LLM 呼叫並加停止按鈕與測試，不是一兩行；預覽機制已保護資料（審查 c 的判斷） | — |
| L2 建立研究構想對話框按 Enter 不送出 | Low | 已修（`8283c8f`）：對話框是真的 `<form>`，按鈕 `type=submit` | `app/templates/dashboard.html:103`、`:171`；`test_e2e_flows.py::test_enter_in_the_project_name_creates_the_project` |
| L3 刪除確認只寫研究代碼 | Low | 已修（`8283c8f`）：寫「名稱（代碼）」 | `app/static/js/dashboard.js:927` `deleteProject`；`test/js/test_dashboard_delete_confirm_name.cjs` |
| L4 提示框蓋住文獻頁頁首的「目前研究」 | Low | 已修（Fix 6 第 2 個 commit）：文獻頁 `<body data-rt-notice-placement="bottom-start">`，提示預設在左下角；手機寬度左下角提示不伸到右下角浮動鈕底下；`rt_ui.js` 改版本號（`?v=1.4`） | `app/static/js/rt_ui.js:63` `host`；`app/templates/literature.html:288`；`test_e2e_states.py::test_literature_notices_do_not_cover_the_current_study_or_the_ai_button[1280]`、`[390]`（在 `becc05e` 上兩個都紅：1280 提示 `left 844` 蓋到「目前研究」`right 909.8`；390 也重疊） |
| L5 側欄打開時中間的空狀態文字被切掉 | Low | 已修（`8283c8f`）：提示文字可換行（min-width 12em）。**既有測試期望的刻意改變**：`test_study_layout_guard.py::test_placeholder_hint_does_not_go_vertical` 原本要求 `nowrap`，現在接受 `nowrap` 或 `min-width >= 8em`（它要守的是「文字不變成直排」，不是不換行）；這不是放寬驗收條件，G3 核對者要知道這一處 | `app/static/css/study.css:207`；`test_e2e_states.py::test_study_empty_hint_is_not_cut_off_when_the_paper_sidebar_is_open`；`test/unit/test_study_layout_guard.py:109` |
| L6 390 寬時浮動「AI 找文獻」蓋住批次按鈕 | Low | 已修（`8283c8f`）：小於 576 px 只留 44×44 圖示，名稱靠 `aria-label` | `app/templates/literature.html:26`；`test_e2e_states.py::test_floating_ai_search_button_is_icon_only_at_phone_width` |
| L7 文件過時（REPORT F5 列、UX_TASKS 的截圖資料夾） | Low | 已修（Fix 6 第 2 個 commit，文件）：REPORT F5 列改成「Round 3 已加停止比較」並標為歷史更正；UX_TASKS 指向 `fix6/` 並說明各輪資料夾；ACCEPTANCE_MATRIX F5 列加上用真點擊打開側欄的 axe 狀態 | `docs/commercial-grade/REPORT.md:130`；`docs/commercial-grade/UX_TASKS.md:18`；`docs/ACCEPTANCE_MATRIX.md` F5 列 |
| L8 筆記面板「儲存」斷行、提示中英混雜 | Low | 已修（`8283c8f`） | `app/templates/study.html:390`；`test_e2e_states.py::test_study_notes_header_save_stays_on_one_line_and_hint_is_plain` |
| 觀察：「匯出 Word」匯出的是全文版本，不是剛存的章節版本 | 不扣分 | **待辦**（Proposed，§10）：在按鈕旁說明匯出哪一版；審查者列為觀察，不是發現 | — |

- **SAI 審查 r3 的發現與 Fix 6 的處理**：

| ID | 嚴重度 | 處理 | 位置 |
|---|---|---|---|
| RT-SAI3-M1 提議稿 §16 抄了過時的動態狀態 | Medium | 已修：§16「執行狀態」欄不再寫審查輪次、分數、「待審查」、修正 commit，改指向本檔 §3、§7、§10；只留不隨審查變動的事實（延後、只有模擬等）；欄位說明寫明這個規則（修訂 3） | v1.2.0 提議 §16 |
| RT-SAI3-L1 OD-15 時間標「Owner 當地時間」 | Low | 已修：改成「12:30（UTC，依 OWNER_DECISIONS.md）」，SAI.md §8 PA-06 列也標 UTC | v1.2.0 提議 §12；SAI.md §8 |
| RT-SAI3-L2 本檔「待審查 b」過時句、[verified] 行號偏移 | Low | 已修：§3 Fix 4 列與 §10 的「待審查 b」改成現況與正式分類；M4 的 `paq_routes.py:364` 註明是 `ff2a0bf` 的行號（`_cube_failure`）；Fix 5 表註明行號是 `388badf` 的位置 | §3、§7、§10 |
| RT-SAI3-L3 驗收矩陣的核對 SHA 過時、U4／U5／F5／F3 缺 Fix 5 測試 | Low | 已修：U4、U5、F3、F4、F5、F8 列補上 Fix 5 與 Fix 6 的測試函式；表頭改成在 Fix 6 最後一個改程式的 commit 上核對；本節 250 個 `檔案::函式` 參照用程式逐一核對都存在 [verified：Fix 6 本機腳本] | `docs/ACCEPTANCE_MATRIX.md` 商用等級逐條表 |
| RT-SAI3-L4 COL-02 測試順序相依 | Low | 已修（`8283c8f`）：測試用自己建立的 `cid` 找那一筆，不靠 `items[0]`；在 `becc05e` 上照矩陣順序跑是紅（`assert 'responded' == 'confirmed'`），兩種順序現在都過 | `test/unit/test_sai_review_workflow.py:146` |
| RT-SAI3-L5 HANDOFF 過時句與 LAVA-Cowork repo | Low | 已修：§1 第 11 行標為歷史並指向各 repo 的 PROJECT_STATE；ASR、Rootmedicals 兩列改成 OD-11／OD-13／OD-14 的 SpadesZ repo，寫明不再改 LAVA-Cowork；Roothinks 狀態句改指向本檔 | `docs/commercial-grade/HANDOFF.md:11`、`:15`、`:19`、`:21`、`:22` |
| OD-16（不是審查發現；Fix 6 規則要求） | — | 已記錄：v1.2.0 提議 §12 加 OD-16 與原話；§8、§10 的通過門檻改成 >95（程式審查與 SAI 稽核），登錄為提議 **PA-07**，§19.2 有第 7 節全部欄位；`ACCEPTANCE_CRITERIA.md` 兩處「通過」逐字同步成專案外原檔；§17.1 更新 OWNER_DECISIONS.md 與原檔的 sha256；本檔 §2、§5、§7、§8。只加嚴 | v1.2.0 提議 §8、§10、§12、§16、§17.1、§19.2；SAI.md §0、§8；ACCEPTANCE_CRITERIA |

- **Round 3 審查 b 的發現與 Fix 5 的處理**（每個修正的 commit 訊息都有先紅紀錄；先紅＝同一個測試在修正前的程式上因行為原因失敗；表中的行號是 `388badf` 的位置，之後的 commit 可能讓行號偏移，以函式名為準）：

| ID | 嚴重度 | 處理 | 位置與測試 |
|---|---|---|---|
| M1 沒有立方體就轉正的正式研究是死路 | Medium | 已修（`e6684c7`）：正式研究可用**伺服器存的固定分類軸**補生成一次立方體，已有立方體回 409；轉正確認框提醒沒有立方體 | `app/core_pro/paq/paq_routes.py:281`（`run_paq_task` 的 task_2cubegen）；`app/static/js/paq_project.js:298` `offerFormalCubeGeneration`；`test_paq_cube_errors.py::test_formal_study_without_cube_can_generate_it_from_its_fixed_axes`；`test/e2e/test_e2e_paq_formal_cube.py::test_promoted_without_cube_can_still_finish_the_topic_step` |
| M2 解析卡在「解析中」、上傳不查檔案內容 | Medium | 已修（`71dc0a8`）：解析元件啟動不了時標「失敗」並寫白話原因；上傳查 `%PDF-` 與圖片檔頭，不符回 400 | `app/core_pro/literature/literature_batch_routes.py:32` `_looks_like_pdf`、`:357`；`test_literature_stop.py::test_parsing_engine_that_cannot_start_marks_the_paper_failed_not_stuck`；`test_upload_preservation.py::test_upload_checks_the_file_content_not_only_the_name`、`::test_pdf_with_a_short_preamble_before_the_header_is_still_accepted` |
| M3 匯入引用資料的錯誤是原始 JS 例外 | Medium | 已修（`3afb601`）：欄位旁白話錯誤、`aria-invalid`、焦點回欄位、成功後清掉 | `app/static/js/literature_library.js:388` `setImportError`；`test/e2e/test_e2e_states.py::test_citation_import_error_is_plain_and_next_to_the_field` |
| M4 `progress_summary` 對沒有專案的帳號列出全站正式研究代碼 | Medium | 已修（`2fdfb70`）：session 模式沒有成員關係就回空 | `app/core_pro/manuscript/manuscript_routes.py:1141`；`test_section_progress.py::TestSummary::test_account_with_no_projects_gets_an_empty_summary_not_every_project` |
| M5 載入後的畫面有 axe serious；CI 的 axe 只掃初始狀態 | Medium | 已修（`3afb601`）：矩陣按鈕可見文字在名稱裡、小字對比、Dashboard 流程標籤色票、可捲動區可聚焦；CI 的 axe 加 wcag22aa 並掃三種載入後狀態 | `app/static/js/study_matrix_view.js:261,298`；`app/static/js/dashboard.js:94`、`:1399`；`app/static/css/paq.css`（`.rt-wf*`）；`test/e2e/browser.py` `run_axe`；`test_e2e_states.py::test_loaded_states_have_no_serious_accessibility_issues`（study-matrix-loaded、dashboard-formal-tab、dashboard-create-dialog） |
| M6 手機寬度文獻庫標題欄約 25px | Medium | 已修（`3afb601`）：小於 576px 改兩欄卡片 | `app/templates/literature.html:272`（`.rt-lib-table`）；`test_e2e_states.py::test_literature_library_titles_are_readable_at_phone_width` |
| L1 PAQ 標頭小標籤壓在值上 | Low | 已修（`b9858f5`） | `app/templates/paq.html:29-46`；`test_e2e_states.py::test_paq_header_labels_do_not_overlap_their_values` |
| L2 正式研究的軸仍顯示 × 與「新增項目」 | Low | 已修（`e6684c7`） | `app/static/js/paq_interact.js:79` `renderTaxonomyUI`；`test/js/test_paq_formal_tags_fixed.cjs` |
| L3 內部代碼與英文外露 | Low | **部分**：上傳訊息（`71dc0a8`）、比較表保存、Dashboard「寫論文」（`3afb601`）、設定頁 CPU／解析篇數、引用建議「相關度 n%」、存檔時間 24 小時制（`b9858f5`）。**未做**：「目前研究：<代碼>」「取消鎖定」、Manuscript 右側面板用詞（待辦，§6、§10） | `test_r3b_plain_words.py::test_user_messages_do_not_show_internal_ids_or_english_labels`、`::test_setup_cpu_and_parse_choices_are_in_plain_chinese` |
| L4 零寬字元當專案名稱可通過 | Low | 已修（`b9858f5`） | `app/project_portfolio/project_routes.py:88` `_clean_project_name`；`test_project_name_server_validation.py`（`"\u200b"` 等兩例） |
| L5 CSP `'unsafe-inline'`、約 99 個 inline onclick | Low | **待辦**（Proposed，§10）：要改所有模板的 inline handler，不是一兩行 | `app/__init__.py:656` |
| L6 登入頁顯示研究步驟 | Low | 已修（`b9858f5`） | `app/templates/_navbar.html:43`；`test_r3b_plain_words.py::test_login_page_does_not_offer_the_research_steps` |
| L7 PAQ 生成與立方體沒有取消 | Low | **待辦**（Proposed，§10）：要接取消事件到 LLM 呼叫，不是一兩行 | — |
| L8 引用「採用」不插入正文 | Low | **待辦**（Proposed，§10）：要設計插入位置與格式（UX_BENCHMARK 第 10 項） | — |
| L9 對話框沒有名稱、選單只有 title、Esc 不能關 | Low | **部分**：名稱與 label 已修（`3afb601`；`test_e2e_states.py::test_manuscript_version_menus_have_real_labels`、dashboard-create-dialog 狀態）；**Esc 不關**是刻意的（`data-bs-keyboard="false"` 避免誤按丟掉已填內容），留待 Owner／審查者判斷（§10） | `app/templates/dashboard.html:93`；`app/templates/manuscript_workspace.html:139,220` |
| L10 提示條會疊 | Low | 已修（`b9858f5`）：同一區最多 3 條，舊的先移掉 | `app/static/js/rt_ui.js:83`；`test/js/test_rt_ui_notice_cap.cjs` |

- **SAI 審查 r2 的發現與 Fix 5 的處理**：

| ID | 嚴重度 | 處理 | 位置 |
|---|---|---|---|
| RT-SAI2-01 PROJECT_STATE 的 SAI.md 值與「只多本檔」說法過時 | Medium | 已修：改成「最後一個改程式或 SAI 的 commit＋CI」的記法，改 SAI 的 commit 同時更新 §1、§2、§7、§14 | 本檔檔頭、§1、§2 |
| RT-SAI2-02「對齊有效 SAI」沒走提議登錄 | Medium | 已修：登錄為 PA-06，有第 7 節全部欄位，「本 SAI」改成「有效 SAI」的定義；OD-15 記成 Owner 決策；SAI.md 檔頭修改紀錄已更新 | SAI.md §7、§8；v1.2.0 §0、§12、§13 第 13 條、§19.1 |
| RT-SAI2-03 v1.1.1／v1.1.2「已核准」沒有依據 | Medium | 已修：寫明實際依據（SpadesZ 帳號提交，沒有原話），請 Owner 確認；效力不變 | SAI.md §0；v1.2.0 §12「既有」列；§8 第 3 項 |
| RT-SAI2-04 v1.1.x 需求沒有到測試函式 | Medium | 已修：已實作的 v1.1.x 需求逐列對到 `檔案::函式`（全部跑過、通過）；RES-02／03 更新為「部分已測」 | ACCEPTANCE_MATRIX「v1.1.x 已實作需求對照到測試函式」；v1.2.0 §16 |
| RT-SAI2-05「照上面的接手順序」 | Low | 已修：§13 的提議段落移走，接手順序後面只留一行指向 PA-06 | §13 |
| RT-SAI2-06 Owner 要先看定位 | Low | 已修 | §5 第 2 項；§8 第 1 項 |
| RT-SAI2-07 核對時間早於提交 | Low | 已修：§14 寫實際核對完成時間，最後一個 commit 也更新 | §14 |
| RT-SAI2-08 OD-13 改寫句放在引號裡 | Low | 已修：改成敘述，註明原話只有「刪掉」 | v1.2.0 §12 |
| RT-SAI2-09 手抄測試數字 | Low | 已修：標為一次性本機紀錄，現況看 CI log | §6、§7 |
| RT-SAI2-10 AGENTS.md 要的工具不存在 | Low | 已修：工具不存在時改用 `rg` 與讀檔並在報告註明 | AGENTS.md |
| RT-SAI2-11 `test_fusion_push_fidelity` 期望的改變沒記 | Low | 已修 | §3 Fix 4 表 H1 列 |

- **SAI 審查 r1 的 14 個發現與處理**：

| ID | 嚴重度 | 處理 | 位置 |
|---|---|---|---|
| RT-SAI-01 規格 SHA 不可重現 | Medium | 已修：改成可重現的定義與指令 | 本檔 §1；v1.2.0 提議 §0 |
| RT-SAI-02 交接資訊過時 | Medium | 已修：HEAD、CI、候選分支說法 | 本檔 §2、§4、§14 |
| RT-SAI-03 需求→測試只到檔案 | Medium | 已修：每條一列到測試函式；找到 F3 後端缺陷並修（`a8eba27`）；R1-2 測試加斷言（`b63103d`） | ACCEPTANCE_MATRIX |
| RT-SAI-04 規範來源在 repo 外 | Medium | 部分：路徑、sha256、決策頁原文、Owner 逐字原話進 repo；NOUS 全文待 Owner（公開 repo） | v1.2.0 提議 §12、§17.1；§8 |
| RT-SAI-05 PA-01～04 缺修訂欄位 | Medium | 已修：SAI.md §8.1；本檔 §8 列為合併前必須決定 | SAI.md §8.1 |
| RT-SAI-06 帳本準確不在不變條件 | Low | 已修：§6 第 9 條（提議文字） | v1.2.0 提議 §6 |
| RT-SAI-07 寫入權矛盾 | Low | 已修：記錄協調者書面授權，列為例外 | 本檔 §4 |
| RT-SAI-08 缺 OD-13 | Low | 已修 | v1.2.0 提議 §12、§13 |
| RT-SAI-09 發佈關卡把只產報告的 job 當關卡 | Low | 已修：五個 job 照跑，另加「報告已審閱」 | v1.2.0 提議 §11 |
| RT-SAI-10 prereg 標「規範」 | Low | 已修 | v1.2.0 提議 §17 |
| RT-SAI-11 HANDOFF:7、SAI.md 檔頭 | Low | 已修 | HANDOFF、SAI.md |
| RT-SAI-12 v1.0.1 PDF 不在 repo | Low | 待 Owner：已記錄「不在 repo、雜湊未知」 | SAI.md §0；§8 |
| RT-SAI-13 待辦沒有 Implemented and verified／Under evaluation | Low | 已修 | 本檔 §10 |
| RT-SAI-14 評分權重重抄 | Low | 已修：§10 只引用 | v1.2.0 提議 §10 |

## 8. 待決與已核准的 Owner 決策

**已核准**：OD-01～OD-10、OD-12、OD-13、**OD-15**、**OD-16**、**OD-17**、**OD-18**、**OD-19**（對本 repo 有效的部分與 Owner 逐字原話見 SAI v1.2.0 提議 §12）；NOUS PTSC v0.2.1（Track 1 GO、Track 2 與 NOUS Core HOLD）；v1.1.0 凍結、v1.1.1／v1.1.2 標「核准」（依據待確認，見下面第 3 項）
[reported：專案外 `root-phases/sai/OWNER_DECISIONS.md`（加入 OD-19 後 sha256 `356c0995…`；加入 OD-17、OD-18 後 `b2ce722d…`；加入 OD-16 後是 `a666e240…`，全文雜湊見 v1.2.0 提議 §17.1）；SAI.md §0]。
**OD-16**（2026-12-12 15:04 UTC，逐字）：「改成95分」。程式審查與 SAI 稽核都要連續兩位不同的全新審查者各自 >95 且無 Critical／High 才算通過（原本 >90）；91–95 不算通過；取消 5 輪上限，連續兩輪沒有進步就停下回報；不得降低。門檻即時運作；寫進 SAI 的文字是提議 PA-07（v1.2.0 §19.2），啟用照下面第 4 項。
**OD-15**（2026-12-12 12:30 UTC，逐字）：「先不管那lava新分支 sai搞定後你先跟我講他的定位我看一下有沒有跟原本目標偏移 我同意啟用後其他子代理要對齊sai不要跑偏」。(a) 不處理 LAVA-Cowork 新分支（Roothinks 沒有）；(b) 啟用前先報告定位；(c) 啟用後代理對齊有效 SAI＝PA-06，啟用前是提議。
**OD-17**（2026-12-14，Owner 在主聊天室說、由主聊天室的 Claude 轉述，逐字）：「以後所有推上GitHub的都不準有Ai署名」。推上 GitHub 的東西都不得有 AI 作者或提交者、Co-Authored-By 或「Generated with Claude Code」；主聊天室隨後改寫了分支歷史（tree 不變、SHA 換新，對照表見檔頭）。規則即時運作；寫進 SAI 的禁止條文是提議 PA-08（v1.2.0 §13 第 14 條、§19.3）。
**OD-18**（2026-12-19 12:57 UTC，逐字）：「同意 改完就可以開始你剛剛要做的動作了」（回答協調者「檢查每個 commit 的作者與提交者、把 AI 身分改成 Owner、工作分支改成不含 claude 的名稱，舊分支保留到 Owner 同意刪除，然後繼續第 5 輪」的提議）。結果：新分支 `commercial-grade-20261211`，舊分支 `claude/commercial-grade-20261211` 還在 origin，沒有刪。
**OD-19**（2026-12-22 05:35 UTC，Owner 在主聊天室說、由主聊天室的 Claude 轉述，逐字）：「Great 那你可以繼續做了 root那邊的」（回答「1 全部繼續修 / 2 只修 Roothinks」，方案 1 是建議的那個）。第 6 輪後暫停，恢復時四個系統都繼續修，即使 DTM、ASR、Rootmedicals（以及 Roothinks 的程式審查）連續兩輪沒有進步；Rootmedicals 的出血字詞部分不適用本 repo。
OD-11、OD-14 只關於 ASR 與 Rootmedicals，不適用。

**待決**（合併前必須決定的放前面）：
1. **啟用前（OD-15 (b)）：向 Owner 報告每個系統在 SAI 裡寫的定位，讓 Owner 檢查有沒有偏離原本目標（OD-02）**。Roothinks 的定位寫在 v1.2.0 提議 §1（研究大腦＋NOUS 實驗室）與 SAI.md §1。這一步由協調者向 Owner 報告；還沒做。
2. **PA-01～PA-04：程式已在本分支執行但未核准**。合併前逐一核准或排除（各自的回退方式在 SAI.md §8.1；v1.2.0 提議 §18 C-02）。
3. **請 Owner 確認 v1.1.1、v1.1.2 為已核准**（原話、日期、範圍）：repo 裡只有 SpadesZ 帳號的提交紀錄（SAI.md §0；SAI 審查 r2 RT-SAI2-03）。確認前效力不變。
4. 啟用 v1.2.0 提議（PA-05）、PA-06（啟用後代理對齊有效 SAI）與 PA-07（通過門檻 >95 寫進 SAI；門檻本身已依 OD-16 運作）——全部或部分；在第 1 項之後。
5. SAI v1.2.0 提議 §18 的 C-01（合併順序和 SAI.md §5 的關係）、C-03（截圖證據放哪裡、保存多久）。
6. 把 `e2e` 等 job 設為 `main` 的必要檢查。
7. NOUS PTSC v0.2.1 全文是否放進 repo（本 repo 是公開的；目前只放決策頁原文與 sha256，見 v1.2.0 提議 §17.1）。
8. 原始基底 v1.0.1 PDF 是否放進 `docs/spec/`，或記錄 sha256 與保存位置（SAI.md §0）。
9. 「SAI 維護者可逐字同步專案外條件進 ACCEPTANCE_CRITERIA.md」的例外權限（§4）——目前是協調者授權，Owner 未表示。
10. 審查者、Fix 4～Fix 7 為了看樣式，用本機代理送出 SRI 相同的 CDN 檔案（只用於截圖與審查，不在 repo 的測試裡）；這和「不繞過被擋主機」的界線是否要寫成規則（審查 a 建議）。
11. 正式站 VM 何時照 [HANDOFF §5](docs/commercial-grade/HANDOFF.md) 搬遷。
12. 取消發生在 provider 回傳後仍記為取消、token 照記；prereg K4 門檻暫定 0.05；樣本數規則 [reported：REPORT §5]。
13. EXP-PTSC-T1-001 真實 provider run 的 Owner Gate（前置見 SAI v1.2.0 提議 §15）。
14. SAI.md §3.1 發佈前五項 Owner 動作；SAI.md §3.5 的 H10 日誌權限是否在上線後重新開放；Gate D 新模型與相依。
15. **LAVA-Cowork 舊工作分支**：Roothinks 從來不在 LAVA-Cowork 群組，**沒有要刪的分支**。LAVA-Cowork/LAVASR 與 LAVA-Cowork/rootmedicals 的工作分支刪除已由 Owner 核准（OD-11、OD-13），但這台機器不能刪 GitHub 分支，要 Owner 在 GitHub 上刪 [reported：OWNER_DECISIONS.md「Not decided」]。
16. **舊工作分支 `claude/commercial-grade-20261211`**：改名後保留在 origin，等 Owner 同意再刪（OD-18）；修正代理不碰它，也不能刪 GitHub 分支。
17. **專案外驗收條件原檔 G7「凍結版本 RT `b0e68bc`」**：這是改寫前的 SHA，改寫後是 `ba95f51`（tree 相同）。協調者已在原檔加註（2026-12-19 15:08Z：「（12-14 改寫歷史後同內容的 commit 是 ba95f51）」），repo 版在 Fix 9 逐字同步（SAI 審查 r6 I1）；條文本身沒改。已處理，留作紀錄。
18. PA-08（不得有 AI 署名寫進 SAI）是否啟用：規則本身依 OD-17 已在運作，和第 4 項一起決定。
19. **程式審查循環暫停（OD-16 連續兩輪沒有進步：85→80→78）**：要不要繼續修審查 g 與 SAI 稽核 r7／r8 的發現（§6），由 Owner 決定。協調者向 Owner 回報；在 Owner 回答前不派修正代理。
20. **密碼最短長度**：網頁註冊與 `flask create-user` 都是至少 8 字。OWASP Authentication Cheat Sheet 說沒有 MFA 時短於 15 字算弱（有 MFA 時短於 8 字算弱）；Roothinks 沒有 MFA。要不要一起提高（會影響之後註冊的使用者），是產品決定；證據檢查只報告、沒有改（EVIDENCE.md §RT-R3F-M2）。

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
「Implemented and verified」在這裡指：已實作，而且有一位不是作者的審查者核對過（附哪份報告）。「Under evaluation」指：已實作，等下一位審查者評分。

| 項目 | 分類 | 來源 |
|---|---|---|
| Round 2 審查 #1 的 M1、L1～L5 修正 | Implemented and verified | 第二位審查者核對 [reported：`reviews/roothinks-r2.md`] |
| 比較矩陣可見的停止按鈕（AUD-F5 剩餘限制） | Implemented and verified | 審查 a：Study 比較可以停止 [reported：`reviews/roothinks-r3a.md`]；e2e `test_study_compare_stop_reaches_the_real_backend` |
| PAQ 先預覽再採用、可復原；文獻快速篩選與復原（U6） | Implemented and verified | 審查 a 判 U6 達成 [reported：roothinks-r3a] |
| Round 2 審查 #2 的 L1～L5 修正 | Under evaluation（審查 a 判 Round 1／2 條件達成，但沒有逐項點名） | commit `dd54f72`、`539040e`、`99c2a94` |
| Fix 4：審查 a 的 H1（渲染點）、H2、M1～M6、L1～L7 | Implemented and verified（審查 b 評過，79 分；審查 b 新發現的 M1「轉正無立方體」由 Fix 5 修）[reported：roothinks-r3b] | §3 Fix 4 表；`reviews/roothinks-r3b.md` |
| Fix 5：審查 b 的 M1～M6、L1、L2、L3（部分）、L4、L6、L9（部分）、L10 | Implemented and verified（審查 c 在 `a1b315b` 上重跑 4 個 Fix 5 測試都先紅，並判 R3b M2、M4 修好；沒有逐項點名每一條）[reported：roothinks-r3c] | §7 審查 b 表 |
| Fix 5：SAI 審查 r2 的 RT-SAI2-01～11 | Implemented and verified（SAI 審查 r3 核對 PROJECT_STATE 記法、PA-06 欄位、v1.1.x 對照與 Owner 原話）[reported：sai-roothinks-r3] | §7 SAI 審查 r2 表 |
| Fix 6：審查 c 的 M1、M2、L2～L8 | Under evaluation（審查 d 評過整體、80 分，報告沒有逐項點名 Fix 6 的每一條）[reported：roothinks-r3d] | §7 審查 c 表 |
| Fix 6：SAI 審查 r3 的 RT-SAI3-M1、L1～L5；OD-16 的記錄與 PA-07 | Implemented and verified（SAI 審查 r4 核對了 OD-16／PA-07 的欄位、§16 與 COL-02 測試，96 分）[reported：sai-roothinks-r4] | §7 SAI 審查 r3 表 |
| Fix 7：審查 d 的 H1、M1～M3、L1～L3、L4（SRI）、L5、L6（測試）、L11、L12 | Implemented and verified（審查 e 在 Fix 7 之前的 `1ad02bd` 上重跑 6 個 Fix 7 測試都是行為失敗，T9 寫作與匯出、鍵盤篩選、登入保留輸入都走通；沒有逐項點名每一條；它新發現的 L2 是 H1 修正之外的「放進全文沒存」）[reported：roothinks-r3e §2、§3] | §7 審查 d 表 |
| Fix 7：SAI 審查 r4 的 RT-SAI4-L1～L6 | Implemented and verified（SAI 審查 r5 核對 ACCEPTANCE_CRITERIA 釘點、§17.1、§11 欄位與 README；它的 H1 是 12-14 改寫造成的新問題）[reported：sai-roothinks-r5] | §7 SAI 審查 r4 表 |
| Fix 8：審查 e 的 M1～M4、L1、L2、L4、L6、L8 | Implemented and verified（審查 f 在 Fix 8 的基底 `92b8ebf` 上重跑 3 個 Fix 8 測試檔都是行為失敗，T3 轉正被擋、註冊開關與帳號頁都走通；沒有逐項點名每一條）[reported：roothinks-r3f「G2/G7」列與 T3、F3] | §7 審查 e 表 |
| Fix 8：SAI 審查 r5 的 H1、M1、L1～L3；PA-08 | Implemented and verified（SAI 審查 r6 逐列核對 SHA 對照表 115／115、改寫與改名的紀錄屬實；它的 M1 是 PA-08 [verified] 句的新問題，Fix 9 修）[reported：sai-roothinks-r6] | §7 SAI 審查 r5 表 |
| Fix 9：審查 f 的 H1、M1、M2、L1～L3（各一部分）、L5 | Under evaluation（審查 g 評過整體、78 分，T3 手寫→未儲存→Ctrl+S→已儲存在真畫面走通，沒有回報 Fix 9 的修正有問題，但沒有逐項點名；證據見 EVIDENCE.md）[reported：roothinks-r3g §3] | §7 審查 f 表；EVIDENCE.md |
| Fix 9：SAI 審查 r6 的 M1、L1～L5、I1；OD-19 的記錄 | Under evaluation（SAI 稽核 r7 96、r8 97 評過整體，沒有逐項點名每一條；證據見 EVIDENCE.md）[reported：sai-roothinks-r7、r8] | §7 SAI 審查 r6 表；EVIDENCE.md |
| 證據檢查的調整：PAQ 離開提醒只在有未儲存時掛上；「儲存分類軸」改用 `addEventListener`；可讀性小修 | Under evaluation（等下一位審查者；Owner 決定是否繼續循環） | EVIDENCE.md §RT-R3F-H1、§EV-READ |
| 第 7 輪的發現（審查 g H1、M1～M3、L1～L12；SAI 稽核 r7 M1、L1 其餘、L2～L4；r8 M1、L1～L4） | Deferred（程式審查循環依 OD-16 暫停，等 Owner 決定是否繼續修；§8 第 19 項） | 專案外 `reviews/roothinks-r3g.md`、`sai-roothinks-r7.md`、`sai-roothinks-r8.md` |
| 網頁註冊與 `flask create-user` 的密碼最短長度提高到 15 字（沒有 MFA 時） | Proposed（OWASP Authentication Cheat Sheet；產品決定，§8 第 20 項） | EVIDENCE.md §RT-R3F-M2 |
| 上傳 PDF 的預設對應：同一篇已在文獻庫（已納入）時不再建立新的未篩候選（審查 f L1 第二部分） | Approved for implementation（是缺陷：篩選數字變多、同一篇出現兩次；OD-09）。理由：要先比對 DOI／標題決定預設對應，並加測試，不是一兩行 | 審查 f |
| 首頁提示待接受的協作邀請；接受後給去該研究的連結（審查 f L2 其餘） | Approved for implementation（U1「主要任務能完成」的可發現性；OD-09）。理由：首頁要多讀一個 API、接受後的導向要改兩個頁面，不是一兩行 | 審查 f |
| Literature／Manuscript 顯示研究名稱而不是只有代碼；Study 沒有已解析文獻時的空狀態指向找文獻步驟 4（審查 f L3 其餘） | Approved for implementation（U4「清楚的文字」；OD-09）。理由：兩個頁面要讀研究名稱、Study 空狀態要依文獻數分支，不是一兩行；和上面「目前研究：<代碼>」一列一起做 | 審查 f |
| 引用匯入支援 RIS／BibTeX（審查 f L4） | Proposed（不是現行驗收條件的缺口：錯誤訊息清楚、CSL JSON 可用）。理由：要加兩種格式的解析器與測試 | 審查 f；UX_BENCHMARK |
| 每人／每研究的 AI 用量額度（審查 e M3 的一部分） | Proposed（不是現行驗收條件的缺口：G11 把完整帳號系統排除在外；Fix 8 的註冊開關已擋住陌生人自己註冊來用共用模型）。理由：額度要先定規則（每人每天幾次、哪些功能算、管理者怎麼調、用完怎麼說），要 Owner 決定；量測可沿用既有的 LLM 用量帳本。重評條件：Owner 給出額度規則，或要開放給不認識的使用者 | 審查 e |
| 註冊完全不透露 Email 是否已註冊（Email 驗證信流程） | Proposed（審查 e M3 的剩餘部分；訊息已統一，但成功與失敗仍不同）。理由：要寄信的流程，屬 G11 排除的完整帳號系統 | 審查 e |
| 「全部用這條連線」：一鍵把所有 AI 功能指派到同一條模型連線（審查 e L7） | Proposed。理由：要先定和逐項指派、鎖定的關係 | 審查 e |
| 狀態前後不一致：Literature 步驟 3／4、投稿頁「已解析」與 Study「可閱讀」統一讀 `paper_parse_state`（審查 d L7） | Approved for implementation（是缺陷，不是新點子：同一份文件在不同畫面狀態不同，使用者無法判斷；審查 d L7；OD-09）。理由：三個畫面讀三種來源，不是一兩行 | 審查 d |
| 浮動「AI 找文獻」鈕不蓋住表格捲動區最後一列與提示（審查 d L10） | Approved for implementation（是缺陷：被蓋住的連結點不到；審查 d L10；OD-10）。理由：要改表格自己的捲動區與提示位置，不是一兩行 | 審查 d |
| 模型設定資料庫 `llm_match.db` 跟資料目錄設定走，不寫進 checkout（審查 d L6 第二部分） | Proposed（不是驗收條件的缺口；牽動部署與既有資料位置，要先定遷移方式） | 審查 d |
| 用詞整理：專案／研究構想、RPI Score、英文章節名、任務代碼（審查 d L9；「線路」已由 Fix 8 改） | Approved for implementation（未達成：ACCEPTANCE_CRITERIA U4「按鈕與標籤說明動作……不顯示內部代碼」；OD-09）。理由：跨多頁，要先定詞表 | 審查 d |
| 剩下的內部代碼與英文：「目前研究：<代碼>」、Manuscript 右側面板（「取消鎖定」已由 Fix 8 改成「切換研究」與「回到我的研究」）「已讀取伺服器版本／下載本機草稿／核對伺服器版本」（審查 b L3） | Approved for implementation（未達成：ACCEPTANCE_CRITERIA U4；OD-09） | 審查 b；Fix 5 沒做完 |
| 引用建議「採用」後插入正文（審查 b L8） | Proposed | 審查 b；UX_BENCHMARK 第 10 項 |
| 建立研究對話框是否允許 Esc 關閉（審查 b L9 的一部分；目前刻意關掉以免丟失已填內容） | Hypothesis（待審查者或 Owner 判斷） | 審查 b |
| F3 後端名稱驗證和前端一致 | Implemented and verified（審查 c 判 F3「建立表單」達成，空名稱與零寬字元名稱後端回 400）[reported：roothinks-r3c] | `a8eba27`、`b9858f5` |
| CSP 拿掉 `'unsafe-inline'`，改掉剩下的 inline onclick（審查 a H1 的一部分；審查 b L5；審查 d L4；審查 e L5；審查 f L6） | Approved for implementation（未完全達成：ACCEPTANCE_CRITERIA F7「無 XSS……有 CSP」，`'unsafe-inline'` 讓 CSP 擋不住行內 script；OD-10）。理由：約 99 個 inline handler，不是一兩行 | 審查 a、b、d；§6 |
| PAQ AI 生成與立方體可取消（審查 a L8、審查 b L7、審查 c L1、審查 d L8） | Approved for implementation（未達成：ACCEPTANCE_CRITERIA U5「長任務有進度與取消」；OD-09、OD-10）。理由：要把取消事件傳到 PAQ 的 LLM 呼叫、加停止按鈕與測試，不是一兩行 | 審查 a、b、c、d |
| 「匯出 Word」旁說明匯出的是全文版本，不是剛存的章節版本 | Implemented and verified（Fix 7 的 H1 修正：全文比章節舊時匯出前提醒；審查 e 與審查 f 走過 T7／T9 匯出，審查 f 的本機 e2e 含只用鍵盤的匯出）[reported：roothinks-r3e、roothinks-r3f T7] | 審查 c「觀察」；審查 d H1 |
| 「焦點可見」的自動測試；只用鍵盤走完其他主要任務的 e2e（F5；寫論文→匯出已由 Fix 7 補上） | Approved for implementation（未達成：ACCEPTANCE_CRITERIA F5「可用鍵盤完成主要任務……焦點可見」；OD-10） | 驗收矩陣逐條表 |
| 其他表單（成員、設定）的欄位旁錯誤，與登入、註冊的瀏覽器 e2e（F3；註冊的伺服器輸出已由 Fix 7 測） | Approved for implementation（未達成：ACCEPTANCE_CRITERIA F3「錯誤在欄位旁」；OD-10） | 驗收矩陣逐條表 |
| 補 e2e：AI 找文獻、真 PDF 解析、`/setup` 的取得模型與測試（真 Word 內容、轉正確認框取消已由 Fix 7 補上；`/setup` 重新載入後的 key 處理由 Fix 9 補上） | Proposed | UX_TASKS v1.3 |
| 對標第 8、10、11、13、16、17、18、20 項（未做）；第 1、3、4、5、9、12、15、19 項（部分） | Proposed | UX_BENCHMARK §2 |
| 註冊頁出錯保留輸入 | Implemented and verified（Fix 7 審查 d L1；審查 f F3 列：註冊密碼不一致時保留 Email、焦點到確認欄 `A03`）[reported：roothinks-r3f] | Fix 3 報告；審查 d |
| 為鍵盤焦點測試補先紅證據 | Proposed | Fix 3 報告 |
| 有樣式截圖的長期保存（或在 repo 記雜湊） | Proposed（待 Owner，C-03） | SAI 工作 |
| `test/integration_e2e/`（PA-04 寫入矩陣等）進 CI | Proposed | 本次 SAI 修正（§6） |
| 升級 `transformers` 到 5.25.0（GHSA-p9cj-vqc4-6qf6）；`pillow` 有修正版後升級（GHSA-rr9w-vmjp-9cg9）（2026-12-22 dependency-audit 新報告） | Approved for implementation（安全修補）。理由：雜湊 lock 要整組重建與驗證，torch 在這台機器下載不到；需要能下載的環境 | §6「依賴」；CI run 50989405259 |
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

只列報告或證據裡有的；沒有量測的欄位寫「無量測」，沒有事先寫假說的寫「無」（Fix 7，SAI 審查 r4 L4：不再用「—」，也不寫「不重評」）。

| 做法 | 測試版本與環境 | 原假說 | 評估條件 | 基準 | 結果 | 否決理由 | 剩下的不確定 | 何時值得重評 |
|---|---|---|---|---|---|---|---|---|
| WordNet 擴充謂詞詞表（I11） | `780e1e1`，WordNet 3.0（nltk_data），產品引擎 `advisory-rules-4` | 擴充謂詞能把棄權 130 降到 ≤115 | I11_PROTOCOL 先提交後量測；dev 300 案；四個硬閘門 | 凍結基線 `9deaa94`（130） | 130 → 130，dev 300 案逐案位元相同 | 未達預先固定的效果門檻；瓶頸是謂詞覆蓋與單謂詞紀律互相抵銷 | dev 已曝光；只試了詞表法 | 有真正的句法剖析或語意關係模型（Gate D）且有新預先登記 |
| 謂詞框架規則（I13 Gate A，VerbNet＋PropBank） | `5b02f3c`；協議 `87f7b39` | 框架規則能產生 ≥6 個正確的決定性判定 | 預先登記 G6／G7；dev 300 案；盲稽核抽 40 | 決定性 1／300 | 決定性 2／300；框架 2／2 錯 | 未過 G6（TP 2 < 6）與 G7 | 稽核者是實作者；dev 已曝光 | 依存剖析獲授權、新預先登記、sealed holdout |
| deep-translator 套件 | Cloud R1 `cfd488c`，Python 3.12 | （否決的是相依）有 advisory PYSEC-2022-252 | 差異測試 2,000＋23 案 | 原套件行為 | 自有客戶端 0 差異；pip-audit 1 → 0 | 安全 advisory 與兩個缺陷 | 線上 Google 沒實測（403） | 上游維護並解除 advisory，且有比自有客戶端更好的理由 |
| 引文比對用 NFKC | Study R2 `4fb65e9` | 無（設計決定或稽核發現，沒有事先寫假說） | 測試 B7–B10 | 無量測 | 無量測（設計決定） | 會改變科學記號（PA-02） | 無 | 有不改符號、可逆的正規化方法 |
| 雙語閱讀渲染行內數學 | R7 | 無（設計決定或稽核發現，沒有事先寫假說） | 無量測（沒有預先寫評估條件） | 無量測 | 無量測（設計決定） | 渲染會改文字，引文對不上伺服器錨點 | 無 | 有能保留文字位移對照的渲染方式 |
| 翻譯器失敗時換三個 task_id 重打（AUD-F4） | `b0e68bc`，假 provider | 無（設計決定或稽核發現，沒有事先寫假說） | 先紅測試 | 一次翻譯應送出 2 次 | 一次翻譯 6 次送出（應 2）；每段 4 次；失敗後 11 次逐塊呼叫 | 重試相乘、帳本失真 | 無 | 新的備援必須先通過單一請求鏈測試 |
| Gemini SDK 內建重試（AUD-F1） | `16fd3da`，gRPC 假 stub 永遠 503 | 無（設計決定或稽核發現，沒有事先寫假說） | max_retries=1、逾時 6 秒 | 帳本 2 列 | 實際送出 15 次，返回後 12 秒累計 22 次 | 隱藏重試、不落帳 | 只在假 stub 量 | 換 SDK（AUD-F9）時，新 SDK 的重試也要關掉並落帳 |
| 自動載入的 `docker-compose.override.yml`（開發模式）（AUD-F2） | `16fd3da` | 無（設計決定或稽核發現，沒有事先寫假說） | 讀 compose 與舊 HANDOFF（推測） | 無量測 | dev 模式會跳過金鑰檢查、關驗證 | 正式站可能跑在 dev 模式 | 看不到 VM 上的實際檔案 | 只在 Docker Compose 的 override 機制改變、或部署改用其他編排工具時（在那之前，開發設定只能用 `-f` 明確指定） |
| 超限訊號直接丟掉（AUD-F12） | `16fd3da` | 無（設計決定或稽核發現，沒有事先寫假說） | 讀程式 | 無量測 | 同片段第二個有效反例會遺失 | 改為延後並交回 | 無 | 有新的超限訊號處理設計（例如排隊或分批交回）並有「不遺失第二個有效反例」的測試時 |
| e2e 把 CDN 改導到本機 npm 副本 | WIP `be86275` | 讓被擋的 CDN 頁面在本機也能測 | 無量測（沒有預先寫評估條件） | 無量測 | 等於繞過被擋的主機 | 違反「不繞過被擋主機」；已移除並有測試防止回來（`6b2db1d`） | I11 曾在測試裡用本機副本加 SRI 核對，兩種做法的界線沒有寫成規則 | Owner 授權把資產隨產品一起提供（vendoring＋SRI）時 |
| 用 `str.replace("<head>")` 注入 JS 錯誤收集 | WIP `be86275` | 無（設計決定或稽核發現，沒有事先寫假說） | 在 WIP 伺服器實測 | 無量測 | "/" 與 "/submit" 沒裝上，只有 "/literature" 裝上 | 注入到 header 註解裡 | 無 | 只在要比較另一種注入方式（例如模板 include 或 response hook）且能證明每一頁都裝上時 |
| Immersive Translate、REA | 只讀公開來源，沒安裝 | 無（設計決定或稽核發現，沒有事先寫假說） | 2026-10-26 研究 | 無量測 | 無量測（只讀公開來源，沒有安裝試用） | Immersive 會把整份 PDF 上傳給第三方；REA 不安裝，也不逆向專有軟體 | 多數來源只讀到摘要 | 有不外傳文件的自架版本或授權改變時 |
| BabelDOC | 同上 | 無（設計決定或稽核發現，沒有事先寫假說） | 同上 | 無量測 | 無量測（只讀公開來源，沒有安裝試用） | **延後，不是否決**：AGPL-3.0，整合前要授權審查 | 同上 | Owner 處理授權問題時（OD-01） |

## 12. 重新評估被否決做法的條件

見 §11 最後一欄。共通規則：模型能力、硬體、科學知識、相依、價格或可用證據改變，可以成為重評理由；
但**沒有新的假說或改變的條件，不得重跑失敗的實驗**；歷史否決不代表技術永遠較差（Owner 治理規則第 5 點）。

## 13. 交接資訊




**接手順序**（Owner 治理規則第 6 點）：
1. 讀 [docs/SAI.md](docs/SAI.md)（§0 有效版本、§4 限制、§8 提議與 §8.1 PA 修訂紀錄）與它引用的規格；提議稿 [v1.2.0](docs/spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md) 只當提議讀。
2. 讀本檔。
3. 核對 repo、分支與 SHA：
   ```
   git remote -v                                               # 必須是 SpadesZ/roothinks-1.0.1（OD-13：不碰 LAVA-Cowork）
   git fetch origin commercial-grade-20261211
   git rev-parse --is-shallow-repository                       # false；否則 git fetch --unshallow，規格 SHA 才量得對（§1）
   git rev-parse origin/commercial-grade-20261211       # 分支最新 HEAD
   git log -1 --format=%h origin/commercial-grade-20261211 -- app test tests .github docs/SAI.md docs/spec docs/commercial-grade/ACCEPTANCE_CRITERIA.md   # 要等於 §2「最後一個改程式或 SAI 的 commit」
   gh api "repos/SpadesZ/roothinks-1.0.1/actions/runs?branch=commercial-grade-20261211&per_page=3"
   ```
   和本檔不同時，先回報差異，再用證據更正本檔。2026-12-14 以前寫下的 SHA（例如 `ae4b6a6`、`a0f0c32`）是歷史改寫前的，`git show` 找不到時查 [SHA 對照表](docs/commercial-grade/SHA_MAP_2026-12-14.md)。推送前檢查沒有 AI 署名：`git log origin/main..HEAD --format='%an %ae %cn %ce %B' | grep -iE 'co-authored|generated with|anthropic|claude'`（OD-17）。例外（PA-08，v1.2.0 修訂 6）：機器路徑，以及已推送的歷史 commit 訊息裡的 CI 分支萬用字元 `claude/**`（目前唯一一行是 `055ab1a`）不算，不為此改寫已推送的歷史；作者、提交者、Co-Authored-By、Generated with 的命中沒有例外。
4. 看 §8 待決的 Owner 決策與 §4 寫入權。
5. 看程式、測試與證據（下面）。
6. 確認下一個授權的工作（§5）。不要把對話摘要當成規格。

**對齊有效 SAI**：提議中（PA-06，SAI.md §8；全文在 v1.2.0 提議 §13 第 13 條與 §19.1；依據 OD-15 (c)）。Owner 核准啟用之前不生效；啟用後，每個做實作或審查的代理都照上面的接手順序讀有效 SAI 並對齊。

**怎麼跑測試**（Python 3.12；細節與環境變數見 [HANDOFF §3](docs/commercial-grade/HANDOFF.md)）：
```
PYTHONPATH=$PWD PYTHON_DOTENV_DISABLED=1 SOCKETIO_ASYNC_MODE=threading HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 EASYOCR_DOWNLOAD_ENABLED=0 \
  python -m pytest tests test/unit -q -p no:cacheprovider --tb=short
for f in test/js/*.cjs test/js/*.js; do node "$f" || echo "FAIL $f"; done
```
瀏覽器 e2e 在 `test/e2e/`（本機用 WebKitGTK＋`xvfb-run -a`；CI 用 Chrome 並設 `ROOTHINKS_REQUIRE_E2E=1`；本機連不到 CDN 時依 Bootstrap／Plotly 的檢查會說明原因並跳過）。
完整 CI 定義在 `.github/workflows/ci.yml`。app 的資料目錄要放在 clone 外面，否則 `data/` 守門測試會讓整次失敗。

**證據在哪裡**：
- CI 紀錄與 artifact：GitHub Actions（run id 見 §7）。
- 需求→測試函式：[docs/ACCEPTANCE_MATRIX.md](docs/ACCEPTANCE_MATRIX.md)「商用等級條件逐條對照到測試函式」；v1.1.x 的證據在同檔其他節與 `docs/engineering/`。
- 商用等級：`docs/commercial-grade/`（條件、報告、UX）；先紅後綠的失敗訊息在各 commit 訊息裡。
- 專案外（審查者與協調者的紀錄，不在 repo；路徑相對於 `/mnt/project-files/`）：`root-phases/`（reviews、規則檔、OWNER_DECISIONS）、`root-review/`（audit、產品藍圖、NOUS PTSC 文件、截圖）。
  有約束力的專案外來源與 sha256 在 v1.2.0 提議 §17.1。

**不能做的事**：見 SAI v1.2.0 提議 §13；最重要的是不合併、不推 `main`、不自行啟用提議、不降低條件、不用真實 provider、不碰 LAVA-Cowork 的 repo。

## 14. 最後核對時間

2026-12-22（UTC，證據檢查代理，CI 完成後）：最後一個改程式或 SAI 的 commit `ef498b8`（CI run 51054637944 五個 job 都是 success）[verified：git、gh api]；它之前是 `6954d6e`（CI run 50989405259 success）與只改文件的 `3824ad1`（CI run 50991387833 success [reported]）；有效條款檔最後改動 `900394e`；本機 `pytest tests test/unit` 2310 passed、50 skipped，`test/js` 25 個檔全過，`test/e2e` 89 passed（WebKitGTK），`take_screenshots.py --strict` 91 張、0 個失敗 [verified：本機執行]。
2026-12-22T06:33Z（UTC，Fix 9 修正代理）：最後一個改程式或 SAI 的 commit `6954d6e`（CI run 50989405259 五個 job 都是 success；dependency-audit 只報告，找到 2 個新的已知漏洞，§6）；`424e91e` 的 run 50505348254 五個 job 都是 success；有效條款檔最後改動 `900394e`；`main` 是 `9655546`，origin 沒有 `sai/*` 分支；本機 `pytest tests test/unit` 2310 passed、50 skipped，`test/e2e` 89 passed（WebKitGTK）[verified：git、gh api、本機執行]。
前幾版：2026-12-19T14:56Z（UTC，Fix 8 修正代理）：最後一個改程式或 SAI 的 commit `c6f3b77`（CI run 50500713991 五個 job 都是 success；SAI 文字最後改動 `b646166`，run 50497559082 success；中間只改本檔的 `b70f1ad` 的 run 50499709087 e2e 失敗、已修，見 §2）；`a512954` 的 run 50490279514 與 `92b8ebf` 的 run 50491436971 五個 job 都是 success；有效條款檔最後改動 `900394e`；`main` 是 `9655546`，origin 沒有 `sai/*` 分支 [verified：git、gh api]。
前幾版：2026-12-12T18:38Z（UTC，Fix 7 修正代理；SHA 是改寫前的）：最後一個改程式或 SAI 的 commit `ae4b6a6`，CI run 49010248870 五個 job 都是 success；SAI.md 與 v1.2.0 提議最後改動 `0d1c23a`；有效條款檔最後改動 `900394e`；`main` 是 `9655546`，origin 沒有 `sai/*` 分支 [verified：git、gh api]。
前幾版：2026-12-12T16:16Z（UTC，Fix 6 修正代理，HEAD `2b9832a`，CI run 48995337119 五個 job 都是 success；有效條款檔最後改動 `900394e`；`main` 是 `9655546`，origin 沒有 `sai/*` 分支）；2026-12-12T14:30Z（Fix 5 修正代理，HEAD `388badf`，CI run 48984877688 五個 job 都是 success）；2026-12-12（SAI 修正代理，HEAD `5efcb78`；SAI 審查 r2 指出它的核對時間早於提交時間，RT-SAI2-07）；2026-12-12T09:15Z（SAI agent，HEAD `a730263`）。
