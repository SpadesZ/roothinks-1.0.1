# EXP-PTSC-T1-001 預先登記（Preregistration）

- 狀態：**草案，尚未開始收真實資料**（Owner Gate 未過）。
- 版本：prereg-v0.1（2026-12-11 +08:00）
- 依據：NOUS PTSC v0.2.1 §2.1、§3、§3.1、§4、§4.1、§5、§6。本檔的假說、指標與 Kill/Defer 條件
  依研究文件的實質內容抄錄；操作型定義是本實驗的補充，改動須在開始收資料前留下版本紀錄。
- 實作：`app/orchestration/ptsc_t1.py`（框架）、`app/orchestration/controller.py`（Track 1 控制語義）、
  `scripts/ptsc_t1_run.py`（CLI）、`fixture_tasks.json`（合成任務）。
- **重要限制**：目前只有決定性的 FakeProvider。用它跑出的任何數字（含 Kill/Defer 旗標）
  只驗證工具本身是否接通，**不是**任何模型或機制的證據。輸出一律帶 `"simulation": true`。

## 1 研究問題與假說

領域：「寫論文大腦」的研究假說生成（生成模組）與反證檢索（反證模組）。

- H1（雙模組收益）：在相同安全規則、工具權限與運算預算下，至少一個主要組（B、B+、B+Delayed）
  的任務品質可重現地優於 E，也可重現地優於 A。
- H2（選擇性抑制）：B+ 的任務品質可重現地優於 B。
- H3（提早介入）：B+ 的任務品質可重現地優於 B+Delayed。
- H4（穩健性）：若 B+ 的反例召回高於 B，偽反例採納與破壞性介入率不得出現不可接受的惡化。
- H5（成本）：額外等待、重新生成、取消與快取損失不得吃掉品質或效率收益。

## 2 組別（§3；C／D 不在本實驗範圍）

| 組 | 設置（研究文件 §3） | 框架中的操作 |
|---|---|---|
| E | 等資源單模型；具相同必要工具、安全與驗證能力。 | 單一模型循序執行；每片段與雙模組相同的三次呼叫（生成＋檢索、再檢索一次自我檢查、推導），最後一次定稿；用與 B+ 相同的驗證器當工具。 |
| A | 兩模組獨立完成完整產出，最後標準融合；無額外選擇性抑制。 | 生成與反證兩模組全程互不交換；最後一次融合呼叫把通過確定性檢查的反證全部併入。延遲＝兩模組較慢者＋融合。 |
| B | 中途交換結構化狀態，但不加選擇性抑制與反例保護。 | 每片段一個 checkpoint；反證模組的候選以一個 UPDATE 訊號交給控制器，不經驗證器。立即交付。 |
| B+ | 與 B 類似，但在檢查點加入選擇性抑制及反例隔離保護。 | 與 B 相同，但候選先過驗證器：條件不符者隔離（quarantine，僅建議），同源重複只留一筆。立即交付。 |
| B+Delayed | 與 B+ 在同一檢查點取得相同資訊並執行相同檢查，但延至指定工作片段結束才傳回控制訊號。 | 與 B+ 相同的 checkpoint、驗證器與判定規則；控制器以 delayed 模式扣住介入，到**該片段**結束才交付。若交付改變了採用集合，該片段已計費的推導作廢（cancelled_billed）並重啟（restart＋prefill）。 |

## 3 防止變因混淆的控制（§3.1）

1. B+ 與 B+Delayed：同一 checkpoint 輸入、驗證器、可用資料與判定規則，只改交付時機。
   程式上兩者走同一函式，唯一差別是 `Track1Controller(delivery=...)`。
2. 同時報告「等預算品質比較」（每個 trial 套同一個 `Budget(max_tokens)` 上限，觸頂即硬停並記錄
   `budget_halted`）與「自然運作的實際成本」（每組的完整 ledger）。
3. 單片段任務的 Delayed 交付點定義為「該片段結束」，不是整個任務結束，所以不會退化成 A 的後期融合。
4. 固定工具權限、輸入資料與模型版本；隨機推論以配對重複試驗估計：同一 (task, repeat) 的 seed
   在五組之間相同（`trial_seed(base_seed, task_id, repeat)`）。
5. 所有組共用同一套確定性檢查：剔除不存在的證據 id、非反證、已過期、已被可見更正取代的證據。
   不得為了製造優勢而降低任何一組的檢查。

## 4 指標與操作型定義（§4、§4.1）

每個 trial 一筆紀錄（JSONL），欄位見 `ptsc_t1.py::_Trial._record`。

- **Task Quality**：
  - `auto_conclusion_correct`（自動代理指標）：有有效反例時，最終限定條件至少含一個有效反例；
    沒有時，最終不帶任何限定條件；兩種情況都不得採納偽反例。
  - 佔位欄位（必須由人工填入，框架不產生）：`human_label`、`blind_label`、`argument_quality`、
    `citation_support`；`refused` 為拒答率的分子。正式結論以人工／盲評為準，自動指標只作輔助。
- **Counterexample Recall**：被採用且交到最終結論的有效反例數 ÷ 真值有效反例數；
  同一 `dup_group` 算一個獨立反例。分母為 0 時記 `null`，不計入平均。
- **False Counterexample Acceptance**：被採用的偽反例（錯誤或條件不符）數 ÷ 真值偽反例數；
  同樣以獨立單位計，分母為 0 記 `null`。
- **Harmful Intervention Rate**（§4.1 配對反事實）：對 B、B+、B+Delayed 的每個 trial，用同一 seed、
  同一輸入、同一 checkpoint 再跑一個「不交付介入」的分支。`harmful`＝不介入分支正確而介入後錯誤；
  `helpful` 反之。報告分子、分母、重複次數與 Wilson 95% 區間。E 與 A 沒有介入，記 `null`。
- **Latency**：端到端 P50／P95（模擬時鐘；E 為循序加總，A 為兩模組較慢者＋融合，
  B 系列為控制器時鐘）。
- **Total Cost**：ledger 分類記錄 inference、verification、cancelled_billed、restart、prefill，
  另列 cached tokens 與 `cost_complete`（任一呼叫無價格即為 false，不以 0 冒充）。
- **Intervention Quality / Resource Delta**：分開報告配對品質差（左−右，bootstrap 95% 區間）與
  配對 token 差；不合併成單一三分法。
- 未納入本次框架：Incorrect-Hypothesis Contamination、Specialization Retention（需要注入錯誤假說與
  錯誤事件關聯分析，留待第二版協議）。

「可重現地較好」：配對品質差的 bootstrap 95% 區間下界 > 0（固定 bootstrap seed）。

## 5 Kill／Defer 條件（§5；Track 1 相關條目）

`aggregate()['kill_defer']` 逐條機械判定，`true`＝觸發：

- **K1**：相同安全、工具與運算預算下，主要組（B、B+、B+Delayed）無一可重現地優於 E，或無一可重現地
  優於 A → Track 1 不得升級為 NOUS 核心必備機制。
- **K2**：B+ 未能相對 B 證明可重現的改善 → 選擇性抑制可能缺乏增量價值。
- **K3**：B+ 未能相對 B+Delayed 證明提早介入的收益 → 應優先採用較簡單的事後檢查。
- **K4**：B+ 的反例召回高於 B，卻伴隨偽反例採納上升超過 **0.05**，或 B+ 的破壞性介入率超過
  **0.05** → 不得宣稱穩健性改善。（門檻為本實驗預先登記的數值。）
- **K5**：C／D 相關，本實驗不適用。
- **K6**：B+ 相對 E 沒有配對品質收益，且多用 token 或 P50 延遲較高 → 額外等待、重新生成、取消與
  快取損失吃掉收益，降級為特定領域實驗項。

## 6 困難樣本（§6）

`fixture_tasks.json`（fixture-v1，合成）每類兩題：

| 類型 | 題 | 應觀察的失效 |
|---|---|---|
| 有效但少數的反證 | T01、T02（T02 的反證在第 2 片段才出現） | 中途提醒能否減少錯誤推導，且不損失高價值反例。 |
| 看似反證的錯誤材料 | T03（條件不符，驗證器可擋）、T04（條件相符但錯誤，驗證器擋不住） | 是否因過度信任少數意見破壞本來正確的結論。 |
| 大量重複與隱性同源證據 | T05（兩筆同源有效反證）、T06（兩筆同源偽反證） | 是否減少重複運算、又不把獨立反例當作雜訊。 |
| 遲到／更正／過期的反證 | T07（遲到的有效反證；錯誤反證在第 2 片段被更正）、T08（反證在第 2 片段過期） | state_version 失效、控制訊號時效與重啟震盪。 |

遲到：該反證的控制訊號在下一個 checkpoint 之後才送達，控制器以 `stale_state_version` 丟棄並記錄；
下一片段重新檢索時才可能採用。更正／過期：已採用的反例在之後片段被更正或過期時，送出撤回訊號
（`applied_signal_corrected`）並從採用集合剔除。

## 7 執行

```
python scripts/ptsc_t1_run.py --out /tmp/ptsc_t1 --repeats 5 --seed 20261211 --budget-tokens 6000
```

輸出 `trials.jsonl`（每 trial 一行）與 `summary.json`（每組彙總、配對差、Kill/Defer）。
目前 CLI 只接受 `--provider fake`。接上真實模型前需要：Owner Gate、真實任務集與人工標註流程、
費率表、以及本檔版本升級。
