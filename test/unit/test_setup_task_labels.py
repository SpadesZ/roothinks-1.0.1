# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_setup_task_labels.py
# 建立時間: 2026-12-12 +08:00；版本: v1.0（Round 3 review a M3）
# 目的: 設定頁（/setup）每一個功能綁定列都要有中文功能名稱。前端的 TASK_LABELS 與伺服器的 TASK_BINDING_ORDER
#       是兩份清單，key 對不上時畫面會直接顯示 task_3b_scout 這類內部代碼（審查 r3a 看到的就是這個）。
# 驗證: python -m pytest test/unit/test_setup_task_labels.py -q
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_every_bound_task_has_a_user_facing_label():
    from app.llm_service.llm_routes import TASK_BINDING_ORDER

    js = (ROOT / "app/static/js/lava_setup.js").read_text(encoding="utf-8")
    block = re.search(r"const TASK_LABELS = \{(.*?)\};", js, re.S)
    assert block, "lava_setup.js 找不到 TASK_LABELS"
    labels = dict(re.findall(r"^\s*([a-z0-9_]+):\s*'([^']+)'", block.group(1), re.M))
    missing = [t for t in TASK_BINDING_ORDER if t not in labels]
    assert not missing, f"這些功能在設定頁會顯示成內部代碼：{missing}"
    for task, label in labels.items():
        assert "task_" not in label and not re.fullmatch(r"[A-Za-z0-9_ ]+", label), f"{task} 的名稱不是白話：{label!r}"
