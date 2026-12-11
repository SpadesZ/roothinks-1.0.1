# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_workflow_status_user_words.py
# 建立時間: 2026-12-11 +08:00；版本: v1.0（Round 3 U4／benchmark P0「內部名稱」「導覽列進度」）
# 模組定位: 專案進度（/api/project/workflow）給使用者看的字不得出現內部代號；文獻要帶篩選進度。
# 主要責任:
#   1. label/detail/next_action 不含 Flow A/B、axes、cube、Taxonomy、Manuscript 等內部或英文代號。
#   2. 文獻 detail 顯示「已篩 n/N（納入、排除）」，數字來自 library.json，且讀取不建任何檔案。
#   3. 投稿的下一步不再承諾尚未接線的版型產生器。
# 維護邊界: 只用 tmp_path 的合成資料；不碰 data/。
import json
import os
import re
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

INTERNAL = re.compile(r"Flow [AB]|\baxes\b|\bcube\b|Taxonomy|Manuscript|matrices|PAQ|單欄/雙欄", re.I)


def _status(tmp_path, pid="UW0001-p"):
    from app.core_pro.workflow_status import build_workflow_status

    survey = SimpleNamespace(axis_labels={"x": "方法", "y": "族群", "z": "層次"},
                             axis_tags={"x": ["A"]}, cube_data=[{"c": 1}])
    return build_workflow_status(str(tmp_path), pid, project=None, survey=survey)


def test_progress_texts_use_user_words_not_internal_codes(tmp_path):
    status = _status(tmp_path)
    for key, mod in status["modules"].items():
        for field in ("label", "detail", "next_action"):
            assert not INTERNAL.search(mod[field]), f"{key}.{field} 仍是內部代號：{mod[field]!r}"


def test_literature_progress_counts_screening_decisions(tmp_path):
    from app.services.literature_library import LiteratureLibrary

    pid = "UW0002-p"
    path = LiteratureLibrary(str(tmp_path))._library_path(pid, create_dir=True)
    entries = {f"lib-{i}": {"screening_status": s} for i, s in
               enumerate(["included", "included", "excluded", "candidate", "candidate", "candidate"])}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"entries": entries}, fh)
    before = sorted(os.listdir(os.path.dirname(path)))
    lit = _status(tmp_path, pid)["modules"]["literature"]
    assert "已篩 3/6" in lit["detail"], lit["detail"]
    assert "納入 2" in lit["detail"] and "排除 1" in lit["detail"], lit["detail"]
    assert lit["status"] == "working"
    assert lit["next_action"] == "繼續篩選候選文獻"
    assert sorted(os.listdir(os.path.dirname(path))) == before, "讀進度不得建立 lock 或其他檔案"


def test_submit_next_step_does_not_promise_the_unwired_exporter(tmp_path):
    pid = "UW0003-p"
    draft = tmp_path / pid / "manuscript" / "paper"
    draft.mkdir(parents=True)
    (draft / "full.json").write_text('{"text": "synthetic draft"}', encoding="utf-8")
    sub = _status(tmp_path, pid)["modules"]["submit"]
    assert sub["status"] == "ready"
    assert "版型" not in sub["next_action"], sub["next_action"]
