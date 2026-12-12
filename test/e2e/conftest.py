# Roothinks source maintenance contract
# 檔案路徑: test/e2e/conftest.py
# 建立時間: 2026-12-11 +08:00；版本: v1.1（Round 3 F1/F2；v1.1 慢速假 LLM 站、失敗時存截圖）
# 模組定位: 瀏覽器 e2e 的 pytest 夾具。一般測試指令（tests test/unit）不收集這個資料夾；
#   直接跑 pytest test/e2e 時，沒有瀏覽器或 selenium 就整批 skip；CI 的 e2e job 設 ROOTHINKS_REQUIRE_E2E=1，
#   這時缺瀏覽器、缺 selenium、缺 axe-core 都直接失敗，不准默默跳過。
# 主要責任: 每個測試模組啟動一個合成站（test/e2e/e2e_server.py：真 app、假 LLM、暫存資料），提供登入過的 driver。
#   slow_site：假 LLM 每次呼叫要等 E2E_FAKE_LLM_DELAY 秒（期間看 cancel_event），用來測真的後端停止。
#   測試失敗時，若設了 ROOTHINKS_E2E_ARTIFACTS，把當下畫面截圖存進去（CI 失敗時上傳成 artifact）。
# 驗證: xvfb-run -a python -m pytest test/e2e -q（本機 WebKitGTK）；CI：ROOTHINKS_E2E_BROWSER=chrome。
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import browser as B  # noqa: E402

REQUIRED = os.environ.get("ROOTHINKS_REQUIRE_E2E", "").strip() == "1"


def _missing():
    try:
        import selenium  # noqa: F401
    except ImportError:
        return "selenium 沒有安裝"
    if not B.browser_name():
        return "找不到可用的瀏覽器（設定 ROOTHINKS_E2E_BROWSER=chrome|webkitgtk）"
    if REQUIRED and B.axe_source() is None:
        return "ROOTHINKS_AXE_JS 沒有指到 axe.min.js（CI 以 npm 安裝 axe-core 到暫存目錄）"
    return None


def pytest_collection_modifyitems(config, items):
    reason = _missing()
    if not reason or REQUIRED:  # 必跑模式不加 skip：交給下面的 session 夾具讓每個測試失敗
        return
    for item in items:
        item.add_marker(pytest.mark.skip(reason=f"e2e 跳過：{reason}"))


@pytest.fixture(scope="session", autouse=True)
def _required_e2e_really_runs():
    reason = _missing()
    if REQUIRED and reason:
        pytest.fail(f"ROOTHINKS_REQUIRE_E2E=1 但 e2e 不能執行：{reason}", pytrace=False)


@pytest.fixture(scope="module")
def site():
    info, proc = B.start_server()
    yield info
    B.stop_server(proc)


@pytest.fixture(scope="module")
def empty_site():
    info, proc = B.start_server(empty=True)
    yield info
    B.stop_server(proc)


@pytest.fixture(scope="module")
def slow_site():
    info, proc = B.start_server(extra_env={"E2E_FAKE_LLM_DELAY": "8"})
    yield info
    B.stop_server(proc)


@pytest.fixture(scope="module")
def unbound_site():
    """剛裝好、還沒替任何功能設定模型的系統（假 LLM 回 LLM_NOT_BOUND，和真的 dispatcher 相同）。"""
    info, proc = B.start_server(extra_env={"E2E_FAKE_LLM": "unbound"})
    yield info
    B.stop_server(proc)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    out = os.environ.get("ROOTHINKS_E2E_ARTIFACTS", "").strip()
    if not out or rep.when != "call" or not rep.failed:
        return
    for name in ("logged_in", "wide_driver", "driver"):
        drv = item.funcargs.get(name)
        if drv is not None:
            safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in item.nodeid)[-150:]
            try:
                B.screenshot(drv, Path(out) / f"FAILED-{safe}.png")
            except Exception:
                pass
            break


@pytest.fixture
def driver():
    drv = B.make_driver(1280, 800)
    yield drv
    drv.quit()


@pytest.fixture
def logged_in(site, driver):
    B.login(driver, site)
    return driver
