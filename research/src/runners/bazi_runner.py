"""Python 端八字 runner：用 tyme4py 跑同样的 case，输出与 native fixtures 同结构的 dict。

约定：与 tt-qimen / qimen-bazi skill 行为一致——若 case 带 longitude / birthplace，
就启用真太阳时校正（与 fixtures-ttqimen 生成时的 ts 端 calculateBazi 对齐）。
"""

from __future__ import annotations

from typing import Any, Dict


def run(case_input: Dict[str, Any]) -> Dict[str, Any]:
    """跑单个 case；返回与 fixtures-native/bazi-cases.json 同结构的 dict。"""

    from tyme4py.eightchar import ChildLimit, Gender

    import sys
    from pathlib import Path

    _BAZI_SCRIPTS = Path(__file__).resolve().parents[3] / "skills/qimen-bazi/scripts"
    if str(_BAZI_SCRIPTS) not in sys.path:
        sys.path.insert(0, str(_BAZI_SCRIPTS))
    from solar_lunar import BirthInput, to_solar_time  # noqa: E402

    birth = BirthInput(
        year=int(case_input["year"]),
        month=int(case_input["month"]),
        day=int(case_input["day"]),
        hour=int(case_input["hour"]),
        minute=int(case_input.get("minute", 0)),
        gender=str(case_input["gender"]),
        calendar=str(case_input["calendar"]),
        longitude=case_input.get("longitude"),
        birthplace=case_input.get("birthplace"),
    )
    solar = to_solar_time(birth)

    eight_char = solar.get_lunar_hour().get_eight_char()

    year_gz = eight_char.get_year().get_name()
    month_gz = eight_char.get_month().get_name()
    day_gz = eight_char.get_day().get_name()
    hour_gz = eight_char.get_hour().get_name()

    day_master = eight_char.get_day().get_heaven_stem()
    day_master_stem = day_master.get_name()
    day_master_element = day_master.get_element().get_name()
    yy = day_master.get_yin_yang()
    yy_val = yy.value if hasattr(yy, "value") else yy
    day_master_yinyang = "阳" if yy_val == 1 else "阴"

    child_limit = ChildLimit(
        solar,
        Gender.MAN if birth.gender == "male" else Gender.WOMAN,
    )
    start_age = child_limit.get_year_count()
    start_months = child_limit.get_month_count()

    decades = []
    dy = child_limit.get_start_decade_fortune()
    for _ in range(10):
        decades.append({
            "ageStart": dy.get_start_age(),
            "ganzhi": dy.get_sixty_cycle().get_name(),
        })
        dy = dy.next(1)

    return {
        "pillars": {
            "year": year_gz,
            "month": month_gz,
            "day": day_gz,
            "hour": hour_gz,
        },
        "dayMaster": {
            "stem": day_master_stem,
            "element": day_master_element,
            "yinYang": day_master_yinyang,
        },
        "childLimit": {
            "yearCount": start_age,
            "monthCount": start_months,
        },
        "decades": decades,
    }
