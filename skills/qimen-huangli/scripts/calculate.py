"""老黄历 Skill 计算器：HuangliInput → HuangliResult JSON。

模式：
    - day: 单日完整黄历数据（默认）
    - find-good-day: 在未来 N 天内找最适合做某事的吉日（按综合得分排序）

算法源（与 tt-divination/src/modules/huangli/core/huangli.ts 一致）：
    - tyme4py.solar.SolarDay → SixtyCycleDay → 12 建星 / 12 神 / 黄黑道 / 宜忌 / 神煞
    - 9 事由判定走 scripts/data/huangli/matterKeywords.json
    - 黄道时辰：scd.get_hours() 中 twelve_star.ecliptic == "黄道"

CLI：
    python3 calculate.py --year 2026 --month 4 --day 30
    python3 calculate.py --year 2026 --month 4 --day 30 --matter chuxing
    python3 calculate.py --mode find-good-day --year 2026 --month 4 --day 30 \
        --matter qianyue --range-days 7
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
from typing import Any

from tyme4py.solar import SolarDay

from data_loader import load_json
from errors import FortuneError


_MATTER_KEYWORDS: dict[str, list[str]] = load_json("matterKeywords.json")

_SAFE_YEAR_MIN = 1901
_SAFE_YEAR_MAX = 2099

_WEEKDAY_ZH = ("日", "一", "二", "三", "四", "五", "六")

_STEM_CHONG = {
    "甲": "庚", "乙": "辛", "丙": "壬", "丁": "癸", "戊": "甲",
    "己": "乙", "庚": "丙", "辛": "丁", "壬": "戊", "癸": "己",
}


def _assert_valid_ymd(year: int, month: int, day: int) -> None:
    if not (_SAFE_YEAR_MIN <= year <= _SAFE_YEAR_MAX):
        raise FortuneError(
            module="huangli",
            code="out-of-range",
            message=f"year {year} outside [{_SAFE_YEAR_MIN}, {_SAFE_YEAR_MAX}]",
            details={"year": year},
        )
    if not (1 <= month <= 12):
        raise FortuneError(
            module="huangli",
            code="invalid-input",
            message=f"month {month} not in [1,12]",
            details={"year": year, "month": month, "day": day},
        )
    try:
        _dt.date(year, month, day)
    except ValueError as e:
        raise FortuneError(
            module="huangli",
            code="invalid-input",
            message=f"{year}-{month}-{day} 不是合法公历日期",
            details={"year": year, "month": month, "day": day, "error": str(e)},
            cause=e,
        ) from e


def judge_matter(matter: str, recommends: list[str], avoids: list[str]) -> str:
    """事由判定：命中宜→yi，命中忌→ji，否则 ping。"""
    if matter == "general":
        return "ping"
    keywords = _MATTER_KEYWORDS.get(matter, [])
    if any(k in recommends for k in keywords):
        return "yi"
    if any(k in avoids for k in keywords):
        return "ji"
    return "ping"


def _lunar_date_with_naive_year(solar_year: int, solar_month: int, ld: Any) -> dict[str, int]:
    """与 tt-qimen export-path-a.ts 保持一致：
    农历年取自公历年的旁注（不严格按春节切分），
    仅当公历 1 月但农历仍在腊/冬月时 lunarYear = solar_year - 1，
    或公历 12 月但农历已到正月时 lunarYear = solar_year + 1。
    """
    lunar_month_num = int(ld.get_lunar_month().get_month())
    lunar_year = solar_year
    if solar_month == 1 and lunar_month_num >= 11:
        lunar_year = solar_year - 1
    elif solar_month == 12 and lunar_month_num == 1:
        lunar_year = solar_year + 1
    return {
        "year": lunar_year,
        "month": lunar_month_num,
        "day": int(ld.get_day()),
    }


def _huangli_day(year: int, month: int, day: int) -> dict[str, Any]:
    """单日完整黄历。"""
    _assert_valid_ymd(year, month, day)
    sd = SolarDay.from_ymd(year, month, day)
    scd = sd.get_sixty_cycle_day()
    cycle = scd.get_sixty_cycle()
    stem = cycle.get_heaven_stem()
    branch = cycle.get_earth_branch()
    ld = sd.get_lunar_day()

    twelve_star = scd.get_twelve_star()
    ecliptic = twelve_star.get_ecliptic().get_name()

    recommends = [t.get_name() for t in scd.get_recommends()]
    avoids = [t.get_name() for t in scd.get_avoids()]

    gods: list[str] = []
    fiends: list[str] = []
    for g in scd.get_gods():
        name = g.get_name()
        luck_name = g.get_luck().get_name()
        if luck_name == "吉":
            gods.append(name)
        else:
            fiends.append(name)

    opposite = branch.get_opposite()
    chong_stem = _STEM_CHONG.get(stem.get_name(), stem.get_name())
    chong = {
        "zodiac": opposite.get_zodiac().get_name(),
        "ganzhi": f"{chong_stem}{opposite.get_name()}",
    }

    hours: list[dict[str, str]] = []
    for h in scd.get_hours():
        ts = h.get_twelve_star()
        hours.append({
            "name": h.get_name(),
            "ganzhi": h.get_sixty_cycle().get_name(),
            "star": ts.get_name(),
            "ecliptic": ts.get_ecliptic().get_name(),
        })
    lucky_hours = [h for h in hours if h["ecliptic"] == "黄道"]

    weekday_index = sd.get_week().get_index()

    solar_festival = sd.get_festival()
    lunar_festival = ld.get_festival()

    iso_date = f"{year:04d}-{month:02d}-{day:02d}"

    return {
        "year": year, "month": month, "day": day,
        "dateIso": iso_date,
        "weekday": _WEEKDAY_ZH[weekday_index] if 0 <= weekday_index < 7 else "",
        "weekdayIndex": weekday_index,
        "lunarYearGanzhi": ld.get_year_sixty_cycle().get_name(),
        "zodiac": ld.get_year_sixty_cycle().get_earth_branch().get_zodiac().get_name(),
        "lunarMonthDay": f"{ld.get_lunar_month().get_name()}{ld.get_name()}",
        "lunarDate": _lunar_date_with_naive_year(year, month, ld),
        "pillarYear": ld.get_year_sixty_cycle().get_name(),
        "pillarMonth": ld.get_month_sixty_cycle().get_name(),
        "pillarDay": cycle.get_name(),
        "duty": scd.get_duty().get_name(),
        "twelveStar": twelve_star.get_name(),
        "ecliptic": ecliptic,
        "recommends": recommends,
        "avoids": avoids,
        "gods": gods,
        "fiends": fiends,
        "chong": chong,
        "shaDirection": branch.get_ominous().get_name(),
        "fetus": scd.get_fetus_day().get_name(),
        "pengzuGan": stem.get_peng_zu_heaven_stem().get_name(),
        "pengzuZhi": branch.get_peng_zu_earth_branch().get_name(),
        "joyDirection": stem.get_joy_direction().get_name(),
        "wealthDirection": stem.get_wealth_direction().get_name(),
        "fuDirection": stem.get_mascot_direction().get_name(),
        "yangGuiDirection": stem.get_yang_direction().get_name(),
        "yinGuiDirection": stem.get_yin_direction().get_name(),
        "term": sd.get_term().get_name(),
        "solarFestival": solar_festival.get_name() if solar_festival else None,
        "lunarFestival": lunar_festival.get_name() if lunar_festival else None,
        "constellation": sd.get_constellation().get_name(),
        "hours": hours,
        "luckyHours": lucky_hours,
    }


def _score_day(day: dict[str, Any], matter: str) -> int:
    """find-good-day 综合打分。"""
    score = 0
    if day["ecliptic"] == "黄道":
        score += 30
    keywords = _MATTER_KEYWORDS.get(matter, [])
    if any(k in day["recommends"] for k in keywords):
        score += 40
    score += len(day["luckyHours"]) * 5
    return score


def _next_day(year: int, month: int, day: int) -> tuple[int, int, int]:
    d = _dt.date(year, month, day) + _dt.timedelta(days=1)
    return d.year, d.month, d.day


def calculate(
    *,
    mode: str,
    year: int,
    month: int,
    day: int,
    matter: str = "general",
    range_days: int = 7,
) -> dict[str, Any]:
    if mode not in ("day", "find-good-day"):
        raise FortuneError(
            module="huangli",
            code="invalid-input",
            message=f"unsupported mode: {mode}",
            details={"mode": mode},
        )
    if matter not in (*_MATTER_KEYWORDS.keys(), "general"):
        raise FortuneError(
            module="huangli",
            code="invalid-input",
            message=f"unsupported matter: {matter}",
            details={"matter": matter, "supported": list(_MATTER_KEYWORDS.keys()) + ["general"]},
        )

    if mode == "day":
        d = _huangli_day(year, month, day)
        verdict = judge_matter(matter, d["recommends"], d["avoids"])
        return {
            "mode": "day",
            "day": d,
            "matter": {"key": matter, "verdict": verdict},
        }

    if not (1 <= range_days <= 60):
        raise FortuneError(
            module="huangli",
            code="invalid-input",
            message=f"range_days {range_days} 必须在 [1,60]",
            details={"range_days": range_days},
        )

    candidates: list[dict[str, Any]] = []
    cy, cm, cd = year, month, day
    for _ in range(range_days):
        d = _huangli_day(cy, cm, cd)
        verdict = judge_matter(matter, d["recommends"], d["avoids"])
        if verdict == "yi":
            candidates.append({
                "dateIso": d["dateIso"],
                "weekday": d["weekday"],
                "lunarMonthDay": d["lunarMonthDay"],
                "duty": d["duty"],
                "ecliptic": d["ecliptic"],
                "verdict": verdict,
                "luckyHourCount": len(d["luckyHours"]),
                "score": _score_day(d, matter),
            })
        cy, cm, cd = _next_day(cy, cm, cd)

    candidates.sort(key=lambda x: x["score"], reverse=True)
    return {
        "mode": "find-good-day",
        "matter": matter,
        "rangeDays": range_days,
        "from": f"{year:04d}-{month:02d}-{day:02d}",
        "candidates": candidates[:7],
    }


def _build_argparser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="qimen-huangli.calculate",
        description="老黄历计算器：HuangliInput → HuangliResult JSON",
    )
    p.add_argument(
        "--mode",
        choices=["day", "find-good-day"],
        default="day",
    )
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--month", type=int, required=True)
    p.add_argument("--day", type=int, required=True)
    p.add_argument(
        "--matter",
        default="general",
        choices=["general", *_MATTER_KEYWORDS.keys()],
    )
    p.add_argument("--range-days", type=int, default=7)
    p.add_argument("--pretty", action="store_true")
    return p


def main() -> int:
    args = _build_argparser().parse_args()
    try:
        result = calculate(
            mode=args.mode,
            year=args.year, month=args.month, day=args.day,
            matter=args.matter,
            range_days=args.range_days,
        )
    except FortuneError as e:
        json.dump({"error": e.to_dict()}, sys.stdout, ensure_ascii=False,
                  indent=2 if args.pretty else None)
        sys.stdout.write("\n")
        return 1

    json.dump(result, sys.stdout, ensure_ascii=False,
              indent=2 if args.pretty else None)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
