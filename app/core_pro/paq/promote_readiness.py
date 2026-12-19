# Roothinks source maintenance contract
# 檔案路徑: app/core_pro/paq/promote_readiness.py
# 建立時間: 2026-12-19；版本: v1.0（Fix 8／Round 3 審查 e M1）
# 模組定位: PAQ「定案並轉成正式研究」之前的資料檢查（純函式，不碰 DB、不讀檔）。
# 主要責任: 列出轉正前還缺什麼：三個分類軸都要有名稱、每個軸至少一個分類標籤。
#   轉正會把分類軸固定下來而且不能復原；空的分類軸轉正後「定題目」永遠不會完成
#   （workflow_status 要 3 個軸），使用者只能重開一個研究構想。所以前後端都要擋。
# 上下游: paq_routes.promote_project 呼叫；前端 paq_project.js 的 promoteMissingItems 用同一套規則與文字。
# 驗證: python -m pytest test/unit/test_paq_promote_needs_axes.py -q
from __future__ import annotations

AXES = ("x", "y", "z")
AXIS_NAMES = {"x": "X 軸", "y": "Y 軸", "z": "Z 軸"}


def promote_missing_items(axis_labels, axis_tags) -> list[dict]:
    """回傳轉正前還缺的項目（空清單＝可以轉正）。

    每一項是 {"axis": "x", "field": "label"|"tags", "text": 給使用者看的一句話}。
    型別不對（舊資料或壞資料）一律當成「沒有」，不得因此讓轉正放行。
    """
    labels = axis_labels if isinstance(axis_labels, dict) else {}
    tags = axis_tags if isinstance(axis_tags, dict) else {}
    missing: list[dict] = []
    for axis in AXES:
        name = AXIS_NAMES[axis]
        if not str(labels.get(axis) or "").strip():
            missing.append({"axis": axis, "field": "label", "text": f"{name}還沒有名稱"})
        axis_tag_list = tags.get(axis)
        has_tag = isinstance(axis_tag_list, list) and any(str(t or "").strip() for t in axis_tag_list)
        if not has_tag:
            missing.append({"axis": axis, "field": "tags", "text": f"{name}還沒有任何分類標籤"})
    return missing


PROMOTE_INCOMPLETE_MESSAGE = "三個分類軸都要有名稱、每個軸至少一個分類標籤，才能轉成正式研究（轉正後不能再改）。"
