"""公历 ↔ 农历 + BirthInput 数据结构 + 统一时间归一化（含真太阳时校正）。

把 tt-qimen 的 BirthInput → SolarTime 流程封装为 Python 版：
    1) BirthInput dataclass（与 tt-qimen 字段对齐）
    2) to_solar_time(birth) → tyme4py.SolarTime（公历日期 + 时分秒）
    3) 真太阳时校正（如果传了 longitude / city，会先调 apply_true_solar_time）

设计取舍：
    - 公历直接 SolarTime.from_ymd_hms
    - 农历经 LunarHour.from_ymd_hms → get_solar_time
    - 真太阳时仅在 longitude 有效时启用（无 longitude 自动 noop）
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from tyme4py.solar import SolarTime
from tyme4py.lunar import LunarHour

from errors import FortuneError
from city_longitude import get_city_longitude
from true_solar_time import apply_true_solar_time


@dataclass
class BirthInput:
    """生辰输入。

    字段与 tt-divination/src/stores/user.ts BirthInput 完全对齐。
    """

    year: int
    month: int
    day: int
    hour: int = 12
    minute: int = 0
    gender: str = "male"
    calendar: str = "solar"
    longitude: Optional[float] = None
    birthplace: Optional[str] = None

    def __post_init__(self) -> None:
        if self.calendar not in ("solar", "lunar"):
            raise FortuneError(
                module="shared",
                code="invalid-input",
                message=f"calendar must be 'solar' or 'lunar', got {self.calendar!r}",
                details={"field": "calendar", "value": self.calendar},
            )
        if self.gender not in ("male", "female"):
            raise FortuneError(
                module="shared",
                code="invalid-input",
                message=f"gender must be 'male' or 'female', got {self.gender!r}",
                details={"field": "gender", "value": self.gender},
            )

        if self.longitude is None and self.birthplace:
            self.longitude = get_city_longitude(self.birthplace)

    def with_true_solar_time(self) -> "BirthInput":
        """返回真太阳时校正后的新 BirthInput。

        - 如果 longitude 不可用 → 直接返回 self（noop）
        - 否则把 hour/minute 修正，必要时跨日调整 year/month/day

        ⚠️ 仅对 calendar='solar' 有意义。calendar='lunar' 的 hour 是农历时辰，
           不应被真太阳时再次修正——直接返回 self。
        """

        if self.longitude is None or self.calendar == "lunar":
            return self

        y, m, d, h, mi = apply_true_solar_time(
            self.year, self.month, self.day, self.hour, self.minute, self.longitude,
        )
        if (y, m, d, h, mi) == (self.year, self.month, self.day, self.hour, self.minute):
            return self

        return BirthInput(
            year=y,
            month=m,
            day=d,
            hour=h,
            minute=mi,
            gender=self.gender,
            calendar=self.calendar,
            longitude=self.longitude,
            birthplace=self.birthplace,
        )


def to_solar_time(birth: BirthInput) -> SolarTime:
    """把 BirthInput 归一化为 tyme4py.SolarTime。

    自动应用真太阳时校正（如有 longitude）。
    """

    corrected = birth.with_true_solar_time()
    try:
        if corrected.calendar == "solar":
            return SolarTime.from_ymd_hms(
                corrected.year,
                corrected.month,
                corrected.day,
                corrected.hour,
                corrected.minute,
                0,
            )
        lunar_hour = LunarHour.from_ymd_hms(
            corrected.year,
            corrected.month,
            corrected.day,
            corrected.hour,
            corrected.minute,
            0,
        )
        return lunar_hour.get_solar_time()
    except Exception as e:
        raise FortuneError(
            module="shared",
            code="invalid-input",
            message=f"BirthInput → SolarTime 转换失败: {e}",
            details={"birth": vars(corrected)},
            cause=e,
        ) from e
