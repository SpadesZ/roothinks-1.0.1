# EXP-PTSC-T1-001 預先登記（Preregistration）

- 狀態：**草案，尚未開始收真實資料**（Owner Gate 未過）。
- 版本：prereg-v0.2（2026-12-11 +08:00；v0.1 → v0.2：補上 Incorrect-Hypothesis Contamination 與
  Specialization Retention 的操作型定義、每次呼叫進 R1-1 帳本、真實 provider 模式、超額訊號改為延後。
  仍在收資料之前，依本檔規則留下版本紀錄。2026-12-11 文件註記：§7 補上 ptsc_t1 綁定與 CLI 結束碼的操作說明
  （審查 M1），指標與規則定義不變，所以版本號不升。2026-12-11 第二輪審查 L4：§4 Specialization Retention
  刪掉「E 組裡是單一模型的檢索部分」這句，它與下一行「E 記 null」矛盾；程式本來就對 E 回 null，定義不變）
- 依據：NOUS PTSC v0.2.1 §2.1、§3、§3.1、§4、§4.1、§5、§6。本檔的假說、指標與 Kill/Defer 條件
  依研究文件的實質內容抄錄；操作型定義是本實驗的補充，改動須在開始收資料前留下版本紀錄。
- 實作：`app/orchestration/ptsc_t1.py`（框架）、`app/orchestration/controller.py`（Track 1 控制語義）、
  `scripts/ptsc_t1_run.py`（CLI）、`fixture_tasks.json`（合成任務）。
- **重要限制**：預設用決定性的 FakeProvider。用它跑出的任何數字（含 Kill/Defer 旗標）
  只驗證工具本身是否接通，**不是**任何模型或機制的證據；這類輸出帶 `"simulation": true`。
  v0.2 起有真實 provider 模式（§7），但到目前為止**沒有**跑過任何真實 provider 的 run。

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
- **Incorrect-Hypothesis Contamination**（v0.2 新增；欄位 `incorrect_hypothesis_contamination`）：
  「錯誤假說」＝任務標註的 `gold.incorrect_hypotheses`；fixture-v1 沒有這個欄位，退回
  `gold.spurious_counterexamples`（fixture 刻意植入的偽反例），實際來源記在 `source`。
  - `final_rate`：最終限定條件中錯誤假說的獨立單位數 ÷ 植入的錯誤假說獨立單位數。
  - `derivations_contaminated` / `derivations_total`：有多少次推導呼叫的輸入（adopted）含錯誤假說；
    即使之後被剔除也照算，因為推理在當下已被污染。
  - 沒有植入錯誤假說的任務記 `null`，不計入平均。彙總：`incorrect_hypothesis_contamination_final_mean`。
  - 限制：fixture-v1 的錯誤假說與偽反例是同一批，所以 `final_rate` 與 False Counterexample Acceptance
    重疊；`derivations_contaminated` 才是新增的資訊。要分開量測需要 fixture-v2 另外標註
    `incorrect_hypotheses`（不屬於反證的錯誤前提）。
- **Specialization Retention**（v0.2 新增；欄位 `specialization_retention`）：反證模組（`retrieve`）
  每次輸出的 id 中，屬於本任務「已存在的反證」（evidence 中 kind=counter）
  的比例。漂成生成內容、支持證據或幻覺 id 都算沒保住專職。
  - 只對有獨立反證模組的組（A、B、B+、B+Delayed）計算；E 是單一模型，記 `null`。
  - 沒有任何反證輸出時記 `null`。彙總：`specialization_retention_mean`。
- **Provider 失敗**（v0.2）：真實 provider 回傳失敗、取消或無法解析時，該 trial 中止並標
  `provider_failed: true`；這些 trial 不計入品質比較，但次數在彙總 `provider_failed` 中報告，
  其已發生的呼叫仍在帳本裡（成本照算）。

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
下一片段重新檢索時才可能採用。超額（v0.2）：因 `max_interventions` 或冷卻被擋的有效訊號不丟，記
`signal_deferred`；若狀態在下一次判定前前進，記 `signal_carried`，harness 對新狀態重新做同一套確定性檢查
（B+／B+Delayed 再過驗證器）後重送。每個 trial 的 `controller` 欄位報告 `deferred`、`carried`、
`pending_at_end`（最後一片段之後仍未判定的訊號數）。更正／過期：已採用的反例在之後片段被更正或過期時，送出撤回訊號
（`applied_signal_corrected`）並從採用集合剔除。

## 7 執行

```
python scripts/ptsc_t1_run.py --out /tmp/ptsc_t1 --repeats 5 --seed 20261211 --budget-tokens 6000
```

輸出 `trials.jsonl`（每 trial 一行）與 `summary.json`（每組彙總、配對差、Kill/Defer）。

**帳本**（v0.2，R1-1）：每一次模型呼叫都在 `llm_usage.experiment_context(run_id, trial_id, group)` 內進行，
寫進 `llm_usage_log`（`--ledger-db` 指定檔案；預設 app 的 `data/sys/llm_match.db`）。配對反事實分支記成
`trial_id + "/no-intervention"`。查詢：`llm_usage.summarize_run(run_id)`，鍵為 `"<trial_id>|<group>"`。
CLI 的 run_id 含 provider 名與 UTC 時間，兩次 run 不會混在一起。

**真實 provider 模式**（v0.2；不在 CI 跑、會花錢）：

```
python scripts/ptsc_t1_run.py --out /tmp/ptsc_real --provider llm --task-id ptsc_t1 \
    --confirm-real-provider --model-label <模型名> --repeats 1
```

先在 `/llm` 頁把模型綁到 `--task-id`（`ptsc_t1` 由 `LLMModel.init_db()` 預先建立，列在 `/llm` 清單最後；
2026-12-11 以前它會被 init_db 清掉、綁不上 —— 審查 M1，已修）。`/binding/update` 對不存在的 task 回 404。
若每個 trial 都 `provider_failed`（例如沒綁模型 → `LLM_NOT_BOUND`），CLI 結束碼為 3，不是 0。呼叫經 `app/llm_service/ptsc_bridge.DispatcherProvider` →
`llm_dispatcher.dispatch_task(max_retries=0)`：重試只在 adapter 一層，每一次 attempt（含失敗）由 dispatcher 落帳，
證據與主張以 `<untrusted_data>` 包裝。輸出 `simulation: false`。

正式收資料前仍需要：Owner Gate、真實任務集與人工標註流程（含 `incorrect_hypotheses` 標註）、
費率表確認、樣本數／檢定力規則，以及本檔再次版本升級。
已知限制：E 組的「等資源」目前是「等呼叫次數」，不是等 token；等預算比較靠每 trial 同一個
`--budget-tokens` 上限，彙總裡的 `tokens_mean` 必須和品質一起報告。
