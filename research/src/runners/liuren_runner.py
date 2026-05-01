"""Python 端小六壬 runner：用 tyme4py 取月支/日支/时支 + 自研 6 宫位轮转。"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict

LIUREN_PALACES = ("大安", "留连", "速喜", "赤口", "小吉", "空亡")


def run(case_input: Dict[str, Any]) -> Dict[str, Any]:
    from tyme4py.solar import SolarTime

    now_str = case_input["now"]
    dt = datetime.fromisoformat(now_str)

    solar = SolarTime.from_ymd_hms(
        dt.year,
        dt.month,
        dt.day,
        dt.hour,
        dt.minute,
        dt.second,
    )

    lunar_hour = solar.get_lunar_hour()
    lunar_day = lunar_hour.get_lunar_day()
    lunar_month = lunar_day.get_lunar_month()

    month_branch = lunar_month.get_sixty_cycle().get_earth_branch()
    day_branch = lunar_day.get_sixty_cycle().get_earth_branch()
    hour_branch = lunar_hour.get_sixty_cycle().get_earth_branch()

    month_branch_idx = month_branch.get_index()
    day_branch_idx = day_branch.get_index()
    hour_branch_idx = hour_branch.get_index()

    month_palace_idx = month_branch_idx % 6
    day_palace_idx = (month_palace_idx + day_branch_idx) % 6
    hour_palace_idx = (day_palace_idx + hour_branch_idx) % 6

    return {
        "branches": {
            "month": month_branch.get_name(),
            "day": day_branch.get_name(),
            "hour": hour_branch.get_name(),
        },
        "palaces": {
            "month": LIUREN_PALACES[month_palace_idx],
            "day": LIUREN_PALACES[day_palace_idx],
            "hour": LIUREN_PALACES[hour_palace_idx],
        },
        "finalPalace": LIUREN_PALACES[hour_palace_idx],
    }
