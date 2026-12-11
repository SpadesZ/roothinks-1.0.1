# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_ptsc_real_mode_bindable.py
# 建立時間: 2026-12-11 +08:00；版本: v1.1（加第二輪審查 L2：回應快取不能吃掉實驗呼叫）
# 模組定位: Round 2 獨立審查 M1 的回歸測試（PTSC 真實 provider 模式照文件跑不起來，而且靜默失敗）。
# 主要責任:
#   1. init_db() 之後 task_bindings 有 ptsc_t1 這一列（以前被 DELETE ... NOT IN 清掉），/llm 清單也列出它。
#   2. 照文件走一遍：/binding/update 把模型綁到 ptsc_t1 → `ptsc_t1_run.py --provider llm --task-id ptsc_t1`
#      經真的 llm_dispatcher 跑完，trial 不是 provider_failed（provider 只在 LlmBus 這一層換成假的）。
#   3. /binding/update、/binding/lock、/binding/unlock 改到 0 列時回 404，不回 success。
#   4. CLI：每個 trial 都 provider_failed（例如沒綁模型 → LLM_NOT_BOUND）時結束碼非 0。
# 維護邊界: 不連任何真實模型、不碰 data/sys/llm_match.db；binding 與帳本都寫到 tmp_path。
import importlib.util
import json
import sqlite3
from pathlib import Path

import pytest
from flask import Flask

from app.llm_service import llm_dispatcher as dispatcher_mod
from app.llm_service import llm_routes, llm_usage
from app.llm_service.llm_model import LLMModel

ROOT = Path(__file__).resolve().parents[2]


def _cli():
    spec = importlib.util.spec_from_file_location("ptsc_t1_run_m1", ROOT / "scripts" / "ptsc_t1_run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def binding_db(tmp_path, monkeypatch):
    db = tmp_path / "llm_match.db"
    monkeypatch.setattr(LLMModel, "get_db_path", staticmethod(lambda: str(db)))
    monkeypatch.setattr(llm_usage, "get_db_path", lambda: str(tmp_path / "usage.db"))
    monkeypatch.setattr(llm_usage, "_initialized", False, raising=False)
    monkeypatch.delenv("LLM_RESPONSE_CACHE_ENABLED", raising=False)
    LLMModel.init_db()
    yield db
    monkeypatch.setattr(llm_usage, "_initialized", False, raising=False)


def _binding(db, task_id):
    conn = sqlite3.connect(db)
    try:
        return conn.execute(
            "SELECT task_id, connection_id, is_locked FROM task_bindings WHERE task_id = ?", (task_id,)
        ).fetchone()
    finally:
        conn.close()


def _add_connection(db, model_name="gemini-2.5-flash"):
    conn = sqlite3.connect(db)
    try:
        cur = conn.execute(
            "INSERT INTO llm_connections (name, vendor, api_key, is_encrypted, model_name, status) "
            "VALUES (?, ?, '', 0, ?, 'locked')",
            ("fake", "google", model_name),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def _post(view, path, payload):
    app = Flask(__name__)
    with app.test_request_context(path, method="POST", json=payload):
        body, status = view()
        return body.get_json(), status


class _FakeBus:
    """取代 llm_dispatcher 裡的 LlmBus：load_from_db 成功、send_message 依角色回 JSON。不連網路。"""

    sent = []

    def __init__(self):
        self._provider_name = "fakevendor"
        self._model_name = "fake-model"

    def load_from_db(self, conn_id):
        self.conn_id = conn_id
        return True, "ok"

    def send_message(self, text, images=None, cancel_event=None, grounding=False):
        _FakeBus.sent.append(text)
        ids = [line.split("]")[0].lstrip("[") for line in text.splitlines() if line.startswith("[e")]
        body = {"claim": "c", "qualified_by": [], "candidates": ids, "derivation": "d"}
        return True, {"text": json.dumps(body), "usage": {"input_tokens": 50, "output_tokens": 10}}, ""


# ---------------------------------------------------------------------------
# 1. ptsc_t1 是真的可以綁定的 task
# ---------------------------------------------------------------------------
def test_init_db_seeds_a_bindable_ptsc_t1_row(binding_db):
    assert _binding(binding_db, "ptsc_t1") is not None, (
        "init_db() 之後沒有 ptsc_t1 的 binding 列：DELETE ... NOT IN 會把它清掉，"
        "PTSC 真實 provider 模式（--task-id ptsc_t1）永遠綁不上"
    )
    # 再跑一次 init_db（每次啟動都會跑）也不能把它清掉
    LLMModel.init_db()
    assert _binding(binding_db, "ptsc_t1") is not None


def test_ptsc_cli_default_task_id_is_listed_on_the_llm_page():
    default = _cli().build_parser().get_default("task_id")
    assert default in llm_routes.TASK_BINDING_ORDER, (
        f"CLI 預設 --task-id {default!r} 不在 /llm 頁的 task 清單，操作者沒地方綁模型"
    )


def test_documented_real_provider_route_works_end_to_end(binding_db, tmp_path, monkeypatch):
    """照 prereg §7／HANDOFF 的步驟：/binding/update 綁 ptsc_t1，然後 CLI --provider llm --task-id ptsc_t1。"""
    conn_id = _add_connection(binding_db)
    payload, status = _post(llm_routes.update_binding, "/api/llm/binding/update",
                            {"task_id": "ptsc_t1", "connection_id": conn_id})
    assert status == 200 and payload["success"] is True
    row = _binding(binding_db, "ptsc_t1")
    assert row is not None and row[1] == conn_id, "/binding/update 回 success 但 ptsc_t1 沒被綁上"

    _FakeBus.sent = []
    monkeypatch.setattr(dispatcher_mod, "LlmBus", _FakeBus)
    out = tmp_path / "real"
    rc = _cli().main(["--out", str(out), "--provider", "llm", "--task-id", "ptsc_t1",
                      "--confirm-real-provider", "--repeats", "1", "--groups", "E,A",
                      "--ledger-db", str(tmp_path / "ledger.db")])
    trials = [json.loads(x) for x in (out / "trials.jsonl").read_text(encoding="utf-8").splitlines()]
    failed = [t for t in trials if t.get("provider_failed")]
    assert not failed, f"{len(failed)}/{len(trials)} trials provider_failed（dispatch 找不到 ptsc_t1 的綁定）"
    assert rc == 0
    assert _FakeBus.sent, "沒有任何請求送到 provider"


# ---------------------------------------------------------------------------
# 2. 改到 0 列時不能回 success
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("view,path,payload", [
    ("update_binding", "/api/llm/binding/update", {"task_id": "no_such_task", "connection_id": None}),
    ("lock_binding", "/api/llm/binding/lock", {"task_id": "no_such_task"}),
    ("unlock_binding", "/api/llm/binding/unlock", {"task_id": "no_such_task"}),
])
def test_binding_mutation_on_unknown_task_reports_failure(binding_db, view, path, payload):
    body, status = _post(getattr(llm_routes, view), path, payload)
    assert status == 404, f"{path} 對不存在的 task 回 {status}（success={body.get('success')}），沒有任何列被改"
    assert body["success"] is False
    assert _binding(binding_db, "no_such_task") is None


def test_binding_update_on_known_task_still_succeeds(binding_db):
    conn_id = _add_connection(binding_db)
    body, status = _post(llm_routes.update_binding, "/api/llm/binding/update",
                         {"task_id": "task_2a_chat", "connection_id": conn_id})
    assert status == 200 and body["success"] is True
    assert _binding(binding_db, "task_2a_chat")[1] == conn_id
    body, status = _post(llm_routes.lock_binding, "/api/llm/binding/lock", {"task_id": "task_2a_chat"})
    assert status == 200 and _binding(binding_db, "task_2a_chat")[2] == 1
    body, status = _post(llm_routes.unlock_binding, "/api/llm/binding/unlock", {"task_id": "task_2a_chat"})
    assert status == 200 and _binding(binding_db, "task_2a_chat")[2] == 0


# ---------------------------------------------------------------------------
# 3. 全部失敗時 CLI 結束碼非 0
# ---------------------------------------------------------------------------
def test_cli_exits_nonzero_when_task_is_unbound(binding_db, tmp_path, capsys):
    """沒綁模型：真的 dispatcher 回 LLM_NOT_BOUND，每個 trial 都 provider_failed。"""
    out = tmp_path / "unbound"
    rc = _cli().main(["--out", str(out), "--provider", "llm", "--task-id", "ptsc_t1",
                      "--confirm-real-provider", "--repeats", "1", "--groups", "E,A",
                      "--ledger-db", str(tmp_path / "ledger.db")])
    trials = [json.loads(x) for x in (out / "trials.jsonl").read_text(encoding="utf-8").splitlines()]
    assert trials and all(t["provider_failed"] for t in trials)
    assert rc != 0, "每個 trial 都 provider_failed，CLI 卻回 0（靜默失敗）"
    assert "all" in capsys.readouterr().err.lower()


def test_cli_partial_failure_still_exits_zero(binding_db, tmp_path, monkeypatch):
    calls = {"n": 0}

    def dispatch(task_id, prompt, max_retries=None, **_kw):
        calls["n"] += 1
        if calls["n"] == 1:
            return {"ok": False, "msg": "503"}
        ids = [line.split("]")[0].lstrip("[") for line in prompt.splitlines() if line.startswith("[e")]
        return {"ok": True, "text": json.dumps({"claim": "c", "qualified_by": [], "candidates": ids,
                                                "derivation": "d"})}

    monkeypatch.setattr(dispatcher_mod, "dispatch_task", dispatch)
    out = tmp_path / "partial"
    rc = _cli().main(["--out", str(out), "--provider", "llm", "--confirm-real-provider",
                      "--repeats", "1", "--groups", "E,A", "--ledger-db", str(tmp_path / "ledger.db")])
    trials = [json.loads(x) for x in (out / "trials.jsonl").read_text(encoding="utf-8").splitlines()]
    assert any(t["provider_failed"] for t in trials) and not all(t["provider_failed"] for t in trials)
    assert rc == 0


# ---------------------------------------------------------------------------
# 第二輪審查 L2：回應快取開著時，配對反事實分支的共用前綴不能變成未送出、未落帳的快取命中
# ---------------------------------------------------------------------------
def test_response_cache_cannot_swallow_ptsc_calls(binding_db, tmp_path, monkeypatch):
    conn_id = _add_connection(binding_db)
    _post(llm_routes.update_binding, "/api/llm/binding/update",
          {"task_id": "ptsc_t1", "connection_id": conn_id})
    monkeypatch.setenv("LLM_RESPONSE_CACHE_ENABLED", "1")
    monkeypatch.chdir(tmp_path)  # 回應快取寫在 cwd/.cache，留在 tmp_path
    _FakeBus.sent = []
    monkeypatch.setattr(dispatcher_mod, "LlmBus", _FakeBus)
    from app.llm_service.ptsc_bridge import DispatcherProvider, UsageLedger
    from app.orchestration import ptsc_t1

    provider = DispatcherProvider(task_id="ptsc_t1")
    task = next(t for t in ptsc_t1.load_fixture()["tasks"] if t["task_id"] == "T01")
    fixture = {"version": "t", "segments": 2, "tasks": [task]}
    # 同一個 run 跑兩次：第二次的 prompt 與第一次逐字相同，快取開著就會命中。
    for run_id in ("cache-run-1", "cache-run-1"):
        ptsc_t1.run_experiment(provider=provider, repeats=1, base_seed=3, ledger=UsageLedger(),
                               run_id=run_id, groups=["E", "B+"], fixture=fixture)
    assert provider.calls > 0
    assert len(_FakeBus.sent) == provider.calls, (
        f"harness 呼叫 {provider.calls} 次，只送出 {len(_FakeBus.sent)} 次：回應快取吃掉了實驗呼叫，"
        "那些呼叫沒有送出也沒有落帳"
    )
    rows = sqlite3.connect(tmp_path / "usage.db").execute(
        "SELECT COUNT(*) FROM llm_usage_log WHERE run_id = 'cache-run-1'").fetchone()[0]
    assert rows == len(_FakeBus.sent)
