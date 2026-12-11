# Roothinks source maintenance contract
# 檔案路徑: app/orchestration/__init__.py
# 建立時間: 2026-12-11 +08:00；版本: v0.1
# 模組定位: NOUS PTSC Track 1（宏步非同步）控制層。純 Python：不 import Flask、不碰網路、
#   不接任何既有流程（Phase 1 R1-5）。EXP-PTSC-T1-001 實驗框架（app/orchestration/ptsc_t1.py）使用它。
# 主要責任: 對外匯出 checkpoint、控制訊號、介入政策、預算與成本帳本、控制器。
# 上下游: experiments/scripts -> app.orchestration.Track1Controller -> 呼叫端自己的模型呼叫；
#   本套件只「建議」，不執行任何動作。
# 維護邊界（研究文件 NOUS_PTSC v0.2.1 §2.1）:
#   - Quarantine／Conflict／Early-Abort／Update 都只是待判定的建議；本套件沒有任何
#     自動升級成不可逆動作的路徑（Intervention.requires_confirmation 對高風險種類恆為 True）。
#   - state_version 不符的訊號一律丟棄並記錄，不得注入。
#   - 取消、重啟、prefill 的耗費都記帳；中止耗費不可視為零。
# 驗證: python -m pytest test/unit/test_orchestration_track1.py -q
from app.orchestration.budget import Budget, BudgetExceeded, CostLedger, LedgerEntry
from app.orchestration.checkpoint import Checkpoint, CheckpointLog
from app.orchestration.controller import (
    DELIVERY_DELAYED,
    DELIVERY_IMMEDIATE,
    ControllerEvent,
    Intervention,
    Track1Controller,
)
from app.orchestration.policy import InterventionPolicy
from app.orchestration.signals import ControlSignal, SignalKind

__all__ = [
    "Budget", "BudgetExceeded", "CostLedger", "LedgerEntry",
    "Checkpoint", "CheckpointLog",
    "ControlSignal", "SignalKind",
    "InterventionPolicy",
    "Track1Controller", "Intervention", "ControllerEvent",
    "DELIVERY_IMMEDIATE", "DELIVERY_DELAYED",
]
