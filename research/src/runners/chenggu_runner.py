"""Python 端称骨 runner：用 tyme4py 取年柱/月/日/时支 + 自研查表。"""

from __future__ import annotations

from typing import Any, Dict

CHENGGU_YEAR_WEIGHTS = {
    "甲子": 1.2, "乙丑": 0.9, "丙寅": 0.6, "丁卯": 0.7, "戊辰": 1.2, "己巳": 0.5,
    "庚午": 0.9, "辛未": 0.8, "壬申": 0.7, "癸酉": 0.8, "甲戌": 1.5, "乙亥": 0.9,
    "丙子": 1.6, "丁丑": 0.8, "戊寅": 0.8, "己卯": 1.9, "庚辰": 1.2, "辛巳": 0.6,
    "壬午": 0.8, "癸未": 0.7, "甲申": 0.5, "乙酉": 1.5, "丙戌": 0.6, "丁亥": 1.6,
    "戊子": 1.5, "己丑": 0.7, "庚寅": 0.9, "辛卯": 1.2, "壬辰": 1.0, "癸巳": 0.7,
    "甲午": 1.5, "乙未": 0.6, "丙申": 0.5, "丁酉": 1.4, "戊戌": 1.4, "己亥": 0.9,
    "庚子": 0.7, "辛丑": 0.7, "壬寅": 0.9, "癸卯": 1.2, "甲辰": 0.8, "乙巳": 0.7,
    "丙午": 1.3, "丁未": 0.5, "戊申": 1.4, "己酉": 0.5, "庚戌": 0.9, "辛亥": 1.7,
    "壬子": 0.5, "癸丑": 0.7, "甲寅": 1.2, "乙卯": 0.8, "丙辰": 0.8, "丁巳": 0.6,
    "戊午": 1.9, "己未": 0.6, "庚申": 0.8, "辛酉": 1.6, "壬戌": 1.0, "癸亥": 0.6,
}

CHENGGU_MONTH_WEIGHTS = {
    1: 0.6, 2: 0.7, 3: 1.8, 4: 0.9, 5: 0.5, 6: 1.6,
    7: 0.9, 8: 1.5, 9: 1.8, 10: 0.8, 11: 0.9, 12: 0.5,
}

CHENGGU_DAY_WEIGHTS = {
    1: 0.5,  2: 1.0,  3: 0.8,  4: 1.5,  5: 1.6,  6: 1.5,  7: 0.8,  8: 1.6,  9: 0.8,  10: 1.6,
    11: 0.9, 12: 1.7, 13: 0.8, 14: 1.7, 15: 1.0, 16: 0.8, 17: 0.9, 18: 1.8, 19: 0.5, 20: 1.5,
    21: 1.0, 22: 0.9, 23: 0.8, 24: 0.9, 25: 1.5, 26: 1.8, 27: 0.7, 28: 0.8, 29: 1.6, 30: 0.6,
}

CHENGGU_HOUR_WEIGHTS = {
    "子": 1.6, "丑": 0.6, "寅": 0.7, "卯": 1.0, "辰": 0.9, "巳": 1.6,
    "午": 1.0, "未": 0.8, "申": 0.8, "酉": 0.9, "戌": 0.6, "亥": 0.6,
}


def run(case_input: Dict[str, Any]) -> Dict[str, Any]:
    from tyme4py.solar import SolarTime
    from tyme4py.lunar import LunarHour

    calendar = case_input["calendar"]
    year = case_input["year"]
    month = case_input["month"]
    day = case_input["day"]
    hour = case_input["hour"]
    minute = case_input.get("minute", 0)

    if calendar == "solar":
        solar = SolarTime.from_ymd_hms(year, month, day, hour, minute, 0)
    else:
        lunar_hour = LunarHour.from_ymd_hms(year, month, day, hour, minute, 0)
        solar = lunar_hour.get_solar_time()

    lunar_hour = solar.get_lunar_hour()
    lunar_day = lunar_hour.get_lunar_day()
    lunar_month = lunar_day.get_lunar_month()
    lunar_year = lunar_month.get_lunar_year()

    year_gz = lunar_year.get_sixty_cycle().get_name()
    month_lunar = lunar_month.get_month()
    day_lunar = lunar_day.get_day()
    hour_branch_name = lunar_hour.get_sixty_cycle().get_earth_branch().get_name()

    year_weight = CHENGGU_YEAR_WEIGHTS.get(year_gz, 0)
    month_weight = CHENGGU_MONTH_WEIGHTS.get(month_lunar, 0)
    day_weight = CHENGGU_DAY_WEIGHTS.get(day_lunar, 0)
    hour_weight = CHENGGU_HOUR_WEIGHTS.get(hour_branch_name, 0)
    total_weight = round(year_weight + month_weight + day_weight + hour_weight, 2)

    return {
        "yearGz": year_gz,
        "monthLunar": month_lunar,
        "dayLunar": day_lunar,
        "hourBranch": hour_branch_name,
        "weights": {
            "year": year_weight,
            "month": month_weight,
            "day": day_weight,
            "hour": hour_weight,
        },
        "totalWeight": total_weight,
    }
