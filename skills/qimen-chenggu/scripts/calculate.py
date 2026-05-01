"""称骨 Skill 计算器：BirthInput → ChengguResult JSON。

算法（与 tt-divination/src/modules/chenggu/core/chenggu.ts 完全一致）：
    1. 公历/农历统一映射到 SolarTime（与 bazi 一致；可选真太阳时校正）
    2. 年柱：lunarHour.eightChar.year（立春切换）
    3. 月份：lunarDay.lunarMonth.month（1..12，闰月按主月份）
    4. 日：lunarDay.day（1..30）
    5. 时辰：(hour+1)/2 % 12，子时跨日 23/0 都归 index 0
    6. 总骨重 = round1(y + m + d + h)
    7. 查歌诀：abs(poem.weightNumber - total) < 0.01

数据来源：scripts/data/chenggu/{weights.json,poems.json}（P1 抽离）

CLI：
    python3 calculate.py --calendar solar --year 1990 --month 5 --day 20 \
        --hour 12 --minute 0
    python3 calculate.py --json '{...}'
    cat input.json | python3 calculate.py --stdin
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from data_loader import load_json
from errors import FortuneError
from solar_lunar import BirthInput, to_solar_time


_WEIGHTS = load_json("weights.json")
_POEMS = load_json("poems.json")

_YEAR_WEIGHT: dict[str, float] = _WEIGHTS["YEAR_WEIGHT"]
_MONTH_WEIGHT: dict[str, float] = _WEIGHTS["MONTH_WEIGHT"]
_DAY_WEIGHT: dict[str, float] = _WEIGHTS["DAY_WEIGHT"]
_HOUR_WEIGHT: dict[str, float] = _WEIGHTS["HOUR_WEIGHT"]
_HOUR_BRANCH_NAMES: list[str] = _WEIGHTS["HOUR_BRANCH_NAMES"]
_WEIGHT_MIN: float = float(_WEIGHTS["WEIGHT_MIN"])
_WEIGHT_MAX: float = float(_WEIGHTS["WEIGHT_MAX"])

_MONTH_CN_NAMES = (
    "正月", "二月", "三月", "四月",
    "五月", "六月", "七月", "八月",
    "九月", "十月", "冬月", "腊月",
)
_DAY_TENS = ("初", "十", "廿", "三")
_DAY_UNITS = ("一", "二", "三", "四", "五", "六", "七", "八", "九", "十")


def _round1(n: float) -> float:
    return round(n * 10) / 10


def _hour_to_branch_index(hour: int) -> int:
    """与 tt-qimen 一致：23/0 都归子时(0)，其它按 (h+1)/2 切分。"""
    if hour == 23 or hour == 0:
        return 0
    return ((hour + 1) // 2) % 12


def _format_lunar_month(m: int, leap: bool) -> str:
    name = _MONTH_CN_NAMES[m - 1] if 1 <= m <= 12 else f"{m}月"
    return f"闰{name}" if leap else name


def _format_lunar_day(d: int) -> str:
    if d <= 10:
        return f"初{_DAY_UNITS[d - 1]}"
    if d == 20:
        return "二十"
    if d == 30:
        return "三十"
    if d < 20:
        return f"十{_DAY_UNITS[d - 11]}"
    return f"廿{_DAY_UNITS[d - 21]}"


def _format_total_weight(total: float) -> str:
    """4.2 → "四两二钱"。"""
    cn = ("一", "二", "三", "四", "五", "六", "七", "八", "九", "十")
    integer = int(total)
    decimal = round((total - integer) * 10)
    integer_cn = cn[integer - 1] if 1 <= integer <= 10 else str(integer)
    if decimal == 0:
        return f"{integer_cn}两整"
    decimal_cn = cn[decimal - 1] if 1 <= decimal <= 9 else str(decimal)
    return f"{integer_cn}两{decimal_cn}钱"


def _find_poem(total: float) -> dict[str, Any] | None:
    for p in _POEMS:
        if abs(float(p["weightNumber"]) - total) < 0.01:
            return p
    return None


def calculate(birth: BirthInput) -> dict[str, Any]:
    """ChengguInput → ChengguResult。"""
    solar = to_solar_time(birth)
    lunar_hour = solar.get_lunar_hour()
    eight_char = lunar_hour.get_eight_char()
    lunar_day = lunar_hour.get_lunar_day()
    lunar_month = lunar_day.get_lunar_month()

    year_ganzhi = eight_char.get_year().get_name()
    month_num = int(lunar_month.get_month())
    day_num = int(lunar_day.get_day())
    hour_index = _hour_to_branch_index(birth.hour)

    y = _YEAR_WEIGHT.get(year_ganzhi)
    m = _MONTH_WEIGHT.get(str(month_num))
    d = _DAY_WEIGHT.get(str(day_num))
    h = _HOUR_WEIGHT.get(str(hour_index))

    if y is None or m is None or d is None or h is None:
        raise FortuneError(
            module="chenggu",
            code="invariant",
            message=(
                f"[chenggu] weight table miss: "
                f"year={year_ganzhi} month={month_num} day={day_num} hour={hour_index}"
            ),
            details={
                "yearGanzhi": year_ganzhi,
                "monthNum": month_num,
                "dayNum": day_num,
                "hourIndex": hour_index,
            },
        )

    total = _round1(y + m + d + h)
    if total < _WEIGHT_MIN - 0.01 or total > _WEIGHT_MAX + 0.01:
        raise FortuneError(
            module="chenggu",
            code="out-of-range",
            message=(
                f"[chenggu] total weight {total} out of [{_WEIGHT_MIN}, {_WEIGHT_MAX}]"
            ),
            details={
                "total": total,
                "min": _WEIGHT_MIN,
                "max": _WEIGHT_MAX,
                "breakdown": {"y": y, "m": m, "d": d, "h": h},
            },
        )

    poem = _find_poem(total)
    if poem is None:
        raise FortuneError(
            module="chenggu",
            code="invariant",
            message=f"[chenggu] no poem matched for weight {total}",
            details={"total": total, "breakdown": {"y": y, "m": m, "d": d, "h": h}},
        )

    branch_name = _HOUR_BRANCH_NAMES[hour_index]
    month_label = _format_lunar_month(month_num, lunar_month.is_leap())
    day_label = _format_lunar_day(day_num)

    solar_day = solar.get_solar_day()
    meta = {
        "solar": f"{solar_day.__str__()} {birth.hour:02d}:{birth.minute:02d}",
        "lunar": lunar_day.__str__(),
        "yearGanzhi": year_ganzhi,
        "monthLunar": month_num,
        "dayLunar": day_num,
        "hourBranch": branch_name,
        "genderTitle": "乾造" if birth.gender == "male" else "坤造",
    }

    return {
        "meta": meta,
        "input": {
            "calendar": birth.calendar,
            "year": birth.year, "month": birth.month, "day": birth.day,
            "hour": birth.hour, "minute": birth.minute,
            "gender": birth.gender,
            "birthplace": birth.birthplace,
            "longitude": birth.longitude,
        },
        "totalWeight": total,
        "displayWeight": _format_total_weight(total),
        "breakdown": {
            "year": {"label": f"{year_ganzhi}年", "weight": y},
            "month": {"label": f"{month_label}生", "weight": m},
            "day": {"label": f"{day_label}日", "weight": d},
            "hour": {"label": f"{branch_name}时生", "weight": h},
        },
        "poem": {
            "weight": poem["weight"],
            "weightNumber": poem["weightNumber"],
            "level": poem["level"],
            "poem": poem["poem"],
            "description": poem["description"],
        },
    }


def _build_argparser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="qimen-chenggu.calculate",
        description="称骨命盘计算器：BirthInput → ChengguResult JSON",
    )
    p.add_argument("--json", help="完整 JSON 字符串")
    p.add_argument("--stdin", action="store_true", help="从 stdin 读 JSON")
    p.add_argument("--calendar", choices=["solar", "lunar"], default="solar")
    p.add_argument("--year", type=int)
    p.add_argument("--month", type=int)
    p.add_argument("--day", type=int)
    p.add_argument("--hour", type=int, default=12)
    p.add_argument("--minute", type=int, default=0)
    p.add_argument("--gender", choices=["male", "female"], default="male")
    p.add_argument("--birthplace", help="出生城市，自动查表得经度→真太阳时校正")
    p.add_argument("--longitude", type=float, help="经度，优先级高于 birthplace")
    p.add_argument("--pretty", action="store_true")
    return p


def _birth_from_args(args: argparse.Namespace) -> BirthInput:
    if args.json:
        data = json.loads(args.json)
    elif args.stdin:
        data = json.loads(sys.stdin.read())
    else:
        if args.year is None or args.month is None or args.day is None:
            raise FortuneError(
                module="chenggu",
                code="invalid-input",
                message="必须提供 --year/--month/--day 或 --json/--stdin",
            )
        data = {
            "calendar": args.calendar,
            "year": args.year,
            "month": args.month,
            "day": args.day,
            "hour": args.hour,
            "minute": args.minute,
            "gender": args.gender,
            "birthplace": args.birthplace,
            "longitude": args.longitude,
        }

    return BirthInput(
        year=int(data["year"]),
        month=int(data["month"]),
        day=int(data["day"]),
        hour=int(data.get("hour", 12)),
        minute=int(data.get("minute", 0)),
        gender=str(data.get("gender", "male")),
        calendar=str(data.get("calendar", "solar")),
        longitude=data.get("longitude"),
        birthplace=data.get("birthplace"),
    )


def main() -> int:
    args = _build_argparser().parse_args()
    try:
        birth = _birth_from_args(args)
        result = calculate(birth)
    except FortuneError as e:
        json.dump(
            {"error": e.to_dict()},
            sys.stdout,
            ensure_ascii=False,
            indent=2 if args.pretty else None,
        )
        sys.stdout.write("\n")
        return 1

    json.dump(
        result,
        sys.stdout,
        ensure_ascii=False,
        indent=2 if args.pretty else None,
    )
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
