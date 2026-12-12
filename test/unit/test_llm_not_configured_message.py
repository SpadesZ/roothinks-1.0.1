# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_llm_not_configured_message.py
# 建立時間: 2026-12-12 +08:00；版本: v1.0（Fix 7，Round 3 審查 d M2）
# 目的: 功能沒有綁模型時（剛裝好的系統），回到畫面的訊息不得是內部代碼
#   「LLM_NOT_BOUND: Task 'task_…' has no LLM binding.」，也不得叫人稍後再試；要說出下一步（「模型設定」）。
#   error_code 照樣留在回傳值裡給程式判斷（重試邏輯靠它把這類錯誤當成 fatal）。
# 不連任何供應商：綁定查詢被換成「查無綁定」，在建立 bus 之前就回傳。
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

RAW = ("LLM_NOT_BOUND", "has no LLM binding", "task_unbound_probe")


def _no_binding(monkeypatch):
    from app.llm_service import llm_dispatcher as d
    monkeypatch.setattr(d.LLMModel, "execute_query", staticmethod(lambda *a, **k: None))
    return d


def _readable(msg):
    assert not [r for r in RAW if r in msg], f"畫面會看到內部代碼：{msg!r}"
    assert "稍後再試" not in msg and "模型設定" in msg, f"沒有說下一步或叫人重試：{msg!r}"


def test_dispatcher_returns_a_readable_message_and_keeps_the_error_code(monkeypatch):
    d = _no_binding(monkeypatch)
    ok, res, msg = d.dispatcher.execute("task_unbound_probe", "hello")
    assert ok is False and res.get("error_code") == "LLM_NOT_BOUND"
    _readable(msg)
    out = d.dispatch_task("task_unbound_probe", "hello", max_retries=2)
    assert out["ok"] is False
    _readable(out["msg"])


def test_study_comparison_cells_say_why_when_no_model_is_set(monkeypatch):
    _no_binding(monkeypatch)
    from app.llm_service.matching_tasks import task_6comp
    comp = task_6comp.Comparator()
    pkg = {"id": "a", "title": "A", "text": "[p1-b1] alpha"}
    res = comp.compare_pair(pkg, dict(pkg, id="b", title="B"), "focus")
    assert res["status"] == "failed"
    _readable(res["reason"])


def test_paq_cube_failure_is_classified_as_not_configured_not_retry():
    from app.core_pro.paq.paq_routes import _cube_failure
    from app.llm_service import llm_dispatcher as d
    for raw in ("LLM Error: LLM_NOT_BOUND: Task 'task_2cubegen' has no LLM binding.",   # 舊版 dispatcher 的字串
                "LLM Error: " + d.dispatcher.execute.__globals__.get("LLM_NOT_CONFIGURED_MESSAGE", "")):
        code, status, message = _cube_failure(raw)
        assert code == "not_configured", f"{raw!r} 被當成暫時故障（{code}），會叫人再按一次：{message!r}"
        _readable(message)
