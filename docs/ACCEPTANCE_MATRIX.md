# Roothinks SAI v1.1.x 驗收矩陣

日期：2026-10-26。入口與整體狀態見 [SAI 入口](SAI.md)。規格：[SAI v1.1.0](spec/roothinks_SAI_v1.1.0_2026-10-23.md)、[v1.1.1 修訂條款](spec/roothinks_SAI_v1.1.1_2026-10-24.md)及 [v1.1.2 科學完整性建議](spec/roothinks_SAI_v1.1.2_2026-10-24.md)。

此表為優化實作的驗收依據。Batch A/B 及段落主張 → 證據條件 → 版本師生審閱工程切片已實作；各列標明實際範圍。未執行的案例保留未驗證，不以完整回歸數量推定全需求通過。更新證據時記錄實作 SHA、環境、命令／操作、結果與限制。

## 商用等級條件逐條對照到測試函式（2026-12-12；SAI 審查 r1 RT-SAI-03）

條件原文在 [ACCEPTANCE_CRITERIA.md](commercial-grade/ACCEPTANCE_CRITERIA.md)；條件在 SAI 的狀態見 [v1.2.0 提議稿](spec/roothinks_SAI_v1.2.0-proposed_2026-12-12.md) §0.1、§16（**提議納入，在商用等級循環中依 Owner 決策運作**）。
本節只登記「哪個測試證明哪一條」，不重抄條件、不重抄測試數量（數量看 CI run 的 log，見 [PROJECT_STATE.md](../PROJECT_STATE.md) §7）。

- **測試**寫成 `檔案::函式`（unit 測試在 `test/unit/`，瀏覽器在 `test/e2e/`，JS 在 `test/js/`）。每個函式在 Fix 6 最後一個改程式的 commit（SHA 見 [PROJECT_STATE.md](../PROJECT_STATE.md) §2）上都存在
  （核對方式：`grep -n "def <函式>" <檔案>`；2026-12-12 SAI 修正代理逐一核對；Fix 6 修正代理補上 Fix 5、Fix 6 的測試，並用程式把本節全部 `檔案::函式` 再核對一次；Fix 7 修正代理補上 Fix 7 的測試並再核對一次；Fix 8 修正代理補上 Fix 8 的測試，函式都在 Fix 8 的 commit 上）。
- **CI job**：`unit`＝`pytest tests test/unit`；`sec`＝security-regressions（只跑 `test_env_flags.py`、`test_input_safety.py`）；`e2e`＝Chrome 瀏覽器（`ROOTHINKS_REQUIRE_E2E=1`）；`js`＝frontend-js（`test/js/` 全部）。
  `test/integration_e2e/` **不在 CI**。
- **先紅證據**：寫出加入該測試的 commit；那個 commit 的訊息記錄了在舊程式上失敗的訊息 [reported：commit 訊息]。標 [verified] 的是 2026-12-12 本次重跑過。
  **2026-12-14 歷史改寫（OD-17）**：這一欄 2026-12-14 以前寫的 SHA 是改寫前的，不在本分支上；同一份內容（tree 相同）的新 SHA 查 [SHA_MAP_2026-12-14.md](commercial-grade/SHA_MAP_2026-12-14.md)。commit 訊息裡的先紅紀錄在改寫時保留了。Fix 8 新加的 SHA 都在本分支上。
- **「無測試」**照實寫；那一條的達成只靠審查者看畫面或讀程式。

### 共通 G1–G11

| 條件 | 測試（檔案::函式） | CI job | 先紅證據 | 限制 |
|---|---|---|---|---|
| G1 只改工作分支 | 無測試（流程） | — | — | 證據是 git：`git merge-base --is-ancestor origin/commercial-grade-20261211 origin/main` 為否；`main` 仍是 `9655546` |
| G2 每個修正有回歸測試、先紅 | 無單一測試；逐條看下列各表的「先紅證據」欄 | — | 各 commit | 先紅只記在 commit 訊息，CI 不重跑舊版本 |
| G3 原有測試照樣通過、不變少 | `test_ci_workflow.py::test_unit_job_collects_whole_test_directories_without_exclusions` | unit | `9da7af3` | 「不變少」靠 CI log 的數字比對，沒有自動斷言 |
| G4 有 CI 且分支綠燈 | `test_ci_workflow.py::test_ci_has_a_required_browser_e2e_job`、`::test_ci_runs_every_js_unit_test` | unit | — | 綠燈本身是 GitHub 紀錄，不是測試 |
| G5 累積重審 | 同 G3（每次 CI 都跑全部 `tests`、`test/unit`、`test/e2e`、`test/js`） | 全部 | — | 同上 |
| G6 審查發現都修 | 無單一測試；各發現對到下列 R2-x | — | — | — |
| G7 先紅在凍結版本 `b0e68bc` 上（2026-12-14 歷史改寫後同一個 tree 是 `ba95f51`，見 [SHA 對照表](commercial-grade/SHA_MAP_2026-12-14.md)） | 無單一測試 | — | R2 各 commit 訊息 | r3a 審查者在 `a0f0c32` 重跑 3 個：`test_provider_503_ledger`、`test_csrf_redirect`、`test_paq_fresh_preview` 都是行為失敗 [reported：reviews/roothinks-r3a.md] |
| G8 部署入口安全 | `test_deploy_entries_safe.py::test_every_deploy_entry_is_classified`、`::test_plain_compose_up_loads_no_override_file`、`::test_plain_compose_up_is_production_with_login`、`::test_compose_combo_binds_loopback_or_enforces_login_under_hostile_env`、`::test_dev_overlay_is_loopback_only_whatever_host_bind_addr_says`、`::test_shell_launchers_bind_loopback`、`::test_python_fixture_entries_bind_loopback`、`::test_deploy_preflight_fails_on_auto_loaded_override`；`test_registration_switch.py::test_production_compose_defaults_to_invite_and_dev_overlay_to_open`（Fix 8：正式 compose 預設邀請制註冊）；第一個管理者（Fix 9，r3f M2）：`test_create_user_cli.py::test_create_first_admin_from_the_command_line`、`::test_create_regular_user_and_prompted_password`、`::test_bad_input_creates_nothing`、`::test_existing_email_is_refused_unless_promoting_to_admin`、`::test_password_is_never_a_command_line_argument` | unit | `b613055`；`cf82a85`；`27f45c8`（訊息有先紅紀錄） | `test_deploy_entries_safe.py::test_real_compose_config_matches_model` 需要 docker，CI 上沒有 docker 時略過；`flask create-user` 在容器裡的實際執行沒有測（單元測試用 Flask CLI runner，另在本機用 `FLASK_APP=main.py` 跑過一次） |
| G9 文件和程式一致 | 主要靠審查者核對；Fix 9（r3f M2）：`test_create_user_cli.py::test_docs_and_closed_page_tell_the_truth`（HANDOFF、README 寫怎麼建立第一個管理者；關閉註冊頁不叫人拿邀請碼） | unit | `27f45c8`（訊息有先紅紀錄） | 其他文件與程式的一致性沒有自動測試 |
| G10 CI 跑所有新測試＋pip-audit 報告 | `test_ci_workflow.py::test_unit_job_collects_whole_test_directories_without_exclusions`、`::test_ci_has_a_report_only_pip_audit_step_on_the_runtime_lock`、`::test_ci_runs_every_js_unit_test`、`::test_ci_has_a_required_browser_e2e_job`、`::test_e2e_job_keeps_evidence_and_does_not_reroute_the_cdn` | unit | `9da7af3` | pip-audit 只產報告，job 永遠綠；報告要人看（見 v1.2.0 提議稿 §11） |
| G11 範圍外清單 | 無測試（REPORT 明列） | — | — | — |

### Phase 0：R0-1、R0-2

| 條件 | 測試（檔案::函式） | CI job | 先紅證據 | 限制 |
|---|---|---|---|---|
| R0-1 網址 token 預設關，只能用環境變數打開 | `test_env_flags.py::test_query_token_disallowed_unless_explicitly_enabled`、`::test_query_token_opt_in_via_env`、`::test_create_app_and_request_guard_default_to_reject`；`test_url_credentials.py::test_query_token_is_rejected_by_default_and_only_opt_in_accepts`、`::test_query_token_switch_is_read_from_environment_and_covers_socket` | sec、unit | `3a61dfa` | — |
| R0-2 寫死的秘密 | `test_input_safety.py::test_placeholder_secrets_are_detected`、`::test_create_app_rejects_placeholder_secret_in_every_mode`、`::test_gcp_compose_has_no_secret_fallback`；`test_security_r0_flask.py::test_placeholder_secret_key_rejected_outside_development` | sec、unit | `5daf44e` | — |
| R0-2 正式環境 debug | `test_dev_mode_protections.py::test_main_entry_binds_loopback_by_default`、`::test_dev_mode_keeps_login_and_url_token_protections`；`test_deploy_entries_safe.py::test_images_do_not_default_to_dev_mode_or_open_auth` | unit | `b613055` | 正式 debug 模式在 R2-4 才完全關掉 [reported：roothinks-r2] |
| R0-2 上傳路徑拼接 | `test_manuscript_image_upload.py::TestMagicBytes::test_path_traversal_in_filename_cannot_escape`；`test_batch_c.py::TestSafePathEnforcement::test_section_traversal_cleaned`、`::test_routes_safe_component_traversal`、`::test_safe_join_under_blocks_traversal` | unit | 這些測試早於商用等級（R0-2 掃描時已存在） | R0-2 掃描另修了 open redirect、`shell=True`、docx zip bomb：`test_input_safety.py::test_safe_next_rejects_offsite_and_obfuscated_targets`、`::test_no_shell_true_in_app_package`、`::test_read_zip_member_limited_rejects_bomb`；`test_security_r0_flask.py::test_login_next_cannot_redirect_offsite` |

### Phase 1：R1-1～R1-7

| 條件 | 測試（檔案::函式） | CI job | 先紅證據 | 限制 |
|---|---|---|---|---|
| R1-1 每次 provider 呼叫都記帳（成功／失敗／逾時／取消，含回傳後取消；usage_unknown） | `test_llm_attempt_ledger.py::test_success_row_carries_outcome_latency_attempt_and_experiment_ids`、`::test_provider_error_without_usage_still_writes_usage_unknown_row`、`::test_exception_outcomes_are_recorded`、`::test_cancel_after_provider_returned_is_billed_as_cancelled_and_not_cached`、`::test_adapter_internal_retries_are_each_recorded`、`::test_summaries_do_not_count_usage_unknown_rows_as_free_successes`、`::test_v10_table_is_upgraded_additively` | unit | `4cc6365` | 隱藏重試的部分由 R2-1 補 |
| R1-2 `LlmBus.dispatch_task` 與 `dispatch_task` 把 cancel_event 傳到 adapter；取消後不重試、不寫 cache | `test_llm_attempt_ledger.py::test_legacy_bus_dispatch_task_threads_cancel_event_to_adapter`、`::test_legacy_bus_dispatch_task_stops_on_cancel_without_retry_or_cache`、`::test_cancel_after_provider_returned_is_billed_as_cancelled_and_not_cached`（直接走 `llm_dispatcher.dispatch_task`，2026-12-12 加斷言：adapter 收到同一個 cancel_event）、`::test_tutor_engine_passes_cancel_event_to_bus` | unit | `4cc6365` | 端對端（Study 停止傳到 provider）見 R2-5 |
| R1-3 只有一層重試（provider 被呼叫 ≤ adapter max_retries+1） | `test_llm_attempt_ledger.py::test_openrouter_transient_error_calls_provider_at_most_adapter_retries_plus_one`、`::test_openai_timeout_calls_provider_at_most_adapter_retries_plus_one`、`::test_google_grounding_shares_transient_budget_across_tool_variants`、`::test_openrouter_fatal_status_is_not_retried`、`::test_pre_provider_failures_still_use_caller_retries` | unit | `4cc6365` | — |
| R1-4 檢索文字包成不可信資料（Study 解讀／問答、Manuscript 寫作） | `test_untrusted_prompt_wrapping.py::test_wrap_untrusted_neutralizes_closing_and_opening_delimiters`、`::test_study_qa_prompt_wraps_paper_matrix_notes_and_chain_context`、`::test_study_anchored_explain_prompt_wraps_evidence_selection_and_translation`、`::test_study_comparison_prompt_wraps_both_papers`、`::test_manuscript_drafter_wraps_retrieved_context`、`::test_manuscript_figure_and_table_tasks_wrap_context_and_uploads` | unit | `55461be` | 全部建構點的清單由 R2-3 補 |
| R1-5 `app/orchestration/` Track 1 控制層 | `test_orchestration_track1.py::test_checkpoint_versions_are_monotonic_and_ids_unique`、`::test_signal_for_old_state_version_is_dropped_and_logged`、`::test_signals_only_produce_advisory_interventions`、`::test_high_confidence_early_abort_is_still_only_a_proposal`、`::test_default_max_one_intervention_per_segment`、`::test_cooldown_segments_blocks_restart_oscillation`、`::test_token_budget_hard_stop_is_sticky`、`::test_ledger_counts_cancelled_billed_restart_and_prefill_tokens`、`::test_orchestration_package_imports_no_web_or_network_modules` | unit | `8f607a7`（新模組，先紅是「模組不存在」，R1 時允許） | 控制層沒有接到產品流程（v1.2.0 §3） |
| R1-6 EXP-PTSC-T1-001 框架（五組、配對、固定 seed、假 provider、prereg） | `test_ptsc_t1_harness.py::test_all_five_groups_run_end_to_end_with_complete_records`、`::test_trials_are_paired_across_groups`、`::test_same_seed_is_reproducible_and_jsonl_is_byte_identical`、`::test_groups_see_identical_model_inputs_for_identical_requests`、`::test_pluggable_provider_interface_and_unknown_cost_is_not_zero`、`::test_kill_conditions_follow_preregistered_rules`、`::test_prereg_file_carries_hypotheses_metrics_and_kill_conditions` | unit | `7bed9f3`（新框架） | 只有假 provider；沒有真實結果（PROJECT_STATE §9） |
| R1-7 G1～G5 含 Phase 0 重跑 | 同 G3、G5；`sec` job 單獨重跑 Phase 0 的兩個檔 | sec、unit | — | — |

### Round 2：R2-1～R2-7

| 條件 | 測試（檔案::函式） | CI job | 先紅證據 | 限制 |
|---|---|---|---|---|
| R2-1 各 provider 路徑關 SDK 重試；503 時帳本筆數＝實際送出次數 | `test_provider_503_ledger.py::test_openai_503_sends_equal_ledger_rows`、`::test_openrouter_503_sends_equal_ledger_rows`、`::test_gemini_sdk_main_path_503_sends_equal_ledger_rows`、`::test_gemini_sdk_main_path_disables_sdk_retry_and_bounds_timeout`、`::test_gemini_cancellable_rest_503_sends_equal_ledger_rows`、`::test_gemini_grounding_503_sends_equal_ledger_rows`、`::test_other_adapter_without_attempt_reports_gets_one_row_per_client_call`、`::test_every_network_adapter_is_in_the_503_matrix` | unit | `f78809f`；r3a 在 `a0f0c32` 重跑為行為失敗（「provider sent 8 times, ledger 0 rows」）[reported：roothinks-r3a] | 只用假 SDK／假 HTTP；真 SDK 的重試行為沒有線上實測 |
| R2-2 翻譯器不疊加重試、fan-out 每次記帳；`/llm` 連線測試記帳 | `test_translator_single_request_chain.py::test_cloud_translation_503_is_one_request_chain_and_fully_ledgered`、`::test_translation_timeout_cancels_inflight_request_without_fallback`、`::test_segment_pipeline_sends_each_segment_to_cloud_at_most_once`、`::test_page_batch_cloud_failure_does_not_fan_out_per_block`；`test_llm_direct_calls_ledger.py::test_connection_test_route_ledgers_every_provider_send`、`::test_connection_test_route_ledgers_success_usage`、`::test_openrouter_generate_content_is_ledgered`、`::test_ledger_direct_call_inside_dispatcher_collector_does_not_double_count` | unit | `41a275a`、`c0d09ee` | — |
| R2-3 所有外部文字 prompt 建構點包裝；同形字中和；列舉測試 | `test_untrusted_prompt_inventory.py::test_every_prompt_construction_site_is_classified`、`::test_indirect_references_to_the_send_functions_are_registered`、`::test_classified_sites_have_their_guard`、`::test_scan_is_call_site_level_not_file_level`、`::test_litchat_prompts_wrap_search_results_and_history`、`::test_search_reasoning_prompt_wraps_search_results`、`::test_task_4cv_prompts_wrap_ocr_text_and_guide`、`::test_translator_prompts_wrap_paper_text`、`::test_flowb_reflow_and_repair_prompts_wrap_paper_content`、`::test_homoglyph_delimiters_cannot_close_the_block`；`test_untrusted_homoglyph_property.py::test_property_any_latinlike_substitution_cannot_close_the_block`、`::test_review_r2_l1_invisible_fillers_cannot_hide_the_closer` | unit | `5646d8a`、`ad07ace` | 沒有斜線的開頭標記只靠同形字表（PROJECT_STATE §10 Hypothesis） |
| R2-4 dev 模式不跳過正式保護；override 改名 | `test_dev_mode_protections.py::test_dev_mode_without_secret_key_refuses_to_start`、`::test_dev_mode_with_placeholder_secret_key_refuses_to_start`、`::test_dev_mode_without_fernet_key_refuses_to_start`、`::test_dev_mode_keeps_login_and_url_token_protections`、`::test_testing_flag_from_environment_does_not_exempt_keys`；`test_deploy_entries_safe.py::test_plain_compose_up_loads_no_override_file` | unit | `b613055` | — |
| R2-5 Study 取消傳到 provider，有端對端測試 | `test_study_cancel_e2e.py::test_tutor_chat_cancel_aborts_the_provider_request`、`::test_anchored_query_cancel_aborts_the_provider_request`、`::test_matrix_cancel_event_reaches_every_comparison_request`、`::test_matrix_total_timeout_cancels_in_flight_requests`、`::test_compare_route_cancel_returns_409_and_saves_nothing`、`::test_cancel_cannot_reach_another_users_or_projects_request`；瀏覽器：`test_e2e_flows.py::test_study_compare_stop_reaches_the_real_backend` | unit、e2e | `e39f0ed` | threading 模式；eventlet worker、多 worker 沒有實測（PROJECT_STATE §6） |
| R2-6 PTSC 每次呼叫入帳、真 provider 模式、兩個新指標、超限訊號延後 | `test_ptsc_ledger_and_deferral.py::test_cli_fake_run_ledgers_every_provider_call_with_experiment_columns`、`::test_dispatcher_provider_rows_equal_dispatches_without_double_counting`、`::test_provider_exception_is_ledgered_and_marks_trial_failed`、`::test_cli_real_provider_mode_requires_confirmation_and_is_ledgered`、`::test_records_carry_contamination_and_specialization_retention`、`::test_prereg_defines_the_two_metrics_and_real_provider_mode`、`::test_second_valid_signal_in_segment_is_deferred_not_dropped`、`::test_harness_resubmits_carried_signal_after_cooldown` | unit | `a4c2e7a` | 真 provider 模式不在 CI 跑（Owner Gate） |
| R2-7 CSRF 失敗不導外站 | `test_csrf_redirect.py::test_csrf_failure_never_redirects_offsite`、`::test_csrf_failure_returns_to_same_site_page`、`::test_csrf_failure_without_referer_goes_home` | unit | `cd01162`；r3a 在 `a0f0c32` 重跑：7 個導向 evil.example [reported：roothinks-r3a] | 同條的「51 個跳過測試的說明」「F9 寫進 REPORT」是文件，無測試 |

### Round 3：U1–U7（UX）

| 條件 | 測試（檔案::函式） | CI job | 先紅證據 | 限制 |
|---|---|---|---|---|
| U1 主要任務清單 | 無測試（文件 [UX_TASKS.md](commercial-grade/UX_TASKS.md) T1–T9） | — | — | — |
| U2 同類產品研究 | 無測試（文件 [UX_BENCHMARK.md](commercial-grade/UX_BENCHMARK.md)） | — | — | 要採用的 20 項做法 8 項未做、8 項部分 [reported：UX_BENCHMARK §2] |
| U3 真 app 截圖 | 無斷言；`test/e2e/take_screenshots.py` 在 e2e job 產生 artifact `roothinks-ux-screenshots`；`test_ci_workflow.py::test_ux_screenshot_failures_fail_the_e2e_job_but_still_upload`（Fix 8：截圖情境壞掉讓 e2e job 失敗） | e2e、unit | —；`cdcd81f`（訊息有先紅紀錄） | artifact 保存 30 天；長期存放待 Owner（C-03） |
| U4 清楚的文字、不顯示 stack trace／內部代碼／raw JSON | `test_e2e_pages.py::test_page_is_usable_at_both_widths`（固定 29 字清單＋`task_`／`ptsc_t1`）；`test_setup_task_labels.py::test_every_bound_task_has_a_user_facing_label`；`test_paq_cube_errors.py::test_cube_failure_is_explained_by_cause`；`test_own_project_fallback.py::test_unknown_project_is_not_found_and_claims_no_role`、`::test_existing_project_non_member_is_told_not_member`；`test_e2e_flows.py::test_study_compare_render_failure_is_not_called_a_network_error`；`test_e2e_manuscript.py::test_writing_task_draft_import_save_and_cite`（草稿卡不是 raw JSON、狀態列中文）；`test_project_name_server_validation.py::test_create_rejects_blank_name_like_the_form_does`（後端錯誤訊息中文）；Fix 5：`test_r3b_plain_words.py::test_user_messages_do_not_show_internal_ids_or_english_labels`、`::test_setup_cpu_and_parse_choices_are_in_plain_chinese`、`::test_login_page_does_not_offer_the_research_steps`；Fix 6：`test_e2e_states.py::test_study_notes_header_save_stays_on_one_line_and_hint_is_plain`（筆記欄提示不中英混雜）；沒設定模型（Fix 7，r3d M2）：`test_e2e_llm_not_bound.py::test_paq_generation_without_a_model_explains_and_gives_the_admin_the_setup_link`、`::test_manuscript_ai_chat_without_a_model_explains`、`::test_study_matrix_without_a_model_says_why_each_cell_failed`、`test_llm_not_configured_message.py::test_dispatcher_returns_a_readable_message_and_keeps_the_error_code`、`::test_study_comparison_cells_say_why_when_no_model_is_set`、`::test_paq_cube_failure_is_classified_as_not_configured_not_retry`、`test/js/test_rt_ui_llm_not_configured.cjs`；`test_workflow_manuscript_done.py`（全檔，Fix 8：「寫論文 · 完成」只在每章回報 100% 時出現）；`test_account_errors_and_words.py::test_unclear_words_are_gone`（Fix 8：「線路」「取消鎖定」等用詞）；Fix 9（r3f L2、L3）：`test/js/test_collaboration_words.cjs`（協作卡片的角色、事件、時間）、`test_ui_copy_user_words.py::test_new_study_header_and_study_badge_use_plain_words` | e2e、unit、js | `3365486`、`ac9aa41`、`45a022c`；`test_own_project_fallback` 在 `f55fc73` 上 5 failed [verified：2026-12-12 在 f55fc73 的 worktree 重跑]；`ccccdf8`、`bd91475`（訊息有先紅紀錄） | 只抓清單上的字；隱藏對話框、AI 回覆內容、管理頁不在檢查範圍（UX_TASKS 已寫明） |
| U5 loading／empty／error 狀態；長任務有進度與取消 | 空狀態：`test_e2e_pages.py::test_empty_dashboard_offers_next_step`、`test_submit_page_honest.py::test_submit_without_project_shows_an_empty_state_with_next_step`；進度與取消：`test_e2e_flows.py::test_study_compare_shows_progress_and_stop_keeps_old_table`、`::test_study_compare_stop_reaches_the_real_backend`、`::test_literature_processing_can_be_stopped`；錯誤：`test_paq_cube_errors.py::test_cube_failure_is_explained_by_cause`、`test_e2e_paq.py::test_cube_generation_and_model_format_error_message`、Fix 5：`test_literature_stop.py::test_parsing_engine_that_cannot_start_marks_the_paper_failed_not_stuck`；狀態誠實（Fix 6）：`test_paper_parse_state.py::test_parse_state_rules`、`::test_study_paper_list_tells_uploaded_from_running`、`::test_library_rows_carry_the_parse_state_of_their_pdf`、`test/js/test_paper_parse_state_ui.cjs`（剛上傳未解析不說「處理中」或「全文」）；上傳後清單更新（Fix 9，r3f L1）：`test/js/test_literature_upload_refreshes_file_list.cjs`；手寫分類軸的存檔狀態（Fix 9，r3f H1）：`test_e2e_paq_manual_save.py::test_typed_axes_have_a_plain_save_an_unsaved_state_and_a_leave_guard` | e2e、unit、js | `be86275` 起的 Round 3 commit；`ac9aa41`；`71dc0a8`；`8283c8f` | **PAQ AI 生成（10–30 秒）沒有取消**（r3a L8、r3c L1，未修）；翻譯只在篇與篇之間停；Literature 解析狀態在 e2e 是合成的；沒有「每個畫面」逐一檢查 loading 的測試 |
| U6 刪除／覆蓋／送出有確認或可復原 | `test_e2e_flows.py::test_paq_fresh_generation_previews_before_replacing`、`::test_confirm_dialog_is_keyboard_operable`、`::test_literature_fast_screening_with_keys_undo_and_batch`；`test_e2e_paq.py::test_promote_opens_the_formal_project_with_next_step`（含確認框）；`test_frontend_no_blocking_dialogs.py::test_no_native_blocking_dialogs_in_static_js`；覆蓋前確認與復原（Fix 7，r3d M1）：`test_e2e_manuscript.py::test_importing_an_ai_draft_never_silently_wipes_unsaved_section_text`；匯出前提醒全文過時（Fix 7，r3d H1）：`::test_export_warns_when_a_section_is_newer_than_the_full_text_and_can_merge_first`；轉正確認框按取消（Fix 7）：`test_e2e_flows.py::test_focus_returns_to_the_button_after_a_mouse_opened_dialog_is_cancelled`；`test_paq_promote_needs_axes.py`（全檔）、`test/js/test_paq_promote_missing.cjs`、`test_e2e_paq_promote_guard.py::test_empty_idea_promote_dialog_lists_what_is_missing_and_blocks`（Fix 8：分類軸不完整不能轉正，前後端都擋）；`test_e2e_manuscript.py::test_leaving_after_push_to_full_text_without_saving_it_asks_first`（Fix 8：放進全文後沒存就離開要先問）；PAQ 手寫分類軸（Fix 9，r3f H1）：`test_e2e_paq_manual_save.py::test_typed_axes_have_a_plain_save_an_unsaved_state_and_a_leave_guard`（「儲存分類軸」只存不跑模型、未儲存狀態、離開提醒）、`::test_promote_dialog_unsaved_line_leads_to_the_save_button_and_ctrl_s_saves`、`::test_ai_refine_button_really_asks_the_model_and_previews_before_saving`（AI 優化先預覽、採用前不改伺服器）；`test_paq_leave_guard_only_while_unsaved.cjs`（離開提醒只在有未儲存的修改時掛上，存好就拿掉；EVIDENCE.md §RT-R3F-H1） | e2e、unit、unit、js、e2e、js | `78162f8`；r3a 在 `a0f0c32` 重跑 `test_paq_fresh_preview` 為行為失敗 [reported：roothinks-r3a]；`abbb512`（匯出修正 `5fb7dc7`）、`3c78f52`（測試修正 `69565b3`）；`d006bd6`（訊息有先紅紀錄）；證據檢查 commit（2026-12-22，訊息有先紅紀錄） | 轉正確認框按「取消」只驗了焦點回到按鈕；沒有逐一檢查每個刪除動作；PAQ 離開提醒用可取消的 `beforeunload` 事件驗（瀏覽器真的跳出的對話框無法在 WebDriver 裡一致地驗） |
| U7 不用開終端機 | 無測試（文件 UX_TASKS「U7」） | — | — | — |

### Round 3：F1–F8（前端）

| 條件 | 測試（檔案::函式） | CI job | 先紅證據 | 限制 |
|---|---|---|---|---|
| F1 接真後端跑完主要任務 | `test_e2e_flows.py::test_paq_fresh_generation_previews_before_replacing`、`::test_literature_fast_screening_with_keys_undo_and_batch`、`::test_study_compare_from_the_sidebar_on_the_real_backend`、`::test_submit_page_points_to_the_real_export`；`test_e2e_paq.py::test_cube_generation_and_model_format_error_message`、`::test_promote_opens_the_formal_project_with_next_step`；`test_e2e_manuscript.py::test_writing_task_draft_import_save_and_cite`；真 Word 內容（Fix 7）：`::test_keyboard_only_write_save_push_export_puts_the_new_text_in_the_docx` | e2e | `70c5fe5`、`ac9aa41`；Fix 7 的 commit | 假 LLM；沒有 e2e：AI 找文獻、真 PDF 上傳解析、`/setup` 新增連線流程（UX_TASKS） |
| F2 主要流程有瀏覽器 e2e＋JS 單元測試，CI 跑 | `test_ci_workflow.py::test_ci_has_a_required_browser_e2e_job`、`::test_ci_runs_every_js_unit_test`；`test/e2e/` 與 `test/js/` 全部 | unit、e2e、js | — | 同 F1 的缺口 |
| F3 前端與後端都驗證；錯誤在欄位旁 | 前端：`test_e2e_flows.py::test_create_form_error_is_next_to_the_field_and_focused`；後端：`test_project_name_server_validation.py::test_create_rejects_blank_name_like_the_form_does`、`::test_update_rejects_blank_name_and_keeps_the_old_one`、`::test_create_keeps_the_trimmed_name`；引用匯入欄位錯誤（Fix 5）：`test_e2e_states.py::test_citation_import_error_is_plain_and_next_to_the_field`；Enter 送出（Fix 6）：`test_e2e_flows.py::test_enter_in_the_project_name_creates_the_project`；註冊（Fix 7，r3d L1）：`test_auth_form_keeps_input.py::test_register_mismatch_keeps_the_email_and_puts_the_error_beside_confirm`、`::test_register_bad_email_marks_the_email_field`；登入保留 next（Fix 7，r3d L12）：`::test_failed_login_keeps_the_whole_next_url_and_success_goes_there`；後端：`test_paq_promote_needs_axes.py::test_empty_idea_cannot_be_promoted_and_stays_editable`；欄位旁：`test_account_errors_and_words.py::test_account_error_is_beside_the_field`（Fix 8） | e2e、unit | 前端 `1b6bfb5`；`3afb601`；`8283c8f`；後端 `a8eba27`（2026-12-12，在 `ff2a0bf` 上 7 failed：「   」建立成功 201、編輯成空白 200）[verified]；`abbb512`、`bd91475`（訊息有先紅紀錄） | 欄位旁錯誤的瀏覽器 e2e 只有「建立研究構想」與引用匯入；註冊頁是伺服器輸出的單元測試（不是瀏覽器）；成員、設定頁的表單沒有欄位旁錯誤的測試 |
| F4 1280／390 不破版、不橫向捲動 | `test_e2e_pages.py::test_page_is_usable_at_both_widths`（8 頁 × 2 寬）、`::test_key_controls_are_reachable_at_phone_width`（8 頁，在畫面內、沒被裁、沒被蓋住）；`test_e2e_flows.py::test_study_compare_at_phone_width`；不被蓋住、不被裁（Fix 5、Fix 6）：`test_e2e_states.py::test_literature_library_titles_are_readable_at_phone_width`、`::test_study_empty_hint_is_not_cut_off_when_the_paper_sidebar_is_open`、`::test_floating_ai_search_button_is_icon_only_at_phone_width`、`::test_literature_notices_do_not_cover_the_current_study_or_the_ai_button`（提示不蓋住「目前研究」與浮動鈕，1280／390）；Literature 步驟 4 手機寬度（Fix 7，r3d M3）：`::test_literature_step4_fits_a_phone_width`；`test_e2e_states.py::test_study_toolbar_is_readable_at_phone_width`、`::test_dashboard_tabs_stay_on_one_row_at_phone_width`（Fix 8） | e2e | `90a6b20`（在 `f55fc73` 上紅 [reported：commit 訊息]）；`3afb601`；`8283c8f`；Fix 6 L4 的 commit（先紅寫在該 commit 訊息）；`a0a0d2e`（訊息有先紅紀錄） | 本機 WebKitGTK 最窄 447 px，用 CSS 模擬 390；CI Chrome 是真的 390×844 |
| F5 鍵盤、label、焦點可見、對比；axe 無 critical／serious | axe（含 label、對比規則）：`test_e2e_pages.py::test_page_is_usable_at_both_widths`；鍵盤：`test_e2e_flows.py::test_confirm_dialog_is_keyboard_operable`、`::test_literature_fast_screening_with_keys_undo_and_batch`、`test_e2e_pages.py::test_skip_link_is_the_first_tab_stop`；名稱：`test_e2e_flows.py::test_study_toast_close_button_has_a_name`；載入後狀態的 axe（Fix 5、Fix 6）：`test_e2e_states.py::test_loaded_states_have_no_serious_accessibility_issues`（含真的點開的 Study 文獻選取側欄 study-sidebar-papers-picked、study-sidebar-matrix-compared）、`::test_study_paper_sidebar_at_phone_width_has_no_serious_accessibility_issues`；按鈕大小：`::test_paq_panel_header_buttons_are_at_least_24px`、`::test_floating_ai_search_button_is_icon_only_at_phone_width`；只用鍵盤寫→存→放進全文→匯出（Fix 7，r3d H1；含不困住 Tab）：`test_e2e_manuscript.py::test_keyboard_only_write_save_push_export_puts_the_new_text_in_the_docx`；焦點歸還（Fix 7，r3d L3）：`test_e2e_flows.py::test_focus_returns_to_the_button_after_a_mouse_opened_dialog_is_cancelled`、`::test_focus_lands_on_the_step_4_title_after_a_paper_is_deleted` | e2e | `1b6bfb5`、`ff2a0bf`、`3afb601`、`388badf`、`8283c8f` | **「焦點可見」無測試**（axe 不檢查焦點樣式）；只用鍵盤的 e2e 只有寫論文→匯出這一條任務 |
| F6 主要流程無 console error | `test_e2e_pages.py::test_page_is_usable_at_both_widths`（`B.js_errors` 收集 window.onerror／console.error／unhandledrejection） | e2e | `be86275` | 只檢查頁面載入後；流程中的錯誤只在有收集的 e2e 裡（各 e2e 結尾未逐一斷言） |
| F7 無 XSS、無密鑰、token 不在 JS 可讀處、有 CSP | XSS：`test_e2e_manuscript.py::test_drafter_chat_is_text_live_after_reload_and_for_another_member`、`::test_stored_section_and_paper_html_is_not_executed`、`test_manuscript_chat_escaping.cjs`、`test_e2e_pages.py::test_literature_titles_are_not_executed`、`::test_study_page_does_not_execute_file_names`；cookie：`test_e2e_pages.py::test_session_cookie_is_not_readable_from_js`；CSP：`test_csp_connect_src.py::test_connect_src_is_not_any_https_host`、`::test_odd_host_header_is_not_copied_into_the_policy`；CDN 資源都有 SRI（Fix 7，r3d L4）：`test_cdn_sri.py::test_every_cdn_script_and_stylesheet_has_sri`；主機資訊只給系統管理者（Fix 7，r3d L5）：`test_security_r0_flask.py::test_system_profile_is_for_system_admins_only`；`test_registration_switch.py`（全檔，Fix 8：註冊開關、註冊訊息不透露 Email 是否已註冊）；遮罩過的 API key 不會被存回或送去 provider（Fix 9，r3f M1）：`test_setup_masked_key.py::test_masked_key_sent_back_by_the_setup_page_keeps_the_stored_key`、`::test_empty_key_keeps_the_stored_key_and_a_new_key_replaces_it`、`::test_connection_test_and_fetch_models_use_the_stored_key_not_the_mask`、`::test_masked_or_empty_key_without_a_connection_is_refused`、`::test_setup_page_never_puts_the_key_into_the_input_and_sends_only_a_typed_key`、`test_e2e_setup_key.py::test_setup_never_puts_the_key_in_the_input_and_never_sends_the_mask_back` | e2e、js、unit | `0b5abea`（訊息有先紅紀錄）；`8944da9`（`test_manuscript_chat_escaping.cjs` 在 `f55fc73` 的程式上紅：「使用者訊息泡泡：不可信文字被寫進 innerHTML」[verified：2026-12-12，舊 worktree 只補上新的 `safe_html.js` 輔助檔]）、`70c5fe5`、`7a840c1`；`cf82a85`（訊息有先紅紀錄）；`test_paq_save_button_no_inline_handler.py`（Fix 9 的「儲存分類軸」不用 inline `onclick`，EVIDENCE.md §RT-R3F-H1；證據檢查 commit，訊息有先紅紀錄） | **CSP 的 `script-src` 仍有 `'unsafe-inline'`，模板還有 100 個 inline `onclick`（2026-12-22 證據檢查 commit 量的；`92b8ebf` 99、`6954d6e` 101，SAI 稽核 r7 L1）**（`grep -rn 'onclick=' app/templates \| wc -l`）；沒有測試擋 `'unsafe-inline'`；Google Drive 的兩個載入程式（`apis.google.com/js/api.js`、`accounts.google.com/gsi/client`）沒有版本，無法加 SRI（`test_cdn_sri.py` 明列例外）；「HTML 與 bundle 沒有密鑰」無專門測試 |
| F8 視覺一致 | `test_e2e_pages.py::test_navbar_is_one_line_at_desktop_width`；`test_e2e_states.py::test_paq_header_labels_do_not_overlap_their_values`、`::test_study_notes_header_save_stays_on_one_line_and_hint_is_plain` | e2e | `1b6bfb5`、`b9858f5`、`8283c8f` | 其餘只靠審查者看截圖 |
| Round 2／Round 3 評分與通過門檻（OD-16 起：連續兩位不同的全新審查者各自 >95 且無 Critical／High） | 無測試（審查程序，由獨立審查者打分） | — | — | 門檻原文在 ACCEPTANCE_CRITERIA 兩處「通過」；SAI 的登錄是 v1.2.0 提議 PA-07（§19.2）。分數記在 PROJECT_STATE.md §7 |

## Study 共研 R1／R2（2026-10-26）：證據錨點、研究者接受的筆記、審閱範圍、證據語意、所有權

R1 分支 `codex/study-coresearch-20261026`（`1e06c9f`）；R2 分支 `codex/study-coresearch-r2-20261026`（從 `1e06c9f` 開出，最終 SHA 見 [R2 交付](engineering/STUDY_R2_DELIVERY_2026-10-26.md)）。
皆為隔離分支，**未 merge、未部署**。PA-01／PA-02／PA-03 為 [SAI 入口 §8](SAI.md) 的提議修訂，待 Owner 核准。

| 需求 | 已實作／實際驗證 | 未完成／限制 |
|---|---|---|
| RES-05、COC-01（Study 決策與來源） | R1：伺服器驗證錨點（內容 SHA-256、頁、段落、原文／譯文側）；解釋／批判結構化回答；原文找不到的模型引文被排除；AI 草稿須研究者明確接受；瀏覽器 29／29 | 真模型回答品質 **NOT MEASURED**；Reflow／圖表公式錨點不完整 |
| COL-01（可見範圍，PA-01） | R2：教授邀請的 viewer 在 Study 只讀論文與已請求審閱的證據筆記；自由筆記、對話、矩陣 403；導師 API 不再回傳私人筆記與對話；團隊 viewer 不變；撤銷、跨專案、外人拒絕（`test_study_r2.py` B1–B6、探針前後） | Literature／PAQ 模組中教授的讀取範圍未審查 |
| SCI-ADV §2（PA-02） | R2：`quote_match` 與 `claim_support` 分開、無 `verified` 用詞、不用 NFKC、字界檢查、太短引文不歸屬、同段多處不默選第一處（B7–B10） | 支持判斷只記錄研究者判斷，系統不做語意判定 |
| COL-03（PA-03） | R2：只有作者直接改寫與請求審閱；成員建議只追加，作者接受（需 `base_rev`）或不採用；修訂紀錄保留被取代內容（B11–B12） | 專案共用的自由筆記仍可被任何 editor 改（既有行為） |
| REL-03 | 證據筆記沿用 `_rev` CAS 與 `.history`；`mutate_versioned_json` 在同一把鎖內計算 | 多主機未驗 |
| 研究者自主 | 無教授、無已驗證證據、全文讀不到時仍可存與匯出 Markdown | — |
| 真模型評估 | 協議、30 段合成資料（`e4ef1759…`）、6 個機器門檻、人類評分表、成本估計已登記；只跑乾跑與標明的模擬 | **BLOCKED**：無產品模型憑證 |

## Cloud primary R1（2026-10-26）：3.12 開發基線、deep-translator 關閉、測試隔離、科學天花板

分支 `codex/py312-cloud-primary-20261026`，起點整合分支 `29e87c6`。見 [交付](engineering/CLOUD_PRIMARY_R1_DELIVERY_2026-10-26.md)、
[機器證據](engineering/CLOUD_PRIMARY_R1_EVIDENCE_2026-10-26.json)、[接手](engineering/CLOUD_PRIMARY_HANDOFF.md)。科學引擎未改（`4c2034bf…`）。

| 項目 | 已實作／實際驗證 | 未完成／限制 |
|---|---|---|
| 3.12 開發基線 | 雲端主機以整合鎖定檔重建 venv：1,506／50／0／0，與本機完整映像相同 | 雲端無 torch（PyTorch index 403）；未重建 Docker |
| PYSEC-2022-252 | 官方資料只列已下架 1.8.5；仍以自有客戶端取代並修兩個缺陷；差異測試 2,000＋23 案呼叫端 0 差異；pip-audit 1 → 0；鎖定檔 113 → 110 | 線上 Google 未實測（403） |
| P1 批次空譯文 | 舊行為重現 `['好句子。', '', 'None']`；現在落到逐段補救並標 `[未翻譯]` | — |
| P1 測試寫入 repo data/ | 23 項外漏找出來源並修正；根目錄 conftest 守門（有變動即整次失敗）；Flow B 除錯路徑改跟 `DATA_ROOT` | 守門刻意不提供略過 |
| 整合分支審查 | 產品變更無缺陷；Mermaid SRI 獨立核對；Node 12／12；真瀏覽器 4／4，不服務 plotly 時外部失敗 3 → 0 | Google 真 OAuth 未驗 |
| 科學天花板（預先登記） | 188 個 gold 有結論主張：結構可救 149、沒檢索到 28、閘門擋下 10、已正確 1；依規則 Gate D 值得做 | 已曝光 dev；H1 為樂觀上限（事後嚴格 134） |
| Gate D | 協議草案；spaCy 模型 GitHub release 現可取得（不需擴大網路） | **待 Owner 核准新模型與相依** |

## I13 歷史：Gate A 負結果、Gate C 相依補宣告、Python 3.10 上傳缺陷修正

起點 `29aefb0`；實作凍結 `5b02f3c`；分支 `codex/sai-i13-gate-a-and-deps`。
見 [交付與自我稽核](engineering/SAI_I13_DELIVERY_2026-10-25.md)、
[機器證據](engineering/SAI_I13_EVIDENCE_2026-10-25.json)、
[Gate A 結果](engineering/SAI_I13_GATE_A_RESULT_2026-10-25.json)。
**產品引擎未改動**（`advisory-rules-4`，hash `4c2034bf…` 不變）。

| 項目 | 已實作／實際驗證 | 未完成／限制 |
|---|---|---|
| 最終工程基線 | `5b02f3c` 主機（Python 3.13）完整回歸 **1,473 通過／50 略過／0 失敗**（1,523 項）；Python 3.10.22 完整回歸 **1,454 通過／51 略過／0 失敗／8 錯誤**（修正前 9 失敗） | 3.10 的收集錯誤與 setup 錯誤全是環境限制（缺 libxcb、無 git）；非全面安全認證 |
| **Gate A（預先登記）** | 協議 `87f7b39` 先於量測提交。C1（VerbNet）與 C2（+PropBank）結果相同：決定性 **2／300**（基線 1／300）、精確度 2/2、退步 0、跨極性 0、SUPPORT 召回 2/124、CONTRADICT 召回 0/64、棄權 298/300 | **未通過 G6（TP 2 < 6）與 G7（決定性 frame 2/2 錯誤）**，不進 Gate B。新增的 id 589 來自假 frame（*aged* 被當動詞）。保留為負結果。稽核者是實作者；dev 已曝光 |
| G7 盲稽核 | 抽樣 40：C1 正確 15／跨子句 3／角色錯 22；C2 15／2／23。否定範圍錯誤 C1 3/40、C2 2/40 | 操作化規則在稽核中寫下（已揭露）；同詞根 *block* 案例的 strict xfail 是事後標的 |
| **Gate C** | `6b10247` 補宣告 httpx／sqlalchemy／werkzeug／python-socketio。3.10 解析 143 → 143、**版本零差異**；`python:3.10-slim` 全新安裝與 `pip check` 通過 | 生產 Dockerfile 卡在 apt（代理對 deb.debian.org 明文 HTTP 回 405）；驗證映像跳過 apt，torch 用 PyPI 同版號 |
| **重大缺陷（確認並修正）** | `5b02f3c`：`hashlib.file_digest`（3.11 才有）讓 Python 3.10 下**每次上傳 PDF 都回 503**、恢復也失敗。改為分塊 sha256，新增先失敗後通過的測試，3.13 與 3.10 都通過。3.10 編譯 155 檔語法錯誤 0，3.11+ API 掃描只有這兩處 | 由 `dd456aa` 引入，I08～I12 等舊 SAI 分支都含有它，**不在 main**。舊分支未改（保留邊界） |
| Gate B（延後） | 只做授權核對：本機 zip 與 NLTK 索引 md5 全部相符。tagger JSON 版 MIT；WordNet 3.0 須附聲明；treebank 只限非商業 | 未整合、未打包 PropBank、未擴網路。VerbNet 上游條款不可達、無法核實；tagger 訓練資料來源無法核實；pickle 版 tagger 不可用 |
| 既有風險（未修） | 已記錄 | opencv-python 4.14 與 opencv-python-headless 5.0 寫入同一個 `cv2/`；`python:3.10-slim` 浮動標籤；torch 生產 pin 在 Dockerfile |

**科學能力四輪未變**：產品 SUPPORT TP 1、CONTRADICT TP 0、UNKNOWN 299。
真人專家評估仍待定，真 holdout 未開封，真專家 0 人。
未擴大網路權限、未整合語意引擎、未放寬門檻、未虛構專家、未部署、未 merge main、未碰 LAVA-Cowork。

## I12 歷史：瀏覽器範圍擴大、語意資源可行性評估、I11 記錄更正

起點 `16f1be3`；實作凍結 `567e630`；分支 `codex/sai-i12-browser-and-semantic-probe`。
見 [交付與自我稽核](engineering/SAI_I12_DELIVERY_2026-10-25.md)、
[機器證據](engineering/SAI_I12_EVIDENCE_2026-10-25.json)。
**本輪未改動產品引擎**（`advisory-rules-4`，hash `4c2034bf…` 不變），I10／I11 基線完整。

| 項目 | 已實作／實際驗證 | 未完成／限制 |
|---|---|---|
| 最終工程基線 | `567e630` 完整回歸 **1,470 通過／16 略過／0 失敗**，1,486 項、187.50 秒；與 I11 相同（未改產品程式） | 非全面安全認證 |
| **瀏覽器範圍擴大** | 四次執行全部 passed。新增 `sai_assets_browser.cjs`：Split.js 實測被程式消費並產生 **2 個 gutter**、KaTeX 實測 `window.katex.render` 產生 `.katex` 節點、study 頁面無教授無證據可用、已授權網域零失敗。I11 的 12 項檢查重跑仍全通過 | 未驗證 CDN 實際出網與 TLS 鏈；Google Drive OAuth 依 Owner 決策未執行；**產品本身仍會無聲降級**（`typeof Split !== 'undefined'` 失敗時無提示），未自行修改 |
| plotly（Owner 條件授權） | 從 npm 取得 `plotly.js-dist-min@2.27.0`，樣板 SRI **相符** → 與 `cdn.plot.ly` 服務的檔案位元相同。**對該網域沒有發出任何連線**；兩種設定（服務／不服務）都跑並保留結果 | `cdn.plot.ly` 網域本身仍未授權，邊界未擴大 |
| **I11 記錄更正** | 實測更正兩處錯誤：plotly 其實**兩條流程都請求且失敗**（科學 5 次、自主性 16 次）；`accounts.google.com/gsi/client` 是第四個外部網域且**可達並載入成功**。根因是 I11 只記錄被導流的請求 | I12 包裝已改為記錄全部外部請求、失敗與 console 錯誤 |
| 語意資源可行性（Owner 選項 A） | 可執行探測：HuggingFace 與 github.com **不可達**；spaCy 模型 soft-404、stanza 模型只在 HuggingFace → 皆**不可得**。可得者為 NLTK 語料與 npm wink-nlp／compromise。謂詞詞表 48 → **4,744**，來源句零謂詞 **68.9% → 1.2%** | **未整合**。Python 路徑只有 **39.0%** 子句單一謂詞、**44.4%** 仍多謂詞（JS wink 為 48.1%／13.7%）→ **效果對實作細節高度敏感**。案 674／249 所有候選皆未解。無依存剖析、無 NLI |
| 授權與成本（新發現） | WordNet 3.0 Princeton 可商用；wink／compromise MIT | **VerbNet 2.1 與 PropBank I 在 NLTK 包內沒有 LICENSE 檔**，PropBank 是 WSJ（LDC 付費授權）上的標註 → **產品使用前必須法務審查**。最小資料集 **81 MB** 為新的資料相依；FrameNet 847 MB 排除 |
| P0 缺陷調查 | **確認 0 個**，照實回報。`httpx`／`sqlalchemy`／`werkzeug`／`socketio` 為未宣告的直接相依，但皆由已宣告套件傳遞保證 | 前向風險：`openai` 最新版 3.37.0 已改依賴 `httpx2`；放寬 `openai<2.0` 的 pin 會打斷 `import httpx`。未自行修改 requirements（會動 Docker build） |

**科學能力三輪未變**：SUPPORT TP 1、CONTRADICT TP 0、UNKNOWN 299。本輪未整合任何語意方案。
真人專家評估依 Owner 決策延後，真 holdout 未開封，真專家 0 人。
未擴大網路權限、未放寬科學判定門檻、未虛構專家、未部署、未 merge main、未碰 LAVA-Cowork。

## I11 歷史：真瀏覽器驗證完成、語意實驗量測後不採用

起點 `9deaa94`；實作凍結 `780e1e1`；分支 `codex/sai-i11-semantic-and-browser`。
預先固定的契約見 [I11_PROTOCOL.md](engineering/I11_PROTOCOL.md)（在任何量測之前提交）。
見 [交付與自我稽核](engineering/SAI_I11_DELIVERY_2026-10-24.md)、
[機器證據](engineering/SAI_I11_EVIDENCE_2026-10-24.json)、
[語意負結果](engineering/SAI_I11_SEMANTIC_NEGATIVE_RESULT_2026-10-24.json)。

| 項目 | 已實作／實際驗證 | 未完成／限制 |
|---|---|---|
| 最終工程基線 | `780e1e1` 完整回歸：產品環境（無 WordNet）**1,470 通過／16 略過／0 失敗**；有 WordNet **1,483 通過／3 略過／0 失敗**，均 1,486 項 | 3 項共同略過與 I10 相同；16 項中多出的 13 項為 WordNet 專屬語意案例。非全面安全認證 |
| **真瀏覽器（I10 缺口已關閉）** | 兩條流程**全部通過**，共 12 項 check、零錯誤。只攔 `cdn.jsdelivr.net`／`cdnjs.cloudflare.com`／`apis.google.com`；資產為 npm 同版本真品，樣板宣告的 **5 個 SRI 全部相符**，瀏覽器自身亦驗 SRI。產品碼與既有 assertion 一字未改（新增 21 行、刪除 0 行） | 資產由本機 vendor 服務，**未驗證 CDN 實際出網與 TLS 鏈**；`apis.google.com` 未 vendor 照原樣中止（非必要）；KaTeX／Split.js／`cdn.plot.ly` plotly 未被這兩條流程請求故未驗證；headless 版面與計時可能與桌面不同 |
| 研究者自主（Owner 第 4 條） | 真瀏覽器驗證：`unknown_advisory_does_not_block_save_export`（含實際 DOCX 下載）、`independent_no_professor`、`team_scoped_save_export_denial_exit_history` | 真人可用性仍未驗 |
| 反證線索的瀏覽器證據 | 新增 `unresolved_counter_evidence_lead_visible_without_verdict`：relation 仍 unknown、`blocks_writing` 仍 false、畫面實顯「請核對：來源 … 第 1 句」與原因、作者原文逐字不變 | — |
| 語意瓶頸實驗 | 協議先提交再量測；對抗案例先寫再實作，17 項控制全過；四項硬性閘門全過（既有控制 134 項、自主不變、定位完全相同、gold SUPPORT 決定性誤報維持 0） | **不採用**：效果門檻 130 → ≤115 未達標，實測 **130 → 130**；dev 300 案標籤、定位、棄權原因與完整報告**逐案位元相同**。產品引擎已回退凍結基線並核對 hash |
| 瓶頸的精確形狀（負結果診斷） | 161 個首候選句：**93（57.8%）擴充後仍零謂詞**、20（12.4%）謂詞 ≥2 被否決、實際還原僅 1 次且**是跨子句假 frame**（案 837），真實語料還原精確度 **0／1**。主張側 94／161（58.4%）零謂詞 | 更大的謂詞詞表無法修好此架構；鬆綁歧義紀律會讓跨子句假 frame 生效。需真正的句法剖析與語意關係模型 |
| 可用資源的實測限制 | HuggingFace 與 github.com 被擋 → 無 NLI 權重、無 spaCy 模型；PyPI 與 npm 可達；WordNet 以 curl 走正常代理取得（**未繞過 NLTK 的 SSRF 防護**） | 產品 `requirements.txt` 未新增相依；WordNet 為實驗專用選用資源 |

本輪**真瀏覽器驗證通過**；**科學品質仍未通過，科學分類能力與 I10 完全相同（沒有提升）**，
真人專家評估依 Owner 決策延後，真 holdout 仍未開封，真專家 0 人。
未部署、未 merge main、未讀寫正式資料、未接觸 LAVA-Cowork、未開放無限制網路、未用 mock 冒充通過。

## I10 歷史：證據鏈核對、反證線索與 custody 修補

起點 `900394e`；實作凍結 `ce9dc8c`（之後只有文件與證據提交）；分支 `codex/sai-i10-scientific-review`。
見 [交付與自我稽核](engineering/SAI_I10_DELIVERY_2026-10-24.md)、
[機器證據](engineering/SAI_I10_EVIDENCE_2026-10-24.json)、
[科學現象分項](engineering/SAI_I10_SCIENTIFIC_PHENOMENA_2026-10-24.json)。

**執行環境與 I09 不同**：Linux 雲端容器，非 Windows 工作站。I09 的 raw QA 目錄、
Windows venv、SciFact blind 目錄與 I08 真 holdout 在此環境均不存在；
dev 資料自公開 SciFact 位元級重建並以 I09 記錄的 hash 核對。
AGENTS.md 要求的 CodeGraph 與 Rickie `brain_context` MCP 在此環境未掛載，改以全文閱讀與可執行反例替代。

| 項目 | 已實作／實際驗證 | 未完成／限制 |
|---|---|---|
| 最終工程基線 | `ce9dc8c` 完整回歸 **1,466 通過／3 略過／0 失敗**（1,469 項、179.77 秒）；JS 行為檢查 10 支全通過（Node v22.22.0 實跑）；引擎對抗控制 21 項；專家流程 59 項 | 修補前那一輪（1,436 通過）不作最終證據。沒有 Linux 容器化隔離回歸；非全面安全認證 |
| 真瀏覽器 | 兩條流程都**實際嘗試**；容器條件具備（Playwright 1.63.0、Chromium 相符、port 空閒），fixture 與伺服器純 HTTP 正常（200） | **未取得證據，被環境阻擋**：樣板把 Bootstrap／Socket.IO／Split.js／KaTeX／mermaid 全指向 CDN 且無本機副本，本容器出網政策拒絕 `cdn.jsdelivr.net`、`cdnjs.cloudflare.com`、`apis.google.com`，UI 無法初始化。未用 mock 或改樣板讓它通過；12 份失敗產物全部保留。**前端變更僅有合成 DOM 證據，不得記為瀏覽器驗收** |
| I09 證據鏈獨立核對 | 9 項 source hash 對 git `2937722` **位元相符**；2 個凍結引擎位元相符；inputs／gold／兩個 morph 引擎在 CRLF 轉換後相符；I09 回歸數字內部一致（1417−2=1415）；四組 dev 診斷**逐項完全重現** | 173 份 raw QA 產物不在此環境，無法核對其本身，只能核對 I09 已提交的 hash |
| 證據可重現性（已修） | `scientific_benchmark.write()` 固定 LF；實驗引擎改位元串接。新增 `test_evidence_reproducibility.py` 釘住不變量 | 此修補後產生的 hash 與 I09 記錄的 CRLF 值不同；對應關係見交付文件。I09 既有證據未改寫 |
| SCI-ADV：反證線索（已修） | `counter_evidence_lead` 非決定性線索；三條訊號在量測前先固定，沿用既有 0.35 門檻，未加新參數。dev 300 案命中 10（3.3%），其中 gold CONTRADICT 4／64（6.25%）、NEI 4、SUPPORT 2。**標籤混淆矩陣、定位 precision／recall、失敗分解與凍結 I09 完全相同** | 絕對召回 6.25% 仍極低，是**資訊保留不是語意能力提升**。案 1298 為確認的誤報。被動句論元還原與縮寫對照經量測確認單獨都救不回案 249，刻意未實作 |
| 檢索／語意分項診斷 | 新增 `scientific_phenomena.py`。188 案有 rationale：檢索失敗 28；取回 160 案中 **159 棄權**，**取回後語意失敗率 99.375%**；主因 `unsupported_sentence_structure` **130／160（81%）** | 現象分類來自引擎自己的警訊代碼，**不是獨立專家標註**；條件／模態／因果的真人 gold 與機率校準仍 NOT MEASURED |
| 對抗控制的真實覆蓋率 | 量測發現 `modality_mismatch` 與 `unsupported_generalization` 在真實 SciFact dev 上**觸發 0 次** | 合成控制只證明程式路徑可用，在這份語料上真實覆蓋率為零；不得以此推論真實科學寫作中有效 |
| REL-06：專家流程 custody（已修 8 項） | 角色金鑰 hex 大小寫塌縮（**高**，實測同一把金鑰可兼任兩個「獨立」reviewer 並回報 kappa 1.0）、已簽檔案非 canonical bytes、`verified_gold` 型別等價、缺輪次 nonce、裁決欄位不對稱、`engine_sha256` 只檢查長度、keygen 0644 窗口、`--owner-public` 非必填。每項先重現再修，新增 30 項對抗測試 | 保管人可從多份有效簽章擇一遞交；盲化仍含 DOI／標題／全文 URL 且探針家族可還原；commitment 仍是未簽 CLI 字串且預測不綁 gold digest；**全流程無任何時序證據**；條件值為子字串比對、定位不要求句界；Unicode 與 offset 單位未固定；兩套 canonical JSON。以上皆屬 Owner／協定決策，刻意未自行變更 |
| P0-AUT、COC、COL：縱向流程 | 作者端「可執行下一步」由線索顯示補齊，`original_text` 不變、`blocks_writing` 恆 false。教授加入／撤權／移除保留歷史、獨立研究、選用教授、團隊協作由既有 7 支測試涵蓋並在本輪完整回歸通過 | 本輪未重複造等效測試，未執行真瀏覽器，未宣稱真人可用性 |
| 專家操作指南更正 | 必填欄位 12 → **11**（實際 `FIELDS` 為 11 欄）；條件值與定位強度改為精確描述；補記 I10 的行為變更與未修界線 | I09 的凍結交付文件與機器證據 JSON 未改動，更正只記在 I10 交付文件 |

本輪工程切片 CONDITIONAL PASS；**科學品質仍未通過，真人專家評估仍未量測，真 holdout 仍未開封**。
真專家 0 人。未部署、未 merge main、未讀寫正式資料、未接觸 LAVA-Cowork、未讀 I08 holdout 金鑰、未解密 holdout。

## I09 歷史：專家完整性與範圍棄權

起點 `c33f2589`；實作及瀏覽器測試凍結 `2937722559e773180a28c3f5a6ad600a3ad7c2c5`；分支 `codex/sai-i09-scientific-foundation`。見 [交付與自我稽核](engineering/SAI_I09_DELIVERY_2026-10-24.md)、[機器證據](engineering/SAI_I09_EVIDENCE_2026-10-24.json)、[診斷](engineering/SAI_I09_SCIENTIFIC_DIAGNOSTICS_2026-10-24.json)、[專家操作](engineering/I09_EXPERT_WORKFLOW.md)。

| 項目 | 已實作／實際驗證 | 未完成／限制 |
|---|---|---|
| 最終工程基線 | 2937722 完整回歸 1,415 通過／2 略過／0 失敗；9 支 Node；Linux 110 通過／2 Windows-only 略過；兩套真瀏覽器 | 不是全面安全或科學認證；Linux 是 cbc4d16，同最終 Python source／tests 無差異，另有瀏覽器動畫等待修補 |
| REL-06、專家完整性 | Owner trust root、角色不同金鑰、盲化任務／案例 hash、精確證據定位及條件、兩人簽章、科學欄位分歧獨立裁決、gold 重建及固定承諾 label-only scorer；合成 CLI 與對抗測試 | 真人 0、真 gold 0；簽章不證明資格、獨立性、盲性或提交時序；完整專家條件／定位／模態評分未完成 |
| 保留集保管／恢復 | 未來封存可用分離 key 路徑；錯 key 不匯出，既有檔拒絕覆寫，manifest 故障保留可恢復 key／密文；I08 真密文 hash 不變 | 未任命獨立保管人，未建立實作者不可存取環境；未讀 key、未開封、未推論；holdout 成績 NOT MEASURED |
| SCI-ADV、S01/S02/S07 | 修正跨主體／數字條件、弱語氣、未顯著、缺證據、未量測及否認範圍誤判；UI 顯示原因，逐候選原文與其他上下文條件保留 | 有界規則仍非 NLI；跨句條件、單位換算、一般因果／中文科學驗證與機率校準未完成 |
| 檢索／判讀分離診斷 | 300 個已曝光 dev：檢索 miss 28／188，命中後 159／160 棄權；詞形檢索 recall 56.56% → 54.64%，保留負結果並拒絕採用 | I09 矛盾 TP 2 → 0；UNKNOWN 297 → 299，支持 TP 仍 1；沒有科學準確度提升證據。低 FP 不代表可靠 |
| COL-01、REL-03/04/05、P0-AUT | 新程序與 Linux 撤權／CSRF／Socket、硬退出／CAS／備份還原回歸；獨立、選用教授、團隊、移除教授歷史、無證據保存／匯出實走 | 多主機原子撤權、真斷電、正式容量、真 provider 與真人可用性仍未驗 |

本輪工程切片 CONDITIONAL PASS；科學品質未通過。完整回歸途中沒有改實作；被人工中止的前一輪不可計為通過。後續文件提交沿用同一實作 hash，全部 raw 失敗保留。下一位代理可用 [Opus 5.5 接手 prompt](engineering/I10_OPUS55_HANDOFF_PROMPT.md)。

## I08 歷史：凍結回歸與科學診斷

起點 `582e646`；實作凍結 `fd5559d1767c500ff9fdbe09a4ca5d490408c9f9`；分支 `codex/sai-i08-reliability`。本輪完整回歸均在對應凍結版本執行，之後實作不變。見 [I08 交付](engineering/SAI_I08_DELIVERY_2026-10-24.md)、[機器證據](engineering/SAI_I08_EVIDENCE_2026-10-24.json)、[專家標註指南](engineering/I08_LABELING_GUIDE.md)。

| 項目 | 本輪實際證據 | 未完成／限制 |
|---|---|---|
| 最終工程回歸 | `582e646`：1,353 通過／1 略過；`fd5559d`：1,377 通過／2 略過，均 0 失敗；最終版 Linux 72 通過／2 Windows 專用略過；9 支 Node、5 支語法、三流程及科學真瀏覽器通過 | Windows symlink 權限限制由 Linux 執行；正式 DB 不引入隔離站。非全面安全認證 |
| COL-01、REL-03/04/05 | 真跨程序撤銷、排隊／HTTP／Socket 拒絕；修復重新登入 401，保留 CSRF／密碼及舊 Socket 拒絕；真報告 commit 故障 rollback 與原稿交付；Linux CAS／硬退出／備份還原 | 分散式原子撤權、多主機及真斷電未驗 |
| SCI-ADV、REL-06：檢索 | 相同 300 dev claims；R0A0 與凍結基準逐例一致；BM25 前三句定位 recall 53.55% → 56.56%、precision 34.69% → 36.64% | 已曝光 dev 的診斷，僅提供來源內的候選句排名，不代表全庫／跨域或科學推論品質 |
| SCI-ADV：關係比較 | 獨立逐候選比較、主客體／否定／弱語氣／條件、mixed 提示及對抗控制；A1 主要分類較差，保留為比較能力，未取代主摘要 | 主要分類 UNKNOWN 仍 99%；一般語意科學有效性未通過 |
| 專家評估準備 | 12 篇授權文獻、6 pilot／6 sealed holdout，30／26 個待審候選；兩份 pilot 空白副本，來源分割無交集，標註／裁決全空 | 專家 0、保管人未指定；真 gold、一致率、門檻及 holdout 分數全部 NOT MEASURED |
| P0-AUT、COC-03/04、COL-02 | 獨立／選用教授／團隊、移除教授保留歷史、無證據仍保存／修訂／匯出，全部維持真瀏覽器回歸 | 未新增教授或科學核准前提；真人可用性仍待驗 |

## I07 歷史：科學完整性建議

規格增加 [v1.1.2](spec/roothinks_SAI_v1.1.2_2026-10-24.md)，起點 `52f7287`，分支 `codex/sai-scientific-advisory`。科學比較工作流與安全切片有條件通過；**科學判讀品質未通過**。逐項證據、完整回歸與保留失敗見 [I07 交付](engineering/SAI_SCIENTIFIC_ADVISORY_DELIVERY_2026-10-24.md)及[機器證據](engineering/SAI_SCIENTIFIC_ADVISORY_EVIDENCE_2026-10-24.json)。

| 需求／案例 | 本輪已驗行為 | 仍開放 |
|---|---|---|
| SCI-ADV、COC-03/04、S01–S04 | 原文／來源逐句比較、部分條件與模擬警訊、生成後提示、追加作者回應、過時檢視恢復、報告及回應備份還原 | 完整語意、跨來源矛盾、跨句條件、單位換算與因果判讀 |
| REL-06、S06–S07 | 完整 SciFact dev 300 claims／283 篇引用文獻；引擎及評分器先固定，預測 hash 固定後才評分 | 支持召回 0.8%、矛盾召回 3.1%、未知 99%；定位前三句 recall 53.6%。不得稱可靠科學 Gate；無獨立條件／模擬 gold |
| COL-01、S05 | 專案清單 ACL、已登入 unsafe API CSRF、XHR 及 beacon 合法傳輸、排隊／provider 後撤權、廣播收件重驗、登出舊 Socket、分析中撤權不新增報告 | 全站滲透、所有通道時序的原子撤權、多主機與跨程序即時驗證 |
| P0-AUT、COL-02、S03/S08 | 三流程真瀏覽器；無教授與無證據仍可修訂、保存、匯出；教授移除保留歷史；限定作者全文操作 UI 對齊 ACL | 完整行動裝置工作台、真研究者可用性及科學專家驗收 |
| REL-05、S04 | 真 schema 的科學報告／作者回應逐字備份還原；原有故障注入回歸 | 既有單機停機限制持續；Linux 舊程序證據不冒充本輪安全重跑 |

## I06 歷史：研究者自主與完整性

程式凍結：`6c8e07174093c54ef5e9c2a45041c69173bb3ac3`；分支 `codex/sai-autonomy-integrity`，承接 `6a965e8`，沒有合併 main 或部署。三工作流程、COC-05、備份還原及科學基準的實作與證據見[本輪交付](engineering/SAI_AUTONOMY_INTEGRITY_DELIVERY_2026-10-24.md)及[機器證據](engineering/SAI_AUTONOMY_INTEGRITY_EVIDENCE_2026-10-24.json)。每項限制仍保留；本輪不構成全面安全或科學驗收。

完整回歸 **1,321 通過、0 失敗、1 略過**（Windows symlink 權限限制，Linux 同案例通過）；Linux 指定程序／備份檢查 **25 通過、2 個 Windows 專用案例略過**。另完成三流程真瀏覽器與 7 支 Node 行為檢查。此結果不推定其他未執行需求通過。

## I05 已驗證的歷史基線

本輪 I05 程式提交：`aa3fbaebd3fe9f6bdf8f9d1e1e55ea291acc5e23`，隔離分支 `codex/sai-verification-review`。`7475f71` 為段落／審閱流程提交，後續 `aa3fbae` 修正完整回歸重現的 Windows 路徑別名雙鎖。
見[延伸驗證與自我稽核](engineering/SAI_VERIFICATION_REVIEW_2026-10-23.md)、[真瀏覽器操作](engineering/SAI_REVIEW_BROWSER_2026-10-23.md)。完整回歸與各次重現／修復的實際結果另以本輪 evidence JSON 固定；上輪證據不取代本輪執行。

I05 歷史完整回歸：**1,254 通過、0 失敗、0 略過**，pytest 摘要 838.53 秒、1,187 個棄用警告；另完成 7 個 JavaScript 語法檢查、6 支 Node 行為檢查及合成瀏覽器師生流程。此數量不冒充 I06 結果。

程式基線：`76edddf51e3d7ecbe3788355421b5bb3daf8f586`。以下是規格凍結時的歷史結果，不代表目前分支仍有相同缺陷。

- 隔離回歸：1,095 通過、1 失敗、2 略過。失敗為 E2E PAQ 替身參數過期；該基線有此失敗；本輪修復見 I03。
- 臨時副本只對齊替身介面後：完整旅程 1 通過，沒有修改產品程式與 assertion。
- CoC 三組相關測試：21 通過。它們證明脈絡進入請求，沒有量測成稿作者性。
- 已重現缺口：限定編輯可呼叫 LAVA 全站管理 API；Study 筆記覆寫；比較／保存失敗仍可回成功；Tutor 忽略歷史；引用範圍及故障空結果。
- 真實瀏覽器版面、多人壓力、OCR／LLM 品質、備份還原及 GCP：本輪未驗證。

## 需求覆蓋

| 需求 ID | 優先度 | 案例 | 最小完成判準 | 現況依據 | 目標驗收 |
|---|---|---|---|---|---|
| UX-01 | P1 | T01、T03 | 新使用者以研究動作找到下一步，必要資訊可分段補 | E04 | 未執行 |
| UX-02 | P1 | T02 | PDF 與搜尋同篇可整合成同項目，原 ID／版本保留 | E02 | 已實作文獻垂直流程並測試：PDF candidate、明確連結、來源別名／版本保留；無自動相似合併。見 I04 |
| UX-03 | P1 | T02、T06 | 一般介面可填理由與筆記，作者及變更可查，並到達下游 | E03 | 已實作並測試：一般介面理由／閱讀限制、伺服器 actor、歷史與下游請求；研究員／教授正式可用性研究未驗。見 I04 |
| UX-04 | P1 | T12 | 可依用途批次處理，已授權預算內續行，超限明確停止 | E02、E16 | 未執行 |
| UX-05 | P2 | T01、T05 | 不先建矩陣也可閱讀；原文定位、鍵盤、放大與組字正確 | E04 | 未執行 |
| UX-06 | P1 | T04、T14 | 處理、保存、品質、審查與人工比例可分辨；不把 RPI 當機率 | E05、E11 | 未執行 |
| COC-01 | P1 | T06、T09 | AI 提案與人類確認分開，操作者由伺服器確認 | E07、E09 | 部分完成：文獻確認與 AI 候選分開、真實操作者與版號進下游；其他 producer 的確認機制未全面改造。見 I04 |
| COC-02 | P1 | T02、T05、T06 | 各模組確認決策可交棒，顯示用到及缺少的脈絡，守住 ACL | E07、E10 | 垂直完成：Literature → Task8 實際請求、指紋、排除及 ACL 負向證據；全模組交棒未完成。見 I04 |
| COC-03 | P1 | T06、T08 | 段落目的、主張、證據、條件與禁止延伸可追溯 | E07 | 已實作並驗段落垂直流程：已納入閱讀筆記帶入、明確確認、版本／段落 hash、伺服器證據快照；真瀏覽器走通。其他 Study 決策類型及科學支持程度未完整驗收。見 I05 |
| COC-04 | P1 | T07 | 低預算不靜默刪核心限制，來源清單與實際請求一致 | E07 | 指定已確認段落決策的路徑已驗：整塊保留或阻擋、來源變動拒絕、最終 dispatch 指紋對 audit、完整 COC block 去留。一般舊路徑／附件／upstream 的全面治理仍開放。見 I05 |
| COC-05 | P1 | T07、T10、T11、C01–C05 | 換版保留未解意見，來源改變標示受影響成果需重核 | E07、E10 | I06 已實作並驗來源／原 PDF／主張／章節／稿件／原審閱依賴、連續變更快照、追加接續與分別重核、過時／錯版／漏依賴拒絕；真瀏覽器驗輸入保留與重載。舊稿只推定依賴，未追蹤內容仍明示；全模組完整 lineage 未完成 |
| COC-06 | P1 | T08 | 合法作者要求可遵循；改寫幅度與原文可見，不磨平作者立場 | E08 | 未執行 |
| COC-07 | P1 | T07、T13 | 正式引用只用合格來源，片段／指紋／正文／書目可核對 | E09 | 未執行 |
| COC-08 | P1 | T08 | 可辨別遺漏、AI 新增主張與條件變更，由作者確認 | E07、E08 | 未執行 |
| RES-01 | P1 | T03 | 研究簡報可修訂，允許探索與不適用，不強迫三軸完成 | E04、E05、E13 | 未執行 |
| RES-02 | P1 | T04 | 基準與維度可選，論文後段答案可找回且定位 | E06 | 部分已測（R7 多篇比較矩陣，2026-12-12 Fix 5 更新本列）：研究者維度保留、依章節選段到方法／結果／限制並記錄覆蓋、引文給頁與段落位置（測試函式見下節）。研究者可用性、真模型比較品質未驗（SAI.md §4） |
| RES-03 | P1 | T04、T15 | 不相容條件與未知資料明示，不合併數字或憑空排名 | E06 | 部分已測（R7；2026-12-12 Fix 5 更新本列）：缺資料的格子不補、不排名；找不到引文的回報變「不確定」；全部比較失敗不算成功（測試函式見下節）。「不可比較」由模型判斷，研究者要自己確認；真模型品質 NOT MEASURED |
| RES-04 | P2 | T03、T15 | 領域查詢可重做，來源故障不當空結果，書目驗證不當主張驗證 | E13 | 未執行 |
| RES-05 | P1 | T05、T08 | 多輪前提延續；研讀結論可確認；真實結果與示意素材分開 | E06、E15 | 未執行 |
| COL-01 | P0 | T09、A02–A05 | 頁面／API／Socket／匯出／模型請求一致守住角色與章節 | E07、E14 | I01／I04／I05 指定通道回歸保留；I06 補署名升權、啟動補權、教授跨專案隱私、限定作者來源、雙方邀請與撤權、最後 owner。教授／團隊真 session 與真瀏覽器已驗。全站滲透、所有舊 API CSRF 及多主機仍開放 |
| COL-02 | P1 | T10、A02–A03 | 選用教授留意見→作者回覆→原教授比對並確認，全程綁版本 | E10 | I05 流程回歸保留；I06 真註冊／邀請／接受、版本意見、作者回覆、原教授確認、移除後歷史仍可讀與作者繼續修訂／匯出。教授非必要前提；舊未標版意見不自動遷移 |
| P0-AUT | P0 | A01–A05 | 獨立、選用教授、團隊三流程；學術身分／專案權限／系統管理分離 | v1.1.1 | I06 已實作及負向測試、三流程真瀏覽器；初始只有 owner 研究者，沒有教授帳號。限定共同作者首次開啟正確指派章節；團隊退出及教授撤權保留歷史。邀請碼由 owner 另行交付，背景仍為自行申報，非機構認證 |
| COL-03 | P2 | T10 | 各角色看到相關待辦與阻塞，兩處回饋不矛盾，不洩漏外章 | E10、E11 | 未執行 |
| SUB-01 | P1 | T13 | Submit 真正產出可離線開啟的 DOCX，引用素材完整 | E12 | 未執行 |
| SUB-02 | P1 | T13 | 輸出固定來源與模板版本，有清單與雜湊，不自動投稿 | E12 | 未執行 |
| REL-01 | P0 | T02、T14 | 原件、歷史、ID 與無關資料不被移除；補登記不假造納入 | E01、E02 | 已驗 PDF 串流中斷不發布半檔、DB／library 失敗同 ID 補登記、重試不改原件／不切回舊 PDF、損壞 ledger 不覆寫、審閱歷史保留。正式備份還原未驗。見 I02、I04、I05 |
| REL-02 | P1 | T12 | 重啟可對帳並恢復，已完成階段不重跑，取消與費用照實 | E16 | 未執行 |
| REL-03 | P0 | T11 | 舊分頁無聲覆蓋被擋，失敗內容可恢復，保存狀態正確 | E15 | notes／私人 draft／library：6 個 OS 程序 × 3 輪；完整回歸另抓到草稿雙成功，以 Windows 路徑別名混用確定重現並修共用鎖。新增別名程序／鎖身分測試及保存回歸 36 項通過；程序死亡、永久拒絕及審閱 CAS 已測。最後完整結果見 I05；多主機／斷電仍未驗 |
| REL-04 | P0 | T04、T12 | 全失敗不是成功，降級與未保存可見，部分成果可保留 | E06、E15 | Study／Tutor／引用既有故障測試保留；新增生成阻擋及模型錯誤不可回 job_done，上傳各登記階段不假成功。長任務全生命週期仍未驗。見 I03、I05 |
| REL-05 | P1 | T14、R01–R05 | 健康檢查反映必要服務，可完成一致備份還原與容量量測 | E16 | I06 完成單機受控停機 SQLite＋檔案快照、WAL、逐表／檔案指紋、全新目錄還原、撤權歷史及 pending 啟動阻擋；Windows／Linux 故障及硬退出已驗，無法讀取的子目錄不可假成功。健康／容量門檻、多主機、網路掛載與真斷電未驗。見備份 runbook |
| REL-06 | P1 | T15、SCI-BASE | 固定代表性樣本與基線，分開量測文字、條件、定位與主張支持 | E17、E18 | I06 兩份合成來源／六案例有實測及評分器對抗控制。5/5 定位與作者限制到達 prompt，來源條件詞 18/19；2/2 未支持敘述及 1/1 缺條件敘述仍輸出。真模型／真文獻科學品質未量測，不宣稱改善 |
| GOV-01 | P0 | T09 | 一般／限定編輯管理 API 403，授權管理者可操作且留正確身分 | E14 | 已實作並測試：設定頁＋全部全站 LLM 管理 API；session 與明確授權 Bearer。見 I01 |
| GOV-02 | P1 | T12 | 能力檢查、用量、未知價格、重試、取消及預算一致可查 | E13、E16 | 未執行 |

## v1.1.x 已實作需求對照到測試函式（2026-12-12；SAI 審查 r2 RT-SAI2-04）

上表的「現況依據」只到證據編號（E02、I04…）。本節替**已標已實作／已驗**的 v1.1.x 需求補上 `檔案::函式`，讓核對者能直接跑。
測試在 `test/unit/`；每個函式 2026-12-12 在 Fix 5 的工作樹上存在並通過（`pytest <下列 node id>`，全數通過，數量不手抄）[verified]。
一列只列最直接的幾個函式，不是全部；「未執行」的需求沒有列。這些測試證明流程與權限，**不證明科學品質**（SAI.md §4）。

| 需求 | 測試函式 |
|---|---|
| UX-02 PDF 與搜尋同篇整合、ID／版本保留 | `test_upload_preservation.py::test_pdf_first_creates_candidate_and_hash`；`test_literature_decision_revision.py::test_pdf_identity_is_explicit_and_versions_require_new_confirmation`、`::test_pdf_cannot_be_attached_to_two_identities_or_skip_version_review` |
| UX-03 理由與筆記、作者可查、到達下游 | `test_literature_decision_revision.py::test_stale_decision_preserves_confirmed_author_and_reason`、`::test_note_edit_requires_reconfirmation_and_fingerprint_changes_same_second`；`test_coc_provider_request.py::test_confirmed_upload_reason_reaches_actual_task8_request` |
| COC-01（部分）伺服器確認操作者 | `test_llm_admin_acl.py::test_literature_decision_uses_authenticated_actor` |
| COC-02（垂直）確認決策交棒到實際請求 | `test_coc_provider_request.py::test_confirmed_upload_reason_reaches_actual_task8_request` |
| COC-03 段落目的、主張、證據、條件可追溯 | `test_sai_review_workflow.py::test_confirmation_keeps_full_conditions_and_server_provenance`、`::test_invalid_or_contradictory_confirmation_is_explicit` |
| COC-04（指定路徑）低預算不靜默刪限制 | `test_sai_review_workflow.py::test_confirmed_contract_reaches_provider_and_low_budget_or_changed_source_blocks`、`::test_whole_coc_block_drops_manifest_and_reports_budget` |
| COC-05 來源改變標示受影響成果需重核 | `test_sai_change_impact.py::test_changed_source_propagates_to_claim_paper_and_professor_review`、`::test_stale_impact_snapshot_is_not_silently_reconfirmed`、`::test_paper_and_original_professor_reconfirm_separately_then_become_stale_again`、`::test_original_pdf_change_invalidates_context_even_if_index_text_is_unchanged` |
| RES-02（部分） | `test_study_matrix_r7.py::test_dimension_ids_are_deterministic_and_researcher_dimensions_are_kept`、`::test_section_aware_selection_reaches_methods_results_limitations_and_records_coverage` |
| RES-03（部分） | `test_study_matrix_r7.py::test_cell_statuses_never_fill_or_rank_missing_data`、`::test_reported_without_found_quote_becomes_uncertain`；`test_study_failure_states.py::test_all_comparisons_failed_is_not_success` |
| COL-01 頁面／API／Socket／匯出一致守住角色與章節 | `test_sai_channel_acl.py::test_citation_list_filters_private_chapters`、`::test_socket_registry_filters_chapter_and_legacy_assets`、`::test_docx_export_denies_before_conversion`；`test_acl_cross_module.py::test_route_matrix_conclusions_are_locked`；`test_sai_autonomy.py::test_project_professor_cannot_enumerate_other_projects_or_personal_sessions` |
| COL-02 教授意見→作者回覆→原教授確認，綁版本 | `test_sai_review_workflow.py::test_versioned_professor_author_closed_loop_and_cas`、`::test_resource_author_download_and_revocation`、`::test_changed_evidence_cannot_be_silently_closed_by_professor` |
| P0-AUT 三種流程；身分／專案權限／系統管理分離 | `test_sai_autonomy.py::test_independent_project_needs_no_professor_or_pi`、`::test_editor_cannot_escalate_via_academic_metadata`；`test_sai_invitations.py::test_professor_profile_is_not_project_or_admin_permission`、`::test_team_invitation_only_grants_selected_chapter_and_can_be_removed`、`::test_revocation_cannot_remove_last_owner_after_member_role_changes` |
| REL-01 原件、歷史、ID 不被移除 | `test_upload_preservation.py::test_partial_stream_failure_never_publishes_source`、`::test_registration_failure_can_recover_same_identity_without_rewriting`、`::test_link_failure_preserves_candidate_and_recovery_never_reactivates_old_pdf` |
| REL-03 舊分頁無聲覆蓋被擋 | `test_edit_conflict.py::test_stale_base_rev_conflicts_and_preserves_file`；`test_draft_revision_integrity.py::test_stale_tab_keeps_first_writer`、`::test_simultaneous_same_user_tabs_have_one_winner` |
| REL-04 全失敗不是成功、部分成果保留 | `test_study_failure_states.py::test_provider_failure_stays_degraded_without_invented_dimensions`、`::test_all_comparisons_failed_is_not_success`、`::test_partial_comparison_reports_both_counts` |
| REL-05 一致備份還原 | `test_research_backup.py::test_backup_restore_covers_both_databases_original_files_and_decisions`、`::test_hard_process_exit_during_backup_never_creates_a_trusted_snapshot` |
| REL-06／SCI-BASE 固定樣本與基線、分開量測 | `test_research_integrity_benchmark.py::test_measured_pipeline_and_unresolved_scientific_controls`、`::test_scorer_detects_adversarial_control_mutations` |
| GOV-01 管理 API 只給授權管理者 | `test_llm_admin_acl.py::test_project_role_cannot_administer_global_models`、`::test_admin_positive_control_and_anonymous_denial`、`::test_bearer_requires_explicit_system_permission` |
| SCI-ADV 科學比較只作建議、不替作者改字 | `test_scientific_advisory.py::test_missing_evidence_and_unknown_semantics_are_explicit_not_a_false_rejection`、`::test_prompt_injection_cannot_assign_a_verdict_or_change_author_words`、`::test_separate_sources_do_not_merge_incompatible_applicability_conditions` |

## 執行案例

### T01｜第一次使用與可及操作

建立空專案；以未讀內部說明的使用者身分找到閱讀、筆記與下一步。用鍵盤、1280×800 視窗及 200% 字級完成核心操作；輸入中文時組字 Enter 不提前送出。不需 JSON、Task ID 或 S.Ver 才能完成任務。記錄卡住位置，未實測不勾通過。

### T02｜PDF 起步與單一文獻清單

只上傳一篇合成／獲授權 PDF；確認候選條目與 PDF 同時可見。搜尋／匯入同篇，提示可核對合併；保留兩筆來源與既有 ID，不自動 included。填入人類採用理由與閱讀筆記，再確認納入；檢查下游作者脈絡與對應來源。對拒絕合併、同名不同文獻與不同 PDF 版本另驗分支。

### T03｜研究類型與領域

分別建立醫學、工程／光子與探索型問題。填入適用的問題、資料、比較與結果指標，允許未知與不適用。修改研究問題後可看見受影響內容。搜尋角度依領域及問題變化，查詢／日期／來源／篩選可重做；回查 DOI 不能顯示為主張已證實。

### T04｜真正比較與部分失敗

用兩篇答案位於後段、單位／條件有差異的測試文獻，指定基準與自訂維度。更換清單順序不得改變已指定基準。每格能回原片段，指出不可直接比較處；缺資料不排名。分別注入一項、全部 provider 失敗與歷史存檔失敗，確認狀態分開且原錯誤可見。

### T05｜多輪研讀形成主張

先問方法，再追問「在剛剛那個條件下是否仍成立」。確認對話前提及來源延續，後段結果可取回。把對話／比較整理成主張，作者確認前維持提案。用 AI 示意圖、假資料與真實量測各一份，確認不混用為實驗證據。

### T06｜人類決策跨模組接續

在 PAQ、選文、Study 比較／對話、筆記、章節修訂與教授意見各加入不同人類標記與理由；保留一項被拒絕 AI 建議。下一輪寫作攔截實際送出內容，確認適用決策與理由到達、未授權來源不在場；生成稿再由作者核對其含義，不只做字串存在測試。

### T07｜低預算與版本影響

使用長脈絡、重要限制在尾端的筆記與來源，壓縮可用額度；系統必須保留核心條件及足夠證據，否則縮小工作範圍。修改來源指紋、排除文獻、換章節與全文版本；受影響成果標需重核，未解意見不無聲遺失。來源清單須符合最終實際請求。

### T08｜作者聲音與新增主張

作者指定一段原稿、兩個必留判斷、一個限制與一段風格樣本。分別執行保守潤飾與重整；原文、差異與可還原行為可驗。故意要求超出證據的泛化，結果須指出支持不足而非把它寫成事實。記錄人類關鍵決策保留、AI 新增主張及人工修訂量；不採用 AI 偵測器分數作通過證據。

### T09｜跨角色與模型管理

用管理者、一般成員、限定共同作者、非成員及未登入者，測試頁面、API、Socket、匯出與上下文。普通成員與限定編輯對全站模型管理寫入應為 403；未登入 API 401；授權管理者可以操作。對章節、全篇、他專案、模型請求與資源下載各測一次；確認伺服器操作者無法偽填。

### T10｜教授意見到學生回覆

教授選定 v1，對一個段落／主張留意見與資源。學生在相關工作區讀到同一意見並回覆，產生 v2 後連結修改處；教授比較 v1/v2、查看原證據並確認完成或繼續討論。另測不同審閱者、跨章限定作者與意見跨版本未解情況。

### T11｜多人保存與離頁恢復

兩個使用者、同人兩舊分頁分別從同一版本編輯。先保存 A，再保存過時 B；不得無聲覆蓋。注入磁碟／鎖定失敗、斷線及輸入後立即離頁，重新開啟可找回未保存內容，沒有顯示假成功。確認私人草稿不變成他人可讀內容。

### T12｜長任務、費用、取消與重啟

用可控制的合成任務模擬 queued／running／partial／failed；在某階段完成後重啟，核對 job_id、輸入與已完成結果，只重試缺項。模擬 429、timeout、取消前後 provider 返回及未知價格；成功、保存、降級、實際已用 token 與可估費用分開。任務在已授權預算內續行，超限不悄悄增加支出。

### T13｜固定版本的真正輸出

選定已確認全文版本，含中文／英文、至少一張圖、一個表格／公式、caption、正文引用與文末書目。從 Submit 匯出並在離線環境開啟，檢查編號、來源、缺圖阻擋與檔案完整性。確認產物清單含稿件／章節／模板版本與雜湊；舊稿不改變，也未對外投稿。

### T14｜健康、容量與一致還原

在隔離環境停用必要服務，確認「程序在線」與「研究功能可工作」不同。測試長任務下閱讀／保存，先記錄資源及延遲基線，再固定容量門檻。以一致快照備份／還原，核對原 PDF、草稿、歷史、決策、引用、圖像與附件互相可定位。空 JSON 或任意檔案不能使研究品質／審查完成。

### T15｜科學品質與檢索條件

事先固定代表性的原生／掃描雙欄、表格、公式與 caption 樣本及人工答案；另固定中英同義、後段答案、跨篇條件、不相關、被排除、無答案與矛盾查詢。分別量測文字、數字／單位、排序、定位、召回與主張支持，列失敗樣本與測量條件。門檻在看結果前固定；模型自評或合成 happy path 不能替代真實樣本驗證。

## 後續證據紀錄格式

每個案例更新：實作 SHA、測試日期、資料與權限範圍、前置條件、命令／操作、預期／實際、證據位置、通過／失敗／略過、尚未驗證項目。純工程測試、人工可用性、科學品質與部署結果分開紀錄。

## 本輪實作證據（2026-10-23）

執行分支 `codex/sai-v1.1.0-batch-a-b`，凍結規格 `60cf9f7` 未修改。逐筆紅測試、提交及環境詳見 [實作紀錄](engineering/SAI_IMPLEMENTATION_2026-10-23.md)。

| 證據 | 實作與驗證 | 界線 |
|---|---|---|
| I01 | `aaeb918` 系統管理守門；132 個角色／端點及原有存取案例通過。另以真實 session 驗證理由 actor 不可偽造、viewer/coauthor 403、他專案 403 | AUTH_MODE=none 的明確開發相容路徑不等於角色防護；沒有做外部滲透測試 |
| I02 | `cb613a5`、`023fb20`、`62b5889`、`87fe025`：鎖內 CAS、原子寫、破損檔拒絕、筆記歷史、分頁獨立復原、stale 復原／離頁保護；Node 與 Flask／Socket 負向案例、合成瀏覽器 | 證據均在隔離合成資料；沒有讀寫正式研究資料，也沒有量測正式備份 |
| I03 | 比較全部 provider 失敗回 502、部分 207、保存失敗 503；原結果保留。索引錯誤不冒充空結果。E2E 替身只補兩個選用參數，原 assertions 保留 | 尚未驗真實 provider 品質、OCR、計費、取消與重啟恢復 |
| I04 | `f087739`：獨立 upload candidate、明確書目連結、原 ID／PDF hash／歷史；人工理由與限制進實際 Task8 dispatch prompt；candidate/excluded/他專案不在場；同秒指紋及相同文字跨篇身分負向案例 | 合成 provider 邊界驗證不證明生成內容科學正確，也不證明作者性或 AI 偵測率改善 |
| I05 | `aa3fbae` 固定本輪程式；COL-01 指定通道授權、6 程序 × 3 輪 CAS 與 Windows 別名鎖修復、PDF 部分失敗恢復、COC-03/04＋COL-02 垂直流程。最後完整回歸 1,254 通過／0 失敗／0 略過；7 個 JS 語法檢查＋6 支 Node 行為檢查；真瀏覽器完成作者確認、教授 V1 意見、作者 V2 回覆與原教授確認。見[本輪證據](engineering/SAI_REVIEW_EVIDENCE_2026-10-23.json) | 僅 Windows 合成資料及離線 provider。全站安全、多主機／斷電、Linux 正式掛載、Alembic wrapper 執行、舊意見自動遷移、COC 一般舊路徑的全面裁切治理、真實模型及科學／作者聲音驗收均未完成 |
| I06 | `6c8e071` 凍結本輪程式；P0-AUT、邀請／撤權／歷史、COC-05、單機停機備份、Linux 程序及合成科學基準。完整回歸 1,321 通過／0 失敗／1 略過；5 支變更 JS 語法＋7 支 Node 行為；三條真瀏覽器流程、連續來源變更與重核、真 DOCX、合成舊 schema 真 Alembic wrapper 升級。見[機器證據](engineering/SAI_AUTONOMY_INTEGRITY_EVIDENCE_2026-10-24.json) | 正式資料／部署未動。全面安全、全部舊 API CSRF、多主機／網路磁碟／斷電、容量與健康、真模型及科學／作者聲音驗收仍開放；未支持控制敘述仍可輸出，不能聲稱科學品質改善 |

上輪 Batch A/B 歷史交付回歸 SHA `2b502532347d6fb032ca330b9835726d0aa3acad`：**1,219 通過、0 失敗、0 略過**，416.04 秒。Node 19 個行為情境通過，另有合成 Chromium 的衝突／恢復與人工決策流程。這是上輪歷史結果，不取代本輪 I05，也不代表上表所有需求通過。

上輪提交、環境、瀏覽器證據、自我稽核及未驗證項目見 [Batch A/B 歷史交付報告](engineering/SAI_DELIVERY_2026-10-23.md) 及 [歷史雜湊清單](engineering/SAI_EVIDENCE_2026-10-23.json)。失敗輪次保留原始結果。本輪結果另見 I05 與 [延伸交付報告](engineering/SAI_REVIEW_DELIVERY_2026-10-23.md)。

## 本機 Python 3.12 候選（2026-10-25；不取代科學驗收）

本機 `codex/local-python312-validation`；完整回歸凍結 source `1df5d8deacfd6ab51a341a60f6e5ca55751dc037`。環境、失敗及逐項結果見[交付](engineering/LOCAL_PY312_DELIVERY_2026-10-25.md)與[機器證據](engineering/LOCAL_PY312_EVIDENCE_2026-10-25.json)。未 push／merge／部署；原產品、科學引擎及正式資料不改。

| 驗收 | 證據狀態 | 仍開放 |
|---|---|---|
| 完整本機 Docker、CPU Torch、TorchVision NMS、單一 cv2、兩 worker | 已實測 | 與雲端依賴／Debian base 不同；整合映像須重驗 |
| 真 NLLB、EasyOCR 離線載入 | 已實測 | tokenizer 警告、雙語 OCR 錯字；翻譯／繁中品質未量測 |
| Python 3.12 完整 regression、原八個環境錯誤 | 最終結果與逐案例見 JSON；未削弱 assertions | 50 個略過保留原理由 |
| 三種研究流程、有效 PDF／原件／恢復、科學建議不阻保存匯出 | 真瀏覽器與負向回歸 | Google OAuth／Drive、完整真論文管線、正式資料 restore 未驗 |
| 研究科學品質與正式切換 | 未驗收 | 真專家／holdout、數值跨依賴一致性、Owner 授權 |

判定：本機環境驗證完成，**停在整合 Owner Gate**。採[整合方案](engineering/LOCAL_PY312_INTEGRATION_PLAN_2026-10-25.md)，不得把兩邊不同映像的結果加總成最終映像通過。

## LOCAL-FIRST 整合（2026-10-26）

Owner 已改採本機主導；新隔離分支 `codex/py312-local-first-integration-20261025`。凍結產品 `84b0ea9` 的正式 Dockerfile 完整 build，真 CPU Torch/NLLB/OCR，完整回歸 **1,506 passed／50 skipped／0 failed／0 errors**。原八個環境錯誤對應案例、Linux 程序競爭／恢復、三種研究流程與教授撤權歷史、有效 PDF／真 DOCX、兩 worker、300 公開 dev parity、3.10 合成回退另有逐項證據。

| 維度 | 判定 | 仍開放 |
|---|---|---|
| 29 項依賴調和、固定來源、hash、非 yanked 正式映像 | 已實作並實測 | 保留供應鏈通報，不把固定版本視為無漏洞 |
| Google SDK／舊脈絡回應、可選圖表阻塞／錯誤 HTML | 紅測試後修復，Node 及真 browser 驗證 | 真 Google consent／Picker／撤權未驗 |
| 三流程與研究歷史／原件／回退 | 隔離合成資料實測 | 正式資料、NTFS／網路磁碟耐久性、多主機、容量未驗 |
| OCR／翻譯、科學品質 | 只有固定合成診斷；引擎規則保持不變 | EasyOCR 錯讀仍在；數字集合舊／新皆 12/12，無科學品質改善結論 |
| 安全與正式 migration | **NO-GO** | deep-translator 1.11.4 通報無修復版、既有 shell／SHA1 風險、獨立外部 auditor 待完成 |

見[本輪交付](engineering/PY312_LOCAL_FIRST_DELIVERY_2026-10-26.md)、[機器證據](engineering/PY312_LOCAL_FIRST_EVIDENCE.json)與[Owner 啟動的接手指令](engineering/PY312_LOCAL_FIRST_CLOUD_HANDOFF.md)。獨立 scanner 與自我稽核不等於獨立外部審查；不得直接 merge／部署。

## Study R3（2026-10-26；隔離分支 `codex/study-coresearch-r3-20261026`，未合併）

| 需求／面向 | 判定 | 證據 | 仍開放 |
|---|---|---|---|
| P0-AUT 跨專案隔離（runtime log、Flow B 探針） | 紅測試後修補，TESTED | `ff71c07`；`study_r3_evidence/acl-matrix-before.json` 16 筆跨專案 → `after` 0 筆；`test_acl_cross_module.py` | 只列舉 GET；POST 路由依既有測試 |
| PA-01 審閱範圍延伸到 Literature／PAQ AI 對話（**提議**） | IMPLEMENTED、TESTED | 同上；教授 403 `review_scope`，團隊 viewer／舊導師不變 | PA-01 待核准；文獻庫閱讀筆記待決定 |
| 舊 MentorLink 相容 | 預設 `keep`，不撤銷 | `REVIEW_SCOPE_LEGACY_MENTORS`；唯讀報告 `scripts/review_scope_legacy_report.py` | Owner 選擇是否收窄 |
| COL-03 建議與作者所有權（R2 缺陷） | 修補，TESTED | 審閱副本不含修訂前內容與建議；過期建議 409 | — |
| UX：繁中、機器翻譯標示、證據寫入研究筆記、不確定性、修訂內容 | TESTED（真瀏覽器 48／48） | `fba0c46`；`study_r3_evidence/browser/` | 尚未接到 Manuscript 段落出處 |
| 翻譯保護層 | IMPLEMENTED、TESTED（模擬） | `994ee33`；`translation-guard-benchmark.json` | 真引擎 NOT MEASURED；NLLB CC-BY-NC-4.0 |
| Study Tutor 品質 | **NOT MEASURED** | 協議 v2 `34ab1df`；負向控制 6／6（工具自我檢查） | 憑證、預算、評分者 |

## R4（2026-10-27；兩條隔離分支，未合併）

| 需求／面向 | 判定 | 證據 | 仍開放 |
|---|---|---|---|
| 安全熱修候選（H1 全站日誌、H2 跨專案 Flow B 日誌），從 `main` 開出 | 紅測試後修補，TESTED（3.10 與 3.12） | `codex/security-hotfix-log-isolation-20261027`（`323ca0b`）；13 測試，修補前 9 失敗 | 歷史暴露需 Owner 在正式日誌副本調查；合併／部署待 Owner |
| P0-AUT 寫入／匯出／間接存取 | 修補 2 個非設計寫入，TESTED | `acl_write_matrix.py`：84 路由、434 請求；`test_acl_write_matrix.py` | 只測合理請求內容；PA-04 待核准 |
| 日誌專案隔離 | 結構化出處，TESTED | `test_log_provenance.py`、更新的矩陣 | 舊行一律排除 |
| COL／寫作出處（段落 ↔ 證據筆記／自由寫作） | IMPLEMENTED、TESTED（瀏覽器 58／58） | `test_paragraph_provenance.py`；`study_r4_evidence/browser/` | 與嚴格段落契約尚未合流 |
| 翻譯保護層邊界、閱讀數字提示 | TESTED（模擬＋瀏覽器） | `translation-guard-benchmark-r4.json` | 真引擎 NOT MEASURED |
| 可重現評估、遷移就緒 | IMPLEMENTED、TESTED | `offline_bundle/`（verify ok）；`test_repro_readiness.py` | 就緒檢查未在正式副本執行 |

## 安全第二輪（2026-10-31）

| 需求／面向 | 判定 | 證據 | 仍開放 |
|---|---|---|---|
| 暴露調查工具不得再外洩（H6） | 修補，對抗測試 TESTED | 熱修分支 `test_log_exposure_audit.py`；v1 負向控制洩漏 4／10，v2 洩漏 0 | 需 Owner 在授權副本執行 |
| 認證 token 不得出現在網址（H7） | 修補，TESTED（單元＋兩種模式真瀏覽器，3.10／3.12） | `test_url_credentials.py`（舊程式 7 失敗）；`security_hotfix_evidence/browser-*.json`；`study_r4f_evidence/browser-*.json` | 已暴露 token 的輪替、舊稿件清理、關閉網址 token |
| 限定編輯不得經段落出處讀 Study 筆記（F1） | 修補，TESTED | GET 矩陣加 coauthor：前 1 → 後 0（92 路由 × 7 角色）；`study_r4f_evidence/` | — |

## 安全第三輪：發佈準備（2026-10-31）

| 條件 | 判定 | 證據 | 仍開放 |
|---|---|---|---|
| 票證 cookie 在反向代理後面是 Secure | 缺口修補，TESTED（紅測試＋真瀏覽器） | `test_url_credentials.py`、`browser-token-secure.json` | 正式環境需走 HTTPS |
| 網址 token 可關閉（環境變數＋Socket） | 修補，TESTED | `test_url_credentials.py`；`query_token_shutoff_check.py`（切換前後都測過） | Owner 執行輪替與切換 |
| 舊稿件 token 清理 | 工具＋runbook，合成資料 TESTED | `test_manuscript_credential_cleanup.py` | 正式資料未執行（需授權） |
| 調查報告只含涵蓋範圍與計數 | TESTED（對抗） | `test_log_exposure_audit.py` | Owner 在授權副本執行 |

## R5（2026-11-01；`codex/study-r5-20261101`，未合併）

| 面向 | 判定 | 證據 | 仍開放 |
|---|---|---|---|
| 寫作出處覆蓋（每段狀態、選這段、匯出統計） | TESTED | `test_paragraph_provenance.py`；瀏覽器 | 覆蓋只看文字包含關係，改寫幅度大時需人工重連 |
| 證據筆記搜尋篩選 | TESTED（瀏覽器） | `study_r5_evidence/browser-journey-after.json` | — |
| 文獻庫 → Study 直達閱讀 | TESTED（瀏覽器） | 同上 | — |
| 科學建議報告需要寫入權 | 缺陷修補，TESTED（紅測試） | `test_scientific_review_workflow.py`；`acl-write-matrix-*.json` | PA 無關：與既有「回應報告需寫入權」一致 |

## R6（2026-11-01；`codex/study-r6-20261101`，未合併）

| 面向 | 判定 | 證據 | 仍開放 |
|---|---|---|---|
| 出處位置：重複／重疊文字不重複計算、無法確定時不猜、舊連結安全推導、部分覆蓋、跨段選取 | 缺陷修補，TESTED（6 個紅測試在 R5 失敗） | `test_paragraph_provenance.py`；`study_r6_evidence/provenance-tests-on-r5.txt`；瀏覽器「重複插入的引文」 | 位置只靠文字與前後文；大幅改寫要人工重連 |
| 引文插入：目前原文重新核對、機器翻譯標示、頁碼與來源出處、伺服器端核對結果 | TESTED（5 個紅測試；瀏覽器 3 項） | 同上 | 頁碼是 PDF 頁序；只核對字面相符，不判斷支持 |
| 流程接縫：教授看目前分享版本、來源誤報、錨點標示、匯出覆蓋所有章節、Study 匯出重新核對、反向連結已刪段落、損壞錨點不讓整頁失敗 | 缺陷修補，TESTED | `test_paragraph_provenance.py`、`test_study_r6_seams.py` | 教授部分屬 PA-01（提議中） |
| 章節結構只有 editor 以上能改（H9） | 缺陷修補，TESTED（熱修與 R6 都有紅測試；寫入矩陣加真實探測） | `test_manuscript_sections_acl.py`（熱修）、`test_manuscript_r6_seams.py` | `main` 也有，已進熱修 |
| 教授經 Manuscript 讀不到文獻庫閱讀筆記 | 缺陷修補，TESTED | `test_manuscript_r6_seams.py` | 屬 PA-01 擴充（提議中） |
| 保存按鈕只在伺服器確認後顯示成功；coauthor 修訂紀錄；證據包 git 狀態 | 缺陷修補，TESTED（紅測試） | `test_manuscript_r6_seams.py`、`test_offline_bundle_r6.py` | — |
| Socket 跨專案 pid 混用（112 次請求） | TESTED，0 發現 | `study_r6_evidence/socket-matrix-after.json` | — |
| 出處對抗測試：跨專案 id、偽造位置、最差狀態不擋保存與匯出 | TESTED | `test_provenance_adversarial.py` | — |
| 熱修＋R 堆疊整合 | TESTED | [發佈就緒評估](engineering/RELEASE_READINESS_R6_2026-11-01.md) | 合併與部署要 Owner 核准 |

## R7（2026-11-02；`codex/study-r7-20261101`，未合併）

| 面向 | 判定 | 證據 | 仍開放 |
|---|---|---|---|
| 多篇比較矩陣：每篇一欄、研究者順序、可選維度、狀態、缺資料不排名、引文逐字核對、比較依據 | 缺陷修補＋功能，TESTED（單元 15；瀏覽器 33／33） | `study_r7_evidence/matrix-audit.md`、`matrix-before.json`、`acceptance-matrix-after.json` | 模型比較品質 **NOT MEASURED** |
| 雙語閱讀介面（16 個缺陷，4 種寬度） | 缺陷修補，TESTED（42／89 → 89／89） | `reading-defects.md`、`reading-before.json`、`acceptance-reading-after.json` | 行內數學仍是原始 LaTeX；表格沒有結構；翻譯品質 NOT MEASURED |
| Flow B 混合專案日誌（R7 結構化出處＋熱修 H10） | 缺陷修補，TESTED（13 紅 → 23 綠；熱修 3.10 完整回歸只有 main 既有的 1 個失敗） | `flowb-log-tests-before.txt`、`flowb-log-tests-after.txt` | 專案 id 不分大小寫；共用元件只在 Flow B 呼叫點標全站 |
| 資料庫遷移演練（合成代表性資料） | TESTED（13／13） | `migration-rehearsal.json`、`MIGRATION_REHEARSAL_R7_2026-11-02.md` | 正式資料副本、Postgres 未演練 |
| 端到端驗收（匯入 → 閱讀 → 筆記 → 比較 → 寫作；負向控制、權限、研究者自主） | TESTED（69＋89＋33＋7） | `acceptance-*.json`、`r7_acceptance.sh` | 上傳 PDF 後的處理流程（Flow A／B）需要模型，未在此環境執行 |
