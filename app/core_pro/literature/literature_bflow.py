# Roothinks source maintenance contract
# 上下游: Literature routes/runner 呼叫本層，讀寫 data/<pid>/literature、EvidenceSegment 與 LLM task，結果回到 Literature UI。
# 檔案路徑: app/core_pro/literature/literature_bflow.py
# 產生時間: 2026-07-04 21:10 +08:00
# 版本: v0.4（Round 3：按「停止」後還沒開始的翻譯不做，狀態回到排入前）
# 模組定位:
#   Flow B translation/reflow route adapter and runtime helpers.
# 主要責任: 組裝 Flow B runtime dependencies、翻譯與 job config，讓 route/CLI 共用同一執行路徑。
#   1. 驗證 Flow A 產物是否可供 Flow B 翻譯。
#   2. 排程 local/subprocess translation worker。
#   3. 產生 reflow artifact 並寫入狀態與事件紀錄。
# 維護提醒:
#   - 讀取既有 artifact 時相容 legacy literature layout；寫入仍維持現有 canonical layout。
#   - 不在此處重建 Paper PK 或改變 Flow A/B 狀態機。

import contextvars
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable

from app.core_pro.storage_layout import resolve_literature_paper_dir

# 伺服器絕對路徑（兩段以上；POSIX 或 Windows 磁碟機）。診斷快照只留最後一段檔名（R7 安全輪 e）。
_ABS_SERVER_PATH = re.compile(r"(?<![\w.~:/\\-])(?:/|[A-Za-z]:[\\/]+)(?:[^\s/\\\"'<>|:]+[\\/]+)+[^\s/\\\"'<>|:]*")


def _redact_server_paths(text: Any) -> str:
    """把伺服器絕對路徑縮成「…/檔名」：一般成員看得到是哪個檔，看不到伺服器的目錄配置。"""
    def _short(match):
        tail = re.split(r"[\\/]+", match.group(0).rstrip("/\\"))[-1]
        return "…/" + tail

    return _ABS_SERVER_PATH.sub(_short, str(text or ""))


@contextmanager
def _shared_component_scope():
    """共用元件（翻譯模型單例、執行緒池）的日誌不屬於任何專案，標成 [pid=-]（app/log_provenance.global_scope）。"""
    try:
        from app.log_provenance import global_scope
    except Exception:
        yield
        return
    with global_scope():
        yield


def _paper_dir(data_root: str, pid: str, paper_id: str, for_write: bool = False) -> str:
    return resolve_literature_paper_dir(
        data_root,
        pid,
        paper_id,
        for_write=for_write,
        migrate_legacy=True,
    )


def _paper_dir_candidates(data_root: str, safe_join_under: Callable[..., str], pid: str, paper_id: str) -> list[str]:
    primary = _paper_dir(data_root, pid, paper_id, for_write=False)
    candidates = [primary]
    try:
        legacy_dir = safe_join_under(safe_join_under(data_root, pid), paper_id)
    except Exception:
        legacy_dir = ""
    if legacy_dir and legacy_dir not in candidates:
        candidates.append(legacy_dir)
    return candidates


def _first_existing_candidate(safe_join_under: Callable[..., str], base_dirs: list[str], *parts: str) -> str:
    fallback = ""
    for base_dir in base_dirs:
        candidate = safe_join_under(base_dir, *parts)
        if not fallback:
            fallback = candidate
        if os.path.exists(candidate):
            return candidate
    return fallback


def _flowb_input_paths(deps: Any, pid: str, paper_id: str, *, primary_dir: str = "") -> dict[str, str]:
    candidates = [primary_dir] if primary_dir else []
    for item in _paper_dir_candidates(deps.DATA_ROOT, deps.safe_join_under, pid, paper_id):
        if item and item not in candidates:
            candidates.append(item)

    fusion_input = _first_existing_candidate(
        deps.safe_join_under,
        candidates,
        "05_interprets",
        "fusion",
        "full_text.json",
    )
    summary_input = _first_existing_candidate(
        deps.safe_join_under,
        candidates,
        "05_interprets",
        "summary.json",
    )

    existing_trans_candidates = [
        ("06_translates", "fusion", "full_text_trans.json"),
        ("05_interprets", "fusion", "full_text_trans.json"),
        ("05_interprets", "full_text_trans.json"),
    ]
    existing_trans_output = ""
    for parts in existing_trans_candidates:
        existing_trans_output = _first_existing_candidate(deps.safe_join_under, candidates, *parts)
        if existing_trans_output and os.path.exists(existing_trans_output):
            break
    if existing_trans_output and not os.path.exists(existing_trans_output):
        existing_trans_output = ""

    return {
        "fusion_input": fusion_input,
        "summary_input": summary_input,
        "existing_trans_output": existing_trans_output,
    }


def _mirror_reflow_to_legacy_if_needed(deps: Any, pid: str, paper_id: str, reflow_path: str, trans_input: str) -> str:
    if not reflow_path or not trans_input or not os.path.exists(reflow_path):
        return ""
    try:
        legacy_dir = deps.safe_join_under(deps.safe_join_under(deps.DATA_ROOT, pid), paper_id)
        if not os.path.isdir(legacy_dir):
            return ""
        legacy_abs = os.path.normcase(os.path.abspath(legacy_dir))
        trans_abs = os.path.normcase(os.path.abspath(trans_input))
        if os.path.commonpath([legacy_abs, trans_abs]) != legacy_abs:
            return ""
        legacy_reflow_dir = deps.safe_join_under(legacy_dir, "06_translates", "reflow")
        os.makedirs(legacy_reflow_dir, exist_ok=True)
        legacy_reflow_path = deps.safe_join_under(legacy_reflow_dir, "semantic_sections.json")
        if os.path.normcase(os.path.abspath(legacy_reflow_path)) == os.path.normcase(os.path.abspath(reflow_path)):
            return ""
        shutil.copyfile(reflow_path, legacy_reflow_path)
        source_document_flow = deps.safe_join_under(os.path.dirname(reflow_path), "document_flow.json")
        if os.path.exists(source_document_flow):
            shutil.copyfile(
                source_document_flow,
                deps.safe_join_under(legacy_reflow_dir, "document_flow.json"),
            )
        return legacy_reflow_path
    except Exception:
        return ""


def _copy_existing_file_if_missing(source_path: str, target_path: str) -> str:
    try:
        if not source_path or not target_path or not os.path.exists(source_path):
            return ""
        if os.path.normcase(os.path.abspath(source_path)) == os.path.normcase(os.path.abspath(target_path)):
            return target_path
        if os.path.exists(target_path):
            return target_path
        os.makedirs(os.path.dirname(target_path), exist_ok=True)
        shutil.copyfile(source_path, target_path)
        return target_path
    except Exception:
        return ""


@dataclass
class FlowBRouteDeps:
    request: Any
    jsonify: Callable[..., Any]
    current_app: Any
    logger: Any
    db: Any
    Paper: Any
    BadRequest: Any
    DATA_ROOT: str
    FLOWB_SUBPROCESS_ENABLED: bool
    FLOWB_TIMEOUT_SEC: int
    cap_worker_count: Callable[[int], int]
    safe_join_under: Callable[..., str]
    load_json_locked: Callable[..., Any]
    _normalize_literature_pid: Callable[[Any], str]
    _safe_paper_id: Callable[[Any], str]
    _dedupe_keep_order: Callable[[Any], list]
    _new_run_id: Callable[[str, str, str], str]
    _write_job_config: Callable[..., str]
    _append_flow_event: Callable[..., None]
    _update_paper_status: Callable[..., None]
    _flowb_read_bool_env: Callable[..., bool]
    _flowb_compute_fusion_quality_metrics: Callable[[dict], dict]
    _generate_flowb_reflow_artifact: Callable[..., tuple]
    _flowb_is_ready_generation_mode: Callable[[str], bool]
    _flowb_read_ready_generation_modes: Callable[[], set]
    _run_flowb_subprocess: Callable[..., tuple]
    _to_bool: Callable[..., bool]
    _get_flowb_executor: Callable[[], Any]
    get_nllb_translator: Callable[[], Any]


def run_translation_impl(deps: FlowBRouteDeps):
    """
    Flow B: slim translation lane (mapped to Task4/Task5 ecosystem).
    不直接綁定 LITE 的 task 編號，避免兩邊語意混用。
    """
    data = deps.request.get_json(silent=True) or {}
    pid = deps._normalize_literature_pid(data.get("pid"))
    paper_ids = data.get("paper_ids", [])

    # 使用者選的翻譯引擎。normalize 過才往下傳——這個值最後會變成子行程的
    # 命令列參數，不正規化等於讓請求內容直接進 argv。
    from app.core_pro.literature.literature_translator import (
        normalize_engine, get_translator,
    )
    engine = normalize_engine(data.get("engine"))

    if not pid:
        return deps.jsonify({"status": "error", "message": "Invalid pid"}), 404
    if not paper_ids:
        return deps.jsonify({"status": "error", "message": "No papers selected"}), 400

    # 指定引擎時先確認它真的能用，不要讓使用者等兩小時才發現引擎沒裝起來。
    if engine != "auto":
        try:
            with _shared_component_scope():
                ok_engine, why = get_translator().engine_available(engine)
        except Exception as e:
            ok_engine, why = False, str(e)
        if not ok_engine:
            return deps.jsonify({
                "status": "error",
                "message": f"翻譯引擎「{engine}」目前不可用：{why}",
            }), 400
    try:
        paper_ids = [deps._safe_paper_id(p) for p in paper_ids]
        paper_ids = deps._dedupe_keep_order(paper_ids)
    except deps.BadRequest:
        return deps.jsonify({"status": "error", "message": "Invalid paper_id in request"}), 400

    if not deps.FLOWB_SUBPROCESS_ENABLED:
        with _shared_component_scope():
            translator_ready = deps.get_nllb_translator() is not None
    else:
        translator_ready = True
    if not translator_ready:
        return deps.jsonify({"status": "error", "message": "Flow B translator unavailable"}), 503

    requested_workers = max(1, int(os.environ.get("LITERATURE_MAX_WORKERS", "1")))
    flowb_workers_effective = deps.cap_worker_count(requested_workers)

    queued_ids = []
    run_ids = {}
    flow_a_not_ready = []
    busy_ids = []
    prior_status = {}
    queued_at = time.time()   # Round 3 U5：之後按「停止」的話，還沒開始的翻譯不做

    for pid_paper in paper_ids:
        paper_row = deps.Paper.query.filter_by(paper_id=pid_paper, pid=pid).first()
        status = (paper_row.interpretation_status or "").lower() if paper_row else ""
        if status in {"processing_b", "translating_local", "judging_llm"}:
            updated = paper_row.updated_at if paper_row else None
            age_sec = None
            if isinstance(updated, datetime):
                if updated.tzinfo is not None:
                    updated = updated.astimezone(timezone.utc).replace(tzinfo=None)
                age_sec = (datetime.utcnow() - updated).total_seconds()
            if age_sec is not None and age_sec < 30:
                busy_ids.append(pid_paper)
                continue

        paper_dir = _paper_dir(deps.DATA_ROOT, pid, pid_paper, for_write=False)
        input_paths = _flowb_input_paths(deps, pid, pid_paper, primary_dir=paper_dir)
        fusion_input = input_paths["fusion_input"]
        summary_input = input_paths["summary_input"]
        # summary.json is optional for Flow B; reflow can still proceed with bilingual content only.
        if not os.path.exists(fusion_input):
            flow_a_not_ready.append(pid_paper)
            continue

        queued_ids.append(pid_paper)
        prior_status[pid_paper] = (paper_row.interpretation_status if paper_row else "") or "gold_ready"
        run_id = deps._new_run_id("flow_b", pid, pid_paper)
        run_ids[pid_paper] = run_id
        deps._write_job_config(pid, pid_paper, flow="flow_b", run_id=run_id)
        deps._append_flow_event(
            pid,
            pid_paper,
            flow="flow_b",
            event="queued",
            run_id=run_id,
            status="processing_B",
            message="Flow B queued: translation pending",
            extra={
                "flowb_subprocess_enabled": deps.FLOWB_SUBPROCESS_ENABLED,
                "flowb_timeout_sec": deps.FLOWB_TIMEOUT_SEC,
                "flowb_workers_effective": flowb_workers_effective,
            },
        )
        deps._update_paper_status(pid, pid_paper, "processing_B", f"Flow B queued: translation pending [run_id={run_id}]")

    if not queued_ids:
        return deps.jsonify(
            {
                "status": "error",
                "message": "No papers queued for Flow B.",
                "details": {
                    "busy": busy_ids,
                    "flow_a_not_ready": flow_a_not_ready,
                },
            }
        ), 409

    app = deps.current_app._get_current_object()

    def _translation_worker(target_pid, target_paper_id, target_run_id, app_obj):
        """薄殼：在全新的空 contextvars.Context 裡掛上 LLM 用量／日誌出處歸屬，實際工作在 _translation_worker_body。

        [usage] 翻譯若落到 Gemini（超長文本會走雲端而非本機 NLLB）也要記到
        這一篇帳上，否則使用者看到的成本會少算。
        這些 worker 跑在 ThreadPoolExecutor 的池化執行緒上，執行緒會被重複使用。
        llm_usage.run_in_context 每個工作都從空的 context 開始、結束就丟掉：
        看不到上一個工作（別的專案）留下的歸屬或繼承來的請求 context，也不會留給下一個工作（R7 安全輪 a）。
        finally 仍清除這條執行緒自己的 context：別的元件若在這條池化執行緒上 set_context 後沒清，
        之後在這條執行緒上沒有歸屬的工作也不會沿用那個專案。
        """
        try:
            from app.llm_service.llm_usage import clear_context, run_in_context
        except Exception:
            return contextvars.Context().run(
                _translation_worker_body, target_pid, target_paper_id, target_run_id, app_obj
            )
        try:
            return run_in_context(
                target_pid, target_paper_id,
                _translation_worker_body, target_pid, target_paper_id, target_run_id, app_obj,
            )
        finally:
            clear_context()

    def _translation_worker_body(target_pid, target_paper_id, target_run_id, app_obj):
        with app_obj.app_context():
            run_id = str(target_run_id or "")
            pid_paper = str(target_paper_id or "")
            from app.core_pro.literature import literature_stop
            if literature_stop.stop_requested(target_pid, queued_at):
                # 還沒開始就被停止：回到排入前的狀態，不產生任何翻譯產物。
                deps._update_paper_status(target_pid, pid_paper, prior_status.get(pid_paper) or "gold_ready",
                                          "已停止：使用者按了停止，這篇尚未翻譯")
                deps._append_flow_event(target_pid, pid_paper, flow="flow_b", event="cancelled", run_id=run_id,
                                        status="cancelled", message="stopped by user before start")
                return
            trans_output = ""
            try:
                started_ts = time.time()
                paper_dir = _paper_dir(deps.DATA_ROOT, target_pid, pid_paper, for_write=True)
                input_paths = _flowb_input_paths(deps, target_pid, pid_paper, primary_dir=paper_dir)
                fusion_input = input_paths["fusion_input"]
                summary_input = input_paths["summary_input"]
                existing_trans_output = input_paths["existing_trans_output"]
                canonical_fusion_input = deps.safe_join_under(
                    paper_dir,
                    "05_interprets",
                    "fusion",
                    "full_text.json",
                )
                canonical_summary_input = deps.safe_join_under(paper_dir, "05_interprets", "summary.json")
                mirrored_fusion_input = _copy_existing_file_if_missing(fusion_input, canonical_fusion_input)
                mirrored_summary_input = _copy_existing_file_if_missing(summary_input, canonical_summary_input)
                if mirrored_fusion_input:
                    fusion_input = mirrored_fusion_input
                if mirrored_summary_input:
                    summary_input = mirrored_summary_input
                if not os.path.exists(fusion_input):
                    deps._append_flow_event(
                        target_pid,
                        pid_paper,
                        flow="flow_b",
                        event="failed",
                        run_id=run_id,
                        status=deps.Paper.STATUS_FAILED,
                        message="Flow B requires Flow A full_text.json",
                    )
                    deps._update_paper_status(
                        target_pid,
                        pid_paper,
                        deps.Paper.STATUS_FAILED,
                        f"Flow B requires Flow A full_text.json [run_id={run_id}]",
                    )
                    return

                quality_gate_enabled = deps._flowb_read_bool_env("LITERATURE_FLOWB_QUALITY_GATE_ENABLED", True)
                if quality_gate_enabled:
                    fusion_payload = deps.load_json_locked(fusion_input, {})
                    quality = deps._flowb_compute_fusion_quality_metrics(fusion_payload)
                    if quality.get("low_quality"):
                        reasons = quality.get("reasons") if isinstance(quality.get("reasons"), list) else []
                        reason_text = "; ".join(str(x) for x in reasons if str(x).strip())[:260]
                        reason_msg = (
                            "Flow B quality gate blocked: OCR block granularity too low; "
                            "please rerun Flow A OCR/Fix before Flow B."
                            + (f" ({reason_text})" if reason_text else "")
                        )
                        deps._append_flow_event(
                            target_pid,
                            pid_paper,
                            flow="flow_b",
                            event="quality_blocked",
                            run_id=run_id,
                            status=deps.Paper.STATUS_FAILED,
                            message=reason_msg,
                            extra={"quality_gate": quality},
                        )
                        deps._update_paper_status(
                            target_pid,
                            pid_paper,
                            deps.Paper.STATUS_FAILED,
                            f"{reason_msg} [run_id={run_id}]",
                        )
                        return

                trans_dir = deps.safe_join_under(paper_dir, "06_translates", "fusion")
                os.makedirs(trans_dir, exist_ok=True)
                trans_output = deps.safe_join_under(trans_dir, "full_text_trans.json")
                jobs_dir = deps.safe_join_under(paper_dir, "_jobs")
                os.makedirs(jobs_dir, exist_ok=True)
                result_path = deps.safe_join_under(jobs_dir, "flow_b_result.json")

                # Guard: 若已存在含 content_zh 的翻譯檔，跳過翻譯避免覆蓋好的結果
                fast_path_trans_output = existing_trans_output if existing_trans_output else trans_output
                if os.path.exists(fast_path_trans_output):
                    try:
                        with open(fast_path_trans_output, "r", encoding="utf-8") as _tf:
                            _existing = json.load(_tf)
                        _has_zh = any(
                            isinstance(b, dict) and str(b.get("content_zh", "")).strip()
                            for p in _existing.get("content", [])
                            for b in (p.get("blocks", []) if isinstance(p, dict) else [])
                        )
                        if _has_zh:
                            canonical_fast_path = fast_path_trans_output
                            canonical_copy_path = ""
                            if os.path.normcase(os.path.abspath(fast_path_trans_output)) != os.path.normcase(os.path.abspath(trans_output)):
                                try:
                                    os.makedirs(os.path.dirname(trans_output), exist_ok=True)
                                    if not os.path.exists(trans_output):
                                        shutil.copyfile(fast_path_trans_output, trans_output)
                                        canonical_copy_path = trans_output
                                    canonical_fast_path = trans_output
                                except Exception as copy_err:
                                    deps.logger.warning(
                                        "[FlowB] %s/%s: failed to mirror bilingual output to canonical path: %s",
                                        target_pid,
                                        pid_paper,
                                        copy_err,
                                    )
                            deps.logger.info(
                                "[FlowB] %s/%s: trans output already has content_zh, skipping re-translate",
                                target_pid,
                                pid_paper,
                            )
                            reflow_ok, reflow_err, reflow_path, reflow_generation_mode = deps._generate_flowb_reflow_artifact(
                                pid=target_pid,
                                paper_id=pid_paper,
                                fusion_input=fusion_input,
                                trans_output=canonical_fast_path,
                                summary_input=summary_input,
                            )
                            legacy_reflow_path = _mirror_reflow_to_legacy_if_needed(
                                deps,
                                target_pid,
                                pid_paper,
                                reflow_path,
                                fast_path_trans_output,
                            )
                            llm_ready = bool(reflow_ok and deps._flowb_is_ready_generation_mode(reflow_generation_mode))
                            deps._append_flow_event(
                                target_pid,
                                pid_paper,
                                flow="flow_b",
                                event="reflow_ready" if llm_ready else "reflow_warning",
                                run_id=run_id,
                                status="ready_B" if llm_ready else deps.Paper.STATUS_FAILED,
                                message=(
                                    (
                                        "Flow B reflow generated from existing bilingual output"
                                        + (f" (note: {reflow_err})" if reflow_err else "")
                                    )
                                    if llm_ready
                                    else (
                                        "Flow B existing bilingual output is not LLM-reflow-ready: "
                                        f"mode={reflow_generation_mode or 'unknown'}; {reflow_err}"
                                    )
                                ),
                                extra={
                                    "bilingual_input": canonical_fast_path,
                                    "legacy_bilingual_input": fast_path_trans_output if fast_path_trans_output != canonical_fast_path else "",
                                    "canonical_bilingual_output": canonical_copy_path,
                                    "reflow_output": reflow_path,
                                    "legacy_reflow_output": legacy_reflow_path,
                                    "generation_mode": reflow_generation_mode,
                                    "generation_note": reflow_err if reflow_ok else "",
                                },
                            )
                            if llm_ready:
                                deps._update_paper_status(
                                    target_pid,
                                    pid_paper,
                                    "ready_B",
                                    f"Flow B ready: bilingual output already exists [run_id={run_id}]",
                                )
                            else:
                                fail_reason = (
                                    "Flow B requires LLM reflow-ready output; got mode="
                                    f"{reflow_generation_mode or 'unknown'}"
                                )
                                deps._update_paper_status(
                                    target_pid,
                                    pid_paper,
                                    deps.Paper.STATUS_FAILED,
                                    f"{fail_reason} [run_id={run_id}]",
                                )
                            return
                    except Exception as trans_exist_err:
                        deps.logger.warning(
                            "[FlowB] %s/%s: existing-trans fast path failed: %s",
                            target_pid,
                            pid_paper,
                            trans_exist_err,
                        )
                        # [Fix] 讀取失敗但輸出檔案已存在：保守回寫 ready_B，避免重複翻譯覆蓋好的結果
                        if os.path.exists(fast_path_trans_output):
                            deps._append_flow_event(
                                target_pid,
                                pid_paper,
                                flow="flow_b",
                                event="reflow_warning",
                                run_id=run_id,
                                status=deps.Paper.STATUS_FAILED,
                                message=f"Flow B fast-path skipped due to read/reflow error: {trans_exist_err}",
                            )
                            deps.logger.warning(
                                "[FlowB] %s/%s: trans file exists but unreadable, marking failed for strict-ready",
                                target_pid,
                                pid_paper,
                            )
                            deps._update_paper_status(
                                target_pid,
                                pid_paper,
                                deps.Paper.STATUS_FAILED,
                                f"Flow B strict-ready blocked: existing trans file unreadable [run_id={run_id}]",
                            )
                            return
                        # 讀取失敗且檔案不存在：繼續正常翻譯流程

                deps._append_flow_event(
                    target_pid,
                    pid_paper,
                    flow="flow_b",
                    event="start",
                    run_id=run_id,
                    status="translating_local",
                    message="Flow B running: slim translation engine",
                    extra={"flowb_workers_effective": flowb_workers_effective},
                )

                deps._update_paper_status(
                    target_pid,
                    pid_paper,
                    "translating_local",
                    f"Flow B running: slim translation engine [run_id={run_id}]",
                )

                if deps.FLOWB_SUBPROCESS_ENABLED:
                    ok, err_msg, payload = deps._run_flowb_subprocess(
                        pid=target_pid,
                        paper_id=pid_paper,
                        fusion_input=fusion_input,
                        trans_output=trans_output,
                        result_path=result_path,
                        engine=engine,
                    )
                    deps._append_flow_event(
                        target_pid,
                        pid_paper,
                        flow="flow_b",
                        event="subprocess_result",
                        run_id=run_id,
                        status="translating_local",
                        message="Flow B subprocess completed",
                        extra={
                            "ok": ok,
                            "error": err_msg,
                            "payload": payload,
                        },
                    )
                else:
                    try:
                        from app.core_pro.literature.literature_translator import TranslationContext
                    except Exception as e:
                        deps._append_flow_event(
                            target_pid,
                            pid_paper,
                            flow="flow_b",
                            event="failed",
                            run_id=run_id,
                            status=deps.Paper.STATUS_FAILED,
                            message=f"Flow B translator import error: {e}",
                        )
                        deps._update_paper_status(
                            target_pid,
                            pid_paper,
                            deps.Paper.STATUS_FAILED,
                            f"Flow B translator import error: {e} [run_id={run_id}]",
                        )
                        return

                    with _shared_component_scope():
                        local_translator = deps.get_nllb_translator()
                    if local_translator is None:
                        deps._append_flow_event(
                            target_pid,
                            pid_paper,
                            flow="flow_b",
                            event="failed",
                            run_id=run_id,
                            status=deps.Paper.STATUS_FAILED,
                            message="Flow B translator unavailable",
                        )
                        deps._update_paper_status(
                            target_pid,
                            pid_paper,
                            deps.Paper.STATUS_FAILED,
                            f"Flow B translator unavailable [run_id={run_id}]",
                        )
                        return

                    ok = bool(local_translator.translate_file(
                        fusion_input, trans_output,
                        TranslationContext.LITERATURE_BATCH, engine))
                    err_msg = "" if ok else "translator returned false"
                    deps._append_flow_event(
                        target_pid,
                        pid_paper,
                        flow="flow_b",
                        event="direct_result",
                        run_id=run_id,
                        status="translating_local",
                        message="Flow B direct translator finished",
                        extra={"ok": ok, "error": err_msg},
                    )

                deps._update_paper_status(
                    target_pid,
                    pid_paper,
                    "judging_llm",
                    f"Flow B finalizing bilingual artifacts [run_id={run_id}]",
                )
                if ok and os.path.exists(trans_output):
                    reflow_ok, reflow_err, reflow_path, reflow_generation_mode = deps._generate_flowb_reflow_artifact(
                        pid=target_pid,
                        paper_id=pid_paper,
                        fusion_input=fusion_input,
                        trans_output=trans_output,
                        summary_input=summary_input,
                    )
                    llm_ready = bool(reflow_ok and deps._flowb_is_ready_generation_mode(reflow_generation_mode))
                    if llm_ready:
                        deps._append_flow_event(
                            target_pid,
                            pid_paper,
                            flow="flow_b",
                            event="reflow_ready",
                            run_id=run_id,
                            status="judging_llm",
                            message=(
                                "Flow B semantic reflow generated"
                                + (f" (note: {reflow_err})" if reflow_err else "")
                            ),
                            extra={
                                "reflow_output": reflow_path,
                                "generation_mode": reflow_generation_mode,
                                "generation_note": reflow_err if reflow_ok else "",
                            },
                        )
                    else:
                        deps._append_flow_event(
                            target_pid,
                            pid_paper,
                            flow="flow_b",
                            event="reflow_warning",
                            run_id=run_id,
                            status=deps.Paper.STATUS_FAILED,
                            message=(
                                "Flow B semantic reflow not LLM-ready: "
                                f"mode={reflow_generation_mode or 'unknown'}; {reflow_err}"
                            ),
                            extra={
                                "reflow_output": reflow_path,
                                "generation_mode": reflow_generation_mode,
                            },
                        )
                    elapsed_sec = round(time.time() - started_ts, 3)
                    deps._append_flow_event(
                        target_pid,
                        pid_paper,
                        flow="flow_b",
                        event="completed" if llm_ready else "failed",
                        run_id=run_id,
                        status="ready_B" if llm_ready else deps.Paper.STATUS_FAILED,
                        message=(
                            "Flow B ready: bilingual output generated"
                            if llm_ready
                            else "Flow B failed strict-ready gate: bilingual output exists but LLM reflow not ready"
                        ),
                        extra={
                            "elapsed_sec": elapsed_sec,
                            "output": trans_output,
                            "reflow_output": reflow_path if reflow_ok else "",
                        },
                    )
                    if llm_ready:
                        deps._update_paper_status(
                            target_pid,
                            pid_paper,
                            "ready_B",
                            f"Flow B ready: bilingual output generated [run_id={run_id}]",
                        )
                    else:
                        deps._update_paper_status(
                            target_pid,
                            pid_paper,
                            deps.Paper.STATUS_FAILED,
                            (
                                "Flow B strict-ready gate failed: expected LLM reflow mode in "
                                f"{','.join(sorted(deps._flowb_read_ready_generation_modes()))}, got "
                                f"{reflow_generation_mode or 'unknown'} [run_id={run_id}]"
                            ),
                        )
                else:
                    final_err = err_msg if "err_msg" in locals() and err_msg else "Flow B finished without bilingual output"
                    deps._append_flow_event(
                        target_pid,
                        pid_paper,
                        flow="flow_b",
                        event="failed",
                        run_id=run_id,
                        status=deps.Paper.STATUS_FAILED,
                        message=final_err,
                        extra={"output": trans_output},
                    )
                    deps._update_paper_status(
                        target_pid,
                        pid_paper,
                        deps.Paper.STATUS_FAILED,
                        f"{final_err} [run_id={run_id}]",
                    )
            except Exception as e:
                deps.logger.error("Flow B translation error for %s/%s: %s", target_pid, pid_paper, e)
                deps._append_flow_event(
                    target_pid,
                    pid_paper,
                    flow="flow_b",
                    event="exception",
                    run_id=run_id,
                    status=deps.Paper.STATUS_FAILED,
                    message=f"Flow B translation error: {e}",
                )
                deps._update_paper_status(
                    target_pid,
                    pid_paper,
                    deps.Paper.STATUS_FAILED,
                    f"Flow B translation error: {e} [run_id={run_id}]",
                )
            finally:
                try:
                    deps.db.session.remove()
                except Exception:
                    pass

    use_direct_thread = deps._to_bool(
        os.environ.get("LITERATURE_USE_DIRECT_THREAD"),
        deps._to_bool(os.environ.get("FLASK_DEBUG"), True),
    )
    if use_direct_thread:
        for pid_paper in queued_ids:
            run_id = str(run_ids.get(pid_paper, "") or "")
            threading.Thread(
                target=_translation_worker,
                args=(pid, pid_paper, run_id, app),
                daemon=True,
                name=f"literature-flowb-{pid}-{pid_paper}-{int(time.time())}",
            ).start()
    else:
        with _shared_component_scope():
            executor = deps._get_flowb_executor()
        for pid_paper in queued_ids:
            run_id = str(run_ids.get(pid_paper, "") or "")
            executor.submit(_translation_worker, pid, pid_paper, run_id, app)

    return deps.jsonify(
        {
            "status": "success",
            "message": f"Flow B initiated. queued={len(queued_ids)}",
            "details": {
                "queued": queued_ids,
                "run_ids": run_ids,
                "busy": busy_ids,
                "flow_a_not_ready": flow_a_not_ready,
                "flowb_workers_effective": flowb_workers_effective,
            },
        }
    )


@dataclass
class FlowBRuntimeDeps:
    DATA_ROOT: str
    BASE_DIR: str
    FLOWB_TIMEOUT_SEC: int
    FLOWB_SUBPROCESS_ENABLED: bool
    Paper: Any
    cap_worker_count: Callable[[int], int]
    get_cpu_limit_info: Callable[[], Any]
    _now_str: Callable[[], str]
    safe_join_under: Callable[..., str]
    _runtime_log_file_path: Callable[[], str]
    _tail_text_file: Callable[..., list]
    logger: Any


def build_job_config(deps: FlowBRuntimeDeps, flow: str, pid: str, paper_id: str, run_id: str = "") -> dict:
    requested_workers = max(1, int(os.environ.get("LITERATURE_MAX_WORKERS", "1")))
    effective_workers = deps.cap_worker_count(requested_workers)
    return {
        "flow": str(flow or ""),
        "pid": str(pid or ""),
        "paper_id": str(paper_id or ""),
        "run_id": str(run_id or ""),
        "created_at": deps._now_str(),
        "runtime": {
            "cpu_limit": deps.get_cpu_limit_info(),
            "flowa_workers_requested": requested_workers,
            "flowa_workers_effective": effective_workers,
            "flowb_workers_effective": effective_workers,
            "flowb_subprocess_enabled": deps.FLOWB_SUBPROCESS_ENABLED,
            "flowb_timeout_sec": deps.FLOWB_TIMEOUT_SEC,
        },
        "flow_b": {
            "nllb_mode": os.environ.get("LECTURE_NLLB_MODE", "hybrid"),
            "judge_mode": os.environ.get("LECTURE_LLM_JUDGE_MODE", "bus"),
            "llm_prompt_version": os.environ.get("LECTURE_LLM_PROMPT_VERSION", "judge_prompt_v1"),
        },
    }


def write_job_config(deps: FlowBRuntimeDeps, pid: str, paper_id: str, flow: str, run_id: str = "") -> str:
    try:
        payload = build_job_config(deps=deps, flow=flow, pid=pid, paper_id=paper_id, run_id=run_id)
        paper_dir = _paper_dir(deps.DATA_ROOT, pid, paper_id, for_write=True)
        job_dir = deps.safe_join_under(paper_dir, "_jobs")
        os.makedirs(job_dir, exist_ok=True)
        path = deps.safe_join_under(job_dir, f"{flow}_job_config.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return path
    except Exception as e:
        deps.logger.warning("[JobConfig] failed to write %s config for %s/%s: %s", flow, pid, paper_id, e)
        return ""


def append_flow_event(
    deps: FlowBRuntimeDeps,
    pid: str,
    paper_id: str,
    flow: str,
    event: str,
    run_id: str = "",
    status: str = "",
    message: str = "",
    extra: dict | None = None,
) -> None:
    try:
        paper_dir = _paper_dir(deps.DATA_ROOT, pid, paper_id, for_write=True)
        job_dir = deps.safe_join_under(paper_dir, "_jobs")
        os.makedirs(job_dir, exist_ok=True)
        path = deps.safe_join_under(job_dir, f"{flow}_events.jsonl")
        payload = {
            "ts": deps._now_str(),
            "pid": pid,
            "paper_id": paper_id,
            "flow": flow,
            "event": event,
            "run_id": run_id,
            "status": status,
            "message": message,
            "process_id": os.getpid(),
            "thread": threading.current_thread().name,
        }
        if isinstance(extra, dict) and extra:
            payload["extra"] = extra
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
    except Exception as e:
        deps.logger.warning("[FlowEvent] failed to append event for %s/%s: %s", pid, paper_id, e)


def run_flowb_subprocess(
    deps: FlowBRuntimeDeps,
    pid: str,
    paper_id: str,
    fusion_input: str,
    trans_output: str,
    result_path: str,
    engine: str = "auto",
) -> tuple[bool, str, dict]:
    try:
        if os.path.exists(result_path):
            os.remove(result_path)
    except Exception:
        pass

    cmd = [
        sys.executable,
        "-m",
        "app.core_pro.literature.literature_flowb_runner_cli",
        "--data-root",
        deps.DATA_ROOT,
        "--pid",
        pid,
        "--paper-id",
        paper_id,
        "--input-path",
        fusion_input,
        "--output-path",
        trans_output,
        "--result-path",
        result_path,
        "--engine",
        str(engine or "auto"),
    ]

    try:
        proc = subprocess.run(
            cmd,
            cwd=deps.BASE_DIR,
            env={**os.environ, "ROOTHINKS_LOG_PID": str(pid)},
            timeout=deps.FLOWB_TIMEOUT_SEC,
            capture_output=True,
            text=True,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, f"Flow B subprocess timeout > {deps.FLOWB_TIMEOUT_SEC}s", {"timeout": True}
    except Exception as e:
        return False, f"Flow B subprocess launch failed: {e}", {}

    if not os.path.exists(result_path):
        stderr = (proc.stderr or "").strip()
        stdout = (proc.stdout or "").strip()
        msg = f"Flow B subprocess exited (code={proc.returncode}) without result file"
        if stderr:
            msg += f"; stderr={stderr[:300]}"
        elif stdout:
            msg += f"; stdout={stdout[:300]}"
        return False, msg, {"returncode": proc.returncode}

    try:
        with open(result_path, "r", encoding="utf-8") as f:
            payload = json.load(f)
    except Exception as e:
        return False, f"Failed to load Flow B subprocess result: {e}", {}

    ok = bool(payload.get("ok"))
    if not ok:
        return False, str(payload.get("error") or "Flow B subprocess returned not-ok"), payload
    return True, "", payload


def flowb_debug_snapshot(deps: FlowBRuntimeDeps, pid: str, paper_id: str, log_lines: int = 160) -> dict:
    paper = deps.Paper.query.filter_by(pid=pid, paper_id=paper_id).first()
    now = datetime.utcnow()
    status_raw = (paper.interpretation_status or "") if paper else ""
    status = status_raw.lower()
    updated_at = paper.updated_at if paper else None
    age_sec = None
    if isinstance(updated_at, datetime):
        ts = updated_at
        if ts.tzinfo is not None:
            ts = ts.astimezone(timezone.utc).replace(tzinfo=None)
        age_sec = max(0.0, (now - ts).total_seconds())

    stale_sec = max(60, int(os.environ.get("LITERATURE_FLOWB_STALE_SEC", "7500")))
    is_busy = status in {"processing_b", "translating_local", "judging_llm"}
    is_stale = bool(is_busy and age_sec is not None and age_sec >= stale_sec)

    paper_dir = _paper_dir(deps.DATA_ROOT, pid, paper_id, for_write=False)
    summary_path = deps.safe_join_under(paper_dir, "05_interprets", "summary.json")
    fusion_path = deps.safe_join_under(paper_dir, "05_interprets", "fusion", "full_text.json")
    flowb_out = deps.safe_join_under(paper_dir, "06_translates", "fusion", "full_text_trans.json")
    flowb_trace = deps.safe_join_under(paper_dir, "06_translates", "trace", "translation_trace.json")
    nllb_dir = deps.safe_join_under(paper_dir, "06_translates", "nllb")
    judge_dir = deps.safe_join_under(paper_dir, "06_translates", "judge")
    jobs_dir = deps.safe_join_under(paper_dir, "_jobs")
    event_path = deps.safe_join_under(jobs_dir, "flow_b_events.jsonl")
    result_path = deps.safe_join_under(jobs_dir, "flow_b_result.json")

    def _stat(path: str) -> dict:
        if not os.path.exists(path):
            return {"exists": False}
        try:
            st = os.stat(path)
            return {
                "exists": True,
                "size": int(st.st_size),
                "mtime": datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            }
        except Exception:
            return {"exists": True}

    nllb_count = 0
    judge_count = 0
    try:
        if os.path.isdir(nllb_dir):
            nllb_count = len([f for f in os.listdir(nllb_dir) if f.endswith("_nllb.json")])
    except Exception:
        pass
    try:
        if os.path.isdir(judge_dir):
            judge_count = len([f for f in os.listdir(judge_dir) if f.endswith("_judged.json")])
    except Exception:
        pass

    runtime_log = deps._runtime_log_file_path()
    # 全站日誌混有所有專案的紀錄。只依每行的結構化出處欄位 [pid=…]（app/log_provenance.py）挑出本專案的行，
    # 不在訊息文字裡找 pid 子字串；沒有出處欄位的舊行、續行（traceback）與被切斷的第一行一律不給（fail closed）。
    # 出處是 [pid=-] 的行（全站、共用元件、混合專案）只有系統管理員能從 runtime_log_tail 讀到。
    from app.log_provenance import lines_for_project, read_tail_lines
    runtime_rows = read_tail_lines(runtime_log, lines=max(100, int(log_lines * 2)), max_bytes=512000)
    own_rows, untagged_rows = lines_for_project(runtime_rows, pid)
    filters = [paper_id.lower(), "flow b", "run_translation", "processing_b", "translating_local", "judging_llm"]
    runtime_hits = [row for row in own_rows if any(k in row.lower() for k in filters)]
    runtime_hits = [_redact_server_paths(row) for row in runtime_hits[-max(20, min(int(log_lines), 400)) :]]
    # 事件檔與 process_log 是本篇自己的資料，但含伺服器絕對路徑（輸出檔、子程序 stderr、模型快取）：只留檔名。
    events_tail = [
        _redact_server_paths(row)
        for row in deps._tail_text_file(event_path, lines=max(20, min(int(log_lines), 400)))
    ]

    return {
        "pid": pid,
        "paper_id": paper_id,
        "db": {
            "interpretation_status": status_raw,
            "process_status": (paper.process_status or "") if paper else "",
            "process_log": _redact_server_paths(paper.process_log or "") if paper else "",
            "updated_at": updated_at.isoformat() if isinstance(updated_at, datetime) else None,
            "age_sec": round(float(age_sec), 3) if age_sec is not None else None,
            "flowb_stale_sec": stale_sec,
            "is_busy": is_busy,
            "is_stale": is_stale,
        },
        "artifacts": {
            "summary": _stat(summary_path),
            "fusion_full_text": _stat(fusion_path),
            "flowb_output": _stat(flowb_out),
            "flowb_trace": _stat(flowb_trace),
            "flowb_result": _stat(result_path),
            "nllb_count": nllb_count,
            "judge_count": judge_count,
        },
        "events_tail": events_tail,
        "runtime_log": {
            # 伺服器檔案路徑不給一般成員。
            "tail_hits": runtime_hits,
            "untagged_lines_excluded": untagged_rows,
        },
    }
