"""真太阳时校正。

直接复刻 tt-divination/src/lib/trueSolarTime.ts 的算法（Python 版）：
    - equation_of_time(day_of_year): NOAA 简化均时差多项式（误差 <30s）
    - true_solar_time_offset(longitude, day_of_year, standard_meridian)
    - apply_true_solar_time(year, month, day, hour, minute, longitude, standard_meridian)
      返回修正后的 (hour, minute, day_shift)
"""

from __future__ import annotations

import math
from datetime import date, timedelta
from typing import Tuple


STANDARD_MERIDIAN_BEIJING = 120.0


def equation_of_time(day_of_year: int) -> float:
    """均时差（分钟）。"""
    b = 2 * math.pi * (day_of_year - 81) / 365
    return 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)


def _day_of_year(year: int, month: int, day: int) -> int:
    return (date(year, month, day) - date(year, 1, 1)).days + 1


def true_solar_time_offset(
    longitude: float,
    day_of_year: int,
    standard_meridian: float = STANDARD_MERIDIAN_BEIJING,
) -> float:
    """计算指定经度、日期下的真太阳时偏移量（分钟）。"""
    longitude_correction = (longitude - standard_meridian) * 4
    eot = equation_of_time(day_of_year)
    return longitude_correction + eot


def apply_true_solar_time(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    longitude: float,
    standard_meridian: float = STANDARD_MERIDIAN_BEIJING,
) -> Tuple[int, int, int, int, int]:
    """把（年月日时分）按经度修正为真太阳时。

    Returns:
        (year, month, day, hour, minute)：修正后的年月日时分。
        如果跨日则 year/month/day 也会调整。
    """

    doy = _day_of_year(year, month, day)
    offset_min = true_solar_time_offset(longitude, doy, standard_meridian)

    total_minutes = hour * 60 + minute + offset_min
    day_shift = 0
    while total_minutes < 0:
        total_minutes += 24 * 60
        day_shift -= 1
    while total_minutes >= 24 * 60:
        total_minutes -= 24 * 60
        day_shift += 1

    new_hour = int(total_minutes // 60)
    new_minute = int(round(total_minutes - new_hour * 60))
    if new_minute == 60:
        new_minute = 0
        new_hour = (new_hour + 1) % 24
        if new_hour == 0:
            day_shift += 1

    if day_shift == 0:
        return year, month, day, new_hour, new_minute

    new_date = date(year, month, day) + timedelta(days=day_shift)
    return new_date.year, new_date.month, new_date.day, new_hour, new_minute
