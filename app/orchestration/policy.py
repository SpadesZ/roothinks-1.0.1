# Roothinks source maintenance contract
# 檔案路徑: app/orchestration/policy.py
# 建立時間: 2026-12-11 +08:00；版本: v0.1
# 模組定位: Track 1 介入政策：每片段介入上限、冷卻、信心門檻。
# 主要責任: 回答「此刻能不能再介入一次」，避免 Thrashing（研究文件 §2.1：初輪每片段預設最多一次）。
# 上下游: Track1Controller.adjudicate() 讀取本政策；實驗各組共用同一份設定（§3.1）。
# 維護邊界: 預設值是預先登記的一部分（experiments/EXP-PTSC-T1-001/prereg.md），改預設要同步改登記。
# 驗證: python -m pytest test/unit/test_orchestration_track1.py -q
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class InterventionPolicy:
    max_interventions_per_segment: int = 1
    # 冷卻：上一次介入的片段之後，還要跳過幾個片段才可再介入（0 = 下一片段即可）。
    # 預設 0：初輪只靠「每片段最多一次」防 Thrashing；冷卻留作預先登記的可調參數。
    cooldown_segments: int = 0
    # 冷卻（時間）：上一次介入後至少隔幾秒；0 = 不限制。與 cooldown_segments 同時成立才放行。
    cooldown_seconds: float = 0.0
    # 低於此信心的訊號只記錄、不產生介入；None = 不設門檻。
    min_confidence: Optional[float] = None

    def __post_init__(self):
        if self.max_interventions_per_segment < 0:
            raise ValueError("max_interventions_per_segment must be >= 0")
        if self.cooldown_segments < 0 or self.cooldown_seconds < 0:
            raise ValueError("cooldown must be >= 0")

    def in_cooldown(self, segment_index: int, now: float,
                    last_segment: Optional[int], last_time: Optional[float]) -> bool:
        if last_segment is None:
            return False
        # 同一片段內由 max_interventions_per_segment 管，冷卻只看跨片段的距離。
        if segment_index != last_segment and segment_index - last_segment <= self.cooldown_segments:
            return True
        if self.cooldown_seconds and last_time is not None and now - last_time < self.cooldown_seconds:
            return True
        return False
