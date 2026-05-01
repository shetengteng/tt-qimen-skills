"""Python 端黄历 runner：用 tyme4py SolarDay 跑同样的 case。"""

from __future__ import annotations

from typing import Any, Dict


def run(case_input: Dict[str, Any]) -> Dict[str, Any]:
    from tyme4py.solar import SolarDay

    year = case_input["year"]
    month = case_input["month"]
    day = case_input["day"]

    sd = SolarDay.from_ymd(year, month, day)
    ld = sd.get_lunar_day()
    sixty_cycle_day = ld.get_sixty_cycle()
    sixty_cycle_month = ld.get_month_sixty_cycle()
    sixty_cycle_year = ld.get_year_sixty_cycle()

    # 节气：tyme4py 中 SolarDay.get_term_day() 返回最近的节气交接日，进而能取出"区间所属节气"
    # 行为对齐 tyme4ts：返回当下区间内的节气（不局限在交接当日）
    term_day = sd.get_term_day()
    term = term_day.get_solar_term() if term_day is not None else None
    constellation = ld.get_twenty_eight_star() if hasattr(ld, "get_twenty_eight_star") else None
    duty = ld.get_duty() if hasattr(ld, "get_duty") else None

    return {
        "solarDate": {"y": year, "m": month, "d": day},
        "lunarDate": {
            "year": ld.get_lunar_month().get_lunar_year().get_year(),
            "month": ld.get_lunar_month().get_month(),
            "day": ld.get_day(),
        },
        "ganzhi": {
            "year": sixty_cycle_year.get_name(),
            "month": sixty_cycle_month.get_name(),
            "day": sixty_cycle_day.get_name(),
        },
        "term": term.get_name() if term is not None else None,
        "constellation": constellation.get_name() if constellation is not None else None,
        "duty": duty.get_name() if duty is not None else None,
    }
