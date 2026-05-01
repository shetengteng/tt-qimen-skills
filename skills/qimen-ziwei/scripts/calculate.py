"""紫微斗数 Skill 计算器：ZiweiInput → ZiweiResult JSON（PoC 版本）。

底层算法：py-iztro（同 tt-divination 的 iztro 同源算法），仅做以下封装：
    1. 入参校验 + true_solar_time 校正（按 birthCity 自动）
    2. hour/minute → time_index（含早子/晚子时区分）
    3. 调 py_iztro.Astro.by_solar / by_lunar
    4. 后处理：副星/辅星按 tt-qimen 的白名单（IMPORTANT_AUX_STARS 10 + MALEFIC_STARS 6）过滤
    5. 输出 fixture-aligned 结构（soul/body/fiveElementsClass/palaces[12]）

PoC 范围（与 design §11 一致）：
    - 12 宫主辅星 ✓
    - soul/body/fiveElementsClass ✓
    - 本命四化 / 大限 / 流年 / 三方四正 / 论命卡片 → 后续 P3.8+

CLI：
    python3 calculate.py --calendar lunar --year 1990 --month 4 --day 27 --hour 12 --gender male
    python3 calculate.py --calendar solar --year 1985 --month 9 --day 12 --hour 14 --minute 30 --gender female
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Literal


_IMPORTANT_AUX_STARS = {
    "左辅", "右弼", "文昌", "文曲", "天魁", "天钺",
    "禄存", "天马", "红鸾", "天喜",
}
_MALEFIC_STARS = {
    "擎羊", "陀罗", "火星", "铃星", "地空", "地劫",
}
_WHITELIST = _IMPORTANT_AUX_STARS | _MALEFIC_STARS


def _hour_minute_to_time_index(hour: int, minute: int) -> int:
    """hour, minute → iztro time_index 0-12（早子/晚子分开）。

    映射：
      00:00-00:59 → 0  早子时
      01:00-02:59 → 1  丑时
      03:00-04:59 → 2  寅时
      05:00-06:59 → 3  卯时
      07:00-08:59 → 4  辰时
      09:00-10:59 → 5  巳时
      11:00-12:59 → 6  午时
      13:00-14:59 → 7  未时
      15:00-16:59 → 8  申时
      17:00-18:59 → 9  酉时
      19:00-20:59 → 10 戌时
      21:00-22:59 → 11 亥时
      23:00-23:59 → 12 晚子时
    """
    if hour < 0 or hour > 23 or minute < 0 or minute > 59:
        raise ValueError(f"invalid time {hour}:{minute:02d}")
    if hour == 0:
        return 0
    if hour == 23:
        return 12
    return ((hour + 1) // 2)


_SIHUA_NAMES = {"禄": "lu", "权": "quan", "科": "ke", "忌": "ji"}


def _load_readings() -> dict[str, Any]:
    """懒加载 ziwei readings 数据。"""
    from data_loader import load_json
    return load_json("readings.json")


def _build_palace_major_readings(palaces: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """对每宫的 majorStars 找对应论命卡片。

    输出：list[{palaceName, palaceKey, star, starKey, text, verdict}]
    """
    rd = _load_readings()
    pmajor = rd["palaceMajor"]
    zh_major = rd["zhMajorToKey"]
    zh_palace = rd["zhPalaceToKey"]

    out: list[dict[str, Any]] = []
    for p in palaces:
        palace_key = zh_palace.get(p["name"])
        if not palace_key:
            continue
        for star_name in p["majorStars"]:
            star_key = zh_major.get(star_name)
            if not star_key:
                continue
            entry = pmajor.get(star_key, {}).get(palace_key)
            if not entry:
                continue
            out.append({
                "palaceName": p["name"],
                "palaceKey": palace_key,
                "star": star_name,
                "starKey": star_key,
                "text": entry["text"],
                "verdict": entry["verdict"],
            })
    return out


def _build_minor_star_readings(palaces: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """对每宫的 minorStars（六吉六煞 + 红鸾天喜）找对应论断。"""
    rd = _load_readings()
    msd = rd["minorStars"]
    zh_minor = rd["zhMinorStarToKey"]
    zh_palace = rd["zhPalaceToKey"]

    out: list[dict[str, Any]] = []
    for p in palaces:
        palace_key = zh_palace.get(p["name"])
        if not palace_key:
            continue
        for star_name in p["minorStars"]:
            star_key = zh_minor.get(star_name)
            if not star_key:
                continue
            entry = msd.get(star_key, {}).get(palace_key)
            if not entry:
                continue
            out.append({
                "palaceName": p["name"],
                "palaceKey": palace_key,
                "star": star_name,
                "starKey": star_key,
                "text": entry["text"],
                "verdict": entry["verdict"],
            })
    return out


def _filter_minor(stars: list[dict[str, Any]] | None) -> list[str]:
    """把 minor_stars 或 adjective_stars 按白名单过滤，仅保留 6 煞 + 10 辅。"""
    if not stars:
        return []
    return [s["name"] for s in stars if s["name"] in _WHITELIST]


def _to_fixture_palace(p: dict[str, Any]) -> dict[str, Any]:
    """py-iztro palace dict → fixture-aligned palace dict（增强版）。

    fixture 字段：name, heavenlyStem, earthlyBranch, majorStars, minorStars
    新增字段：isBody, isOriginal, decadal, mutagen（如有），minorStarsRaw（含 sihua）
    """
    major = [s["name"] for s in (p.get("major_stars") or [])]
    minor = _filter_minor(p.get("minor_stars")) + _filter_minor(p.get("adjective_stars"))

    out: dict[str, Any] = {
        "name": p["name"],
        "heavenlyStem": p["heavenly_stem"],
        "earthlyBranch": p["earthly_branch"],
        "majorStars": major,
        "minorStars": minor,
        "isBody": bool(p.get("is_body_palace")),
        "isOriginal": bool(p.get("is_original_palace")),
    }

    if p.get("decadal"):
        out["decadal"] = {
            "range": p["decadal"].get("range"),
            "heavenlyStem": p["decadal"].get("heavenly_stem"),
            "earthlyBranch": p["decadal"].get("earthly_branch"),
        }

    if p.get("ages"):
        out["xiaoxianAges"] = p["ages"]

    return out


def _extract_natal_sihua(palaces_raw: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """本命四化（按出生年天干）：扫描所有 palace 中 stars 的 mutagen 字段。

    输出：{lu: {star, palaceName, palaceIdx}, quan: ..., ke: ..., ji: ...}
    """
    out: dict[str, dict[str, Any]] = {}
    for p in palaces_raw:
        all_stars = (
            (p.get("major_stars") or [])
            + (p.get("minor_stars") or [])
            + (p.get("adjective_stars") or [])
        )
        for s in all_stars:
            mu = s.get("mutagen")
            if mu and mu in _SIHUA_NAMES:
                key = _SIHUA_NAMES[mu]
                out[key] = {
                    "mutagen": mu,
                    "star": s["name"],
                    "palaceName": p["name"],
                    "palaceIdx": p["index"],
                    "earthlyBranch": p["earthly_branch"],
                }
    return out


_SANFANG_OFFSETS = {
    # 三方四正：本命宫 + 财帛（顺数 4）+ 官禄（逆数 4）+ 迁移（对宫 6）
    # offsets 是按 palaces 数组（地支顺序）的索引偏移
    "ming": 0,       # 本命宫
    "qianyi": 6,     # 对宫迁移
    "caibo": 4,      # 三合位之一（财帛）
    "guanlu": 8,     # 三合位之一（官禄）
}


def _build_sanfang_sizheng(palaces: list[dict[str, Any]]) -> dict[str, Any]:
    """三方四正：以命宫为锚点，给出本命/对宫/三合宫名称。

    紫微 12 宫按 0..11 索引（地支顺序），命宫位置由 palaces 数据中 name="命宫" 决定。
    返回 {benming, duigong, sanhe[2], summary}
    """
    ming_idx = next((i for i, p in enumerate(palaces) if p["name"] == "命宫"), -1)
    if ming_idx < 0:
        return {"benming": None, "duigong": None, "sanhe": [], "summary": "未找到命宫"}

    duigong_idx = (ming_idx + 6) % 12
    sanhe1_idx = (ming_idx + 4) % 12
    sanhe2_idx = (ming_idx + 8) % 12

    return {
        "benming": palaces[ming_idx]["name"],
        "duigong": palaces[duigong_idx]["name"],
        "sanhe": [palaces[sanhe1_idx]["name"], palaces[sanhe2_idx]["name"]],
        "summary": (
            f"本命 {palaces[ming_idx]['name']} ↔ 对宫 {palaces[duigong_idx]['name']}；"
            f"三合：{palaces[sanhe1_idx]['name']} + {palaces[sanhe2_idx]['name']}"
        ),
    }


def _build_horoscope(astrolabe, target_date: str | None = None) -> dict[str, Any]:
    """py-iztro horoscope() 调用 + 整理。

    返回 {decadal, age, yearly, monthly} 主要 4 层（不要 daily/hourly，太碎）。
    每层都有 mutagen 列表。
    """
    if target_date is None:
        from datetime import datetime
        target_date = datetime.now().strftime("%Y-%-m-%-d")

    h = astrolabe.horoscope(target_date)
    hd = h.model_dump() if hasattr(h, "model_dump") else h

    def _level(key: str) -> dict[str, Any] | None:
        lv = hd.get(key)
        if not lv:
            return None
        return {
            "name": lv.get("name"),
            "index": lv.get("index"),
            "heavenlyStem": lv.get("heavenly_stem"),
            "earthlyBranch": lv.get("earthly_branch"),
            "palaceNames": lv.get("palace_names"),
            "mutagen": lv.get("mutagen"),
        }

    return {
        "targetDate": target_date,
        "lunarDate": hd.get("lunar_date"),
        "decadal": _level("decadal"),
        "age": _level("age"),
        "yearly": _level("yearly"),
        "monthly": _level("monthly"),
    }


def _build_decadals_12(palaces: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """12 段大限：palaces 已含 decadal 字段，按地支顺序汇总。"""
    out: list[dict[str, Any]] = []
    for p in palaces:
        d = p.get("decadal")
        if not d:
            continue
        out.append({
            "palaceName": p["name"],
            "range": d.get("range"),
            "heavenlyStem": d.get("heavenlyStem"),
            "earthlyBranch": d.get("earthlyBranch"),
        })
    return sorted(out, key=lambda x: (x.get("range") or [999, 999])[0])


def _build_flow_years_10(astrolabe) -> list[dict[str, Any]]:
    """流年 10 段：当年起 10 年，逐年调 horoscope。"""
    from datetime import datetime
    cur = datetime.now().year
    out: list[dict[str, Any]] = []
    for i in range(10):
        target = f"{cur + i}-6-15"  # 用年中日期避免年首边界
        h = astrolabe.horoscope(target)
        hd = h.model_dump() if hasattr(h, "model_dump") else h
        yearly = hd.get("yearly") or {}
        out.append({
            "year": cur + i,
            "ganzhi": (yearly.get("heavenly_stem", "") + yearly.get("earthly_branch", "")) or None,
            "heavenlyStem": yearly.get("heavenly_stem"),
            "earthlyBranch": yearly.get("earthly_branch"),
            "mutagen": yearly.get("mutagen"),
            "current": i == 0,
        })
    return out


def calculate(
    *,
    calendar: Literal["solar", "lunar"],
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int = 0,
    gender: Literal["male", "female"],
    is_leap_month: bool = False,
    fix_leap: bool = True,
    birth_city: str | None = None,
    longitude: float | None = None,
) -> dict[str, Any]:
    from py_iztro import Astro

    from errors import FortuneError
    from city_longitude import get_city_longitude
    from true_solar_time import apply_true_solar_time

    if year < 1900 or year > 2100:
        raise FortuneError(
            module="ziwei",
            code="out-of-range",
            message=f"出生年 {year} 超出 [1900, 2100]",
            details={"field": "year", "value": year},
        )
    if month < 1 or month > 12:
        raise FortuneError(
            module="ziwei",
            code="out-of-range",
            message=f"月份 {month} 不在 [1, 12]",
            details={"field": "month", "value": month},
        )
    if day < 1 or day > 31:
        raise FortuneError(
            module="ziwei",
            code="out-of-range",
            message=f"日 {day} 不在 [1, 31]",
            details={"field": "day", "value": day},
        )

    resolved_lon = longitude
    if resolved_lon is None and birth_city:
        resolved_lon = get_city_longitude(birth_city)

    from true_solar_time import true_solar_time_offset, _day_of_year
    eff_year, eff_month, eff_day, eff_hour, eff_minute = year, month, day, hour, minute
    tst_offset_min = 0
    if resolved_lon is not None:
        tst_offset_min = round(true_solar_time_offset(resolved_lon, _day_of_year(year, month, day)))
        eff_year, eff_month, eff_day, eff_hour, eff_minute = apply_true_solar_time(
            year, month, day, hour, minute, resolved_lon
        )

    time_index = _hour_minute_to_time_index(eff_hour, eff_minute)

    gender_cn = "男" if gender == "male" else "女"

    a = Astro()
    if calendar == "solar":
        date_str = f"{eff_year}-{eff_month}-{eff_day}"
        chart = a.by_solar(date_str, time_index, gender_cn, fix_leap, "zh-CN")
    else:
        # py-iztro 的 by_lunar 不支持 is_leap_month；闰月通过日期字符串前缀'闰'？
        # 实际验证：py-iztro 的 fix_leap=True 是策略而非显式标识，闰月需要看其内部
        # 这里先按 fix_leap 走，与 fixture 比对
        date_str = f"{eff_year}-{eff_month}-{eff_day}"
        chart = a.by_lunar(date_str, time_index, gender_cn, fix_leap, "zh-CN")

    d = chart.model_dump()

    palaces = [_to_fixture_palace(p) for p in d["palaces"]]

    natal_sihua = _extract_natal_sihua(d["palaces"])
    sanfang = _build_sanfang_sizheng(palaces)
    decadals = _build_decadals_12(palaces)
    palace_major_readings = _build_palace_major_readings(palaces)
    minor_star_readings = _build_minor_star_readings(palaces)

    horoscope = None
    flow_years = None
    try:
        horoscope = _build_horoscope(chart)
        flow_years = _build_flow_years_10(chart)
    except Exception as e:  # noqa: BLE001
        # py-iztro horoscope 偶尔 ICU 时区问题；不让它阻塞主链路
        horoscope = {"error": str(e)}

    return {
        "soul": d["soul"],
        "body": d["body"],
        "fiveElementsClass": d["five_elements_class"],
        "palaces": palaces,
        "natalSihua": natal_sihua,
        "sanfangSizheng": sanfang,
        "decadals": decadals,
        "horoscope": horoscope,
        "flowYears": flow_years,
        "palaceMajorReadings": palace_major_readings,
        "minorStarReadings": minor_star_readings,
        "meta": {
            "solar": d.get("solar_date"),
            "lunar": d.get("lunar_date"),
            "chineseDate": d.get("chinese_date"),
            "earthlyBranchOfSoulPalace": d.get("earthly_branch_of_soul_palace"),
            "earthlyBranchOfBodyPalace": d.get("earthly_branch_of_body_palace"),
            "trueSolarOffsetMinutes": tst_offset_min,
            "longitude": resolved_lon,
            "birthCity": birth_city,
        },
        "input": {
            "calendar": calendar,
            "year": year,
            "month": month,
            "day": day,
            "hour": hour,
            "minute": minute,
            "gender": gender,
            "isLeapMonth": is_leap_month,
            "fixLeap": fix_leap,
        },
    }


def _build_argparser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="qimen-ziwei.calculate",
        description="紫微斗数 PoC 计算器（py-iztro）",
    )
    p.add_argument("--calendar", choices=["solar", "lunar"], required=True)
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--month", type=int, required=True)
    p.add_argument("--day", type=int, required=True)
    p.add_argument("--hour", type=int, required=True)
    p.add_argument("--minute", type=int, default=0)
    p.add_argument("--gender", choices=["male", "female"], required=True)
    p.add_argument("--leap-month", action="store_true", help="农历闰月（仅 calendar=lunar 有意义）")
    p.add_argument("--no-fix-leap", action="store_false", dest="fix_leap")
    p.add_argument("--birth-city")
    p.add_argument("--longitude", type=float)
    p.add_argument("--pretty", action="store_true")
    return p


def main() -> int:
    args = _build_argparser().parse_args()
    from errors import FortuneError
    try:
        result = calculate(
            calendar=args.calendar,
            year=args.year,
            month=args.month,
            day=args.day,
            hour=args.hour,
            minute=args.minute,
            gender=args.gender,
            is_leap_month=args.leap_month,
            fix_leap=args.fix_leap,
            birth_city=args.birth_city,
            longitude=args.longitude,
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
