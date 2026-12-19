# Roothinks source maintenance contract
# 檔案路徑: app/core_pro/workflow_status.py
# 版本: v1.2（20261219，Fix 8 r3e M2）：「寫論文」只有每一章都回報 100% 才算完成，存過全文只算進行中。
#       v1.1（20261211，Round 3 U4）：標籤與說明改成使用者看得懂的話（不再出現 Flow A/B、axes、cube），
#       文獻加上篩選進度（已篩 n/N、納入、排除）；投稿的下一步不再承諾尚未接線的版型產生。
# 模組定位: Roothinks 應用程式入口/共用控制層；組裝 Flask runtime 與各 Blueprint/service。
# 主要責任: 彙整 PAQ、Literature、Study 與 Manuscript 的實際產物，產生 Dashboard 可消費的工作流狀態。
# 維護邊界: 設定與共享狀態只能在既定初始化邊界改動；錯誤不得以表面成功掩蓋資料或授權不完整。
# 驗證: python -m pytest test/unit tests -q
import glob
import json
import os
from urllib.parse import quote

from app.core_pro.storage_layout import list_literature_papers
from app.security import safe_join_under


MODULE_ORDER = ("paq", "literature", "study", "manuscript", "submit")


def _base_pid(pid: str) -> str:
    value = str(pid or "").strip()
    return value[:-2] if value.endswith("-p") else value


def _formal_pid(pid: str) -> str:
    value = str(pid or "").strip()
    return value if value.endswith("-p") else f"{value}-p"


def _file_exists(path: str) -> bool:
    return bool(path and os.path.exists(path))


def _nonempty_file(path: str) -> bool:
    try:
        return os.path.isfile(path) and os.path.getsize(path) > 2
    except OSError:
        return False


def _count_files(root: str, pattern: str) -> int:
    if not os.path.isdir(root):
        return 0
    return len([p for p in glob.glob(os.path.join(root, pattern), recursive=True) if os.path.isfile(p)])


def _screening_counts(data_root: str, formal_pid: str) -> dict:
    """唯讀數 library.json 的篩選狀態；不取鎖、不建檔（狀態面板不得有副作用）。"""
    counts = {"candidate": 0, "included": 0, "excluded": 0}
    try:
        from app.services.literature_library import LiteratureLibrary

        path = LiteratureLibrary(data_root)._library_path(formal_pid, create_dir=False)
        if not os.path.isfile(path):
            return counts
        with open(path, "r", encoding="utf-8") as fh:
            entries = (json.load(fh) or {}).get("entries") or {}
        for entry in entries.values() if isinstance(entries, dict) else []:
            status = str((entry or {}).get("screening_status") or "candidate")
            if status in counts:
                counts[status] += 1
    except Exception:
        # 讀不到或格式不對：當成尚未篩選；狀態面板不能因此整頁失敗。
        pass
    return counts


def _module(key: str, *, label: str, status: str, done: int, total: int, detail: str, next_action: str, href: str):
    return {
        "key": key,
        "label": label,
        "status": status,
        "done": int(done or 0),
        "total": int(total or 0),
        "detail": detail,
        "next_action": next_action,
        "href": href,
    }


def build_workflow_status(data_root: str, pid: str, project=None, survey=None, section_progress=None) -> dict:
    """
    Read-only project workflow snapshot for the five major modules.

    This intentionally stays heuristic and file-based: it is a UX status surface,
    not an execution gate, and must not trigger OCR/translation/writing work.

    section_progress: 這個研究每一章作者回報的完成度（0～100；None＝還沒填），由呼叫端用
    load_section_progress() 讀。Fix 8（審查 r3e M2）：「寫論文」只有每一章都回報 100% 才算完成；
    存過全文稿只代表「進行中」（舊版存一次全文就顯示「寫論文 · 完成」）。
    """
    pid = str(pid or "").strip()
    base_pid = _base_pid(pid)
    formal_pid = _formal_pid(pid)
    data_root = os.path.abspath(data_root)

    # R7：舊版或損壞的 PAQ 問卷欄位可能不是預期型別（例如字串）；狀態面板只顯示進度，不能因此整頁 500。
    labels = getattr(survey, "axis_labels", None)
    labels = labels if isinstance(labels, dict) else {}
    tags = getattr(survey, "axis_tags", None)
    tags = tags if isinstance(tags, dict) else {}
    cube = getattr(survey, "cube_data", None)
    cube = cube if isinstance(cube, list) else []
    axes_done = sum(1 for value in labels.values() if str(value or "").strip())
    tag_count = sum(len(v) for v in tags.values() if isinstance(v, list))
    cube_count = len(cube) if isinstance(cube, list) else 0
    paq_ready = axes_done >= 3 and tag_count > 0 and cube_count > 0
    paq_status = "complete" if paq_ready else ("working" if axes_done or tag_count or cube_count else "empty")
    paq_next = "轉成正式研究" if paq_ready and not pid.endswith("-p") else "定好三個分類軸並生成研究立方體"

    paper_rows = list_literature_papers(data_root, formal_pid)
    flow_a_ready = 0
    flow_b_ready = 0
    for _paper_id, paper_dir, _kind in paper_rows:
        rec_dir = os.path.join(paper_dir, "03_recognizes")
        has_fixed = _count_files(rec_dir, "*_fixed.json") > 0
        has_summary = _nonempty_file(os.path.join(paper_dir, "05_interprets", "summary.json"))
        if has_fixed or has_summary:
            flow_a_ready += 1
        has_trans = _nonempty_file(os.path.join(paper_dir, "06_translates", "fusion", "full_text_trans.json"))
        has_legacy_trans = _nonempty_file(os.path.join(paper_dir, "05_interprets", "full_text_trans.json"))
        has_reflow = _nonempty_file(os.path.join(paper_dir, "06_translates", "reflow", "semantic_sections.json"))
        if (has_trans or has_legacy_trans) and has_reflow:
            flow_b_ready += 1
    paper_total = len(paper_rows)
    screening = _screening_counts(data_root, formal_pid)
    screened = screening["included"] + screening["excluded"]
    screen_total = screened + screening["candidate"]
    literature_ready = paper_total > 0 and flow_b_ready > 0
    literature_status = "complete" if paper_total and flow_b_ready == paper_total else (
        "working" if paper_total or screen_total or _file_exists(safe_join_under(data_root, formal_pid, "search_results.json")) else "empty"
    )

    study_root = safe_join_under(data_root, formal_pid, "study")
    matrix_history_count = _count_files(os.path.join(study_root, "matrix_history"), "*.json")
    latest_matrix = _nonempty_file(os.path.join(study_root, "latest_matrix.json"))
    note_ready = _nonempty_file(os.path.join(study_root, f"{formal_pid}_note.json"))
    study_ready = latest_matrix or matrix_history_count > 0 or note_ready
    study_status = "complete" if latest_matrix and note_ready else ("working" if study_ready else "empty")

    manuscript_root = safe_join_under(data_root, formal_pid, "manuscript")
    block_count = _count_files(os.path.join(manuscript_root, "block"), "**/*.json")
    paper_count = _count_files(os.path.join(manuscript_root, "paper"), "*.json")
    image_count = _count_files(os.path.join(manuscript_root, "image"), "*.*")
    manuscript_ready = block_count > 0 or paper_count > 0
    progress_values = [v for v in (section_progress or [])]
    sections_total = len(progress_values)
    sections_done = sum(1 for v in progress_values if isinstance(v, (int, float)) and v >= 100)
    sections_reported = sum(1 for v in progress_values if isinstance(v, (int, float)))
    manuscript_done = sections_total > 0 and sections_done == sections_total
    manuscript_status = "complete" if manuscript_done else (
        "working" if (manuscript_ready or sections_reported) else "empty")

    submit_root = safe_join_under(data_root, formal_pid, "submit")
    submit_artifact_count = _count_files(submit_root, "*.*")
    upstream_ready = sum([bool(paq_ready), bool(literature_ready), bool(study_ready), bool(manuscript_ready)])
    submit_status = "complete" if submit_artifact_count > 0 else ("ready" if manuscript_ready else "blocked")
    # 投稿版型產生器尚未接線（Submit 頁會照實說明）；下一步只指向已經能用的 Word 匯出。
    submit_next = "從撰寫頁匯出 Word 稿" if manuscript_ready else "先在撰寫頁保存草稿"

    q_pid = quote(pid)
    q_formal = quote(formal_pid)
    modules = {
        "paq": _module(
            "paq",
            label="定題目",
            status=paq_status,
            done=axes_done + (1 if cube_count else 0),
            total=4,
            detail=f"分類軸 {axes_done}/3，項目 {tag_count} 個，研究立方體 {cube_count} 格",
            next_action=paq_next,
            href=f"/paq?pid={q_pid}",
        ),
        "literature": _module(
            "literature",
            label="找文獻",
            status=literature_status,
            done=flow_b_ready,
            total=paper_total,
            detail=(f"已篩 {screened}/{screen_total}（納入 {screening['included']}、排除 {screening['excluded']}）；"
                    f"論文 {paper_total} 篇，已解析 {flow_a_ready}、已翻譯整理 {flow_b_ready}"),
            next_action=("搜尋或匯入文獻" if not (paper_total or screen_total)
                         else ("繼續篩選候選文獻" if screening["candidate"] else
                               ("上傳納入文獻的全文" if not paper_total else "完成全文翻譯與整理"))),
            href=f"/literature?pid={q_formal}",
        ),
        "study": _module(
            "study",
            label="讀文獻",
            status=study_status,
            done=matrix_history_count + (1 if note_ready else 0),
            total=max(2, matrix_history_count + 1),
            detail=f"比較表 {matrix_history_count} 份，研讀筆記{'已保存' if note_ready else '尚未保存'}",
            next_action="產生文獻比較表並保存筆記",
            href=f"/study/project/{q_formal}?pid={q_formal}",
        ),
        "manuscript": _module(
            "manuscript",
            label="寫論文",
            status=manuscript_status,
            done=sections_done,
            total=max(1, sections_total),
            detail=(f"章節草稿 {block_count} 份，全文稿 {paper_count} 份，圖片 {image_count} 張；"
                    f"回報完成的章節 {sections_done}/{sections_total}"),
            next_action=("各章節都已回報完成" if manuscript_done
                         else "起草各章節並保存全文；寫完的章節把完成度設成 100%"),
            href=f"/manuscript?pid={q_formal}",
        ),
        "submit": _module(
            "submit",
            label="投稿",
            status=submit_status,
            done=submit_artifact_count if submit_artifact_count else (1 if manuscript_ready else 0),
            total=5,
            detail=f"手稿{'已有草稿' if manuscript_ready else '尚無草稿'}，已輸出 {submit_artifact_count} 份",
            next_action=submit_next,
            href=f"/submit?pid={q_formal}",
        ),
    }

    return {
        "pid": pid,
        "base_pid": base_pid,
        "formal_pid": formal_pid,
        "project": {
            "name": (getattr(project, "name", "") or ""),
            "research_title": (getattr(project, "research_title", "") or ""),
            "status": (getattr(project, "status", "") or ""),
        },
        "order": list(MODULE_ORDER),
        "modules": modules,
    }


def load_section_progress(formal_pid: str):
    """讀這個正式研究每一章作者回報的完成度（照章節順序；沒填的是 None）。

    只讀：不初始化預設章節（_get_or_init_sections 會寫 DB，狀態面板不得有副作用）。
    還沒有章節設定時回空清單（＝「寫論文」不會被標成完成）。讀不到 DB 時也回空清單。
    """
    try:
        from app.core_pro.manuscript.model_section import ManuSectionConfig, ManuSectionProgress

        rows = (ManuSectionConfig.query.filter_by(pid=formal_pid)
                .order_by(ManuSectionConfig.order_index.asc()).all())
        stored = ManuSectionProgress.map_for_pid(formal_pid)
        return [stored.get(r.section_key) for r in rows]
    except Exception:
        return []
