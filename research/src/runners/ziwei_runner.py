"""Python 端紫微 runner：用 iztro-py（module: iztro_py）跑同样的 case。

注意：iztro-py 0.3.4 的 chart 输出始终为 i18n key（如 'tanlangMaj'），
即使传 language='zh-CN'。我们在这里手动调用 i18n.t() 翻译为中文，
对齐 iztro JS 端 'zh-CN' 直接返回中文的行为。
"""

from __future__ import annotations

from typing import Any, Dict


def _hour_to_time_index(hour: int) -> int:
    if hour == 23:
        return 0
    return ((hour + 1) // 2) % 12


_PALACE_OVERRIDE = {
    "friendsPalace": "仆役",
    "soulPalace": "命宫",
}


def _translate_palace_name(key: str) -> str:
    """对齐 iztro JS 端：iztro 返回不带"宫"字的简称（除"命宫"），且"交友"用古名"仆役"。"""

    if key in _PALACE_OVERRIDE:
        return _PALACE_OVERRIDE[key]
    from iztro_py import i18n

    result = i18n.t(f"palaces.{key}")
    if result != f"palaces.{key}":
        if result.endswith("宫"):
            return result[:-1]
        return result
    return key


def _translate_star(key: str) -> str:
    from iztro_py import i18n

    for path in ("stars.major", "stars.minor", "stars.adjective", "stars.lucky", "stars.unlucky"):
        result = i18n.t(f"{path}.{key}")
        if result != f"{path}.{key}":
            return result
    # 命主 / 身主等
    for path in ("brightness",):
        result = i18n.t(f"{path}.{key}")
        if result != f"{path}.{key}":
            return result
    direct = i18n.t(key)
    return direct if direct != key else key


def _translate_stem(key: str) -> str:
    from iztro_py import i18n

    result = i18n.t(f"heavenlyStem.{key}")
    if result != f"heavenlyStem.{key}":
        return result
    return key


def _translate_branch(key: str) -> str:
    from iztro_py import i18n

    result = i18n.t(f"earthlyBranch.{key}")
    if result != f"earthlyBranch.{key}":
        return result
    return key


def run(case_input: Dict[str, Any]) -> Dict[str, Any]:
    from iztro_py import by_lunar, by_solar

    year = case_input["year"]
    month = case_input["month"]
    day = case_input["day"]
    hour = case_input["hour"]
    gender = case_input["gender"]
    calendar = case_input["calendar"]
    gender_name = "男" if gender == "male" else "女"
    date_str = f"{year}-{month:02d}-{day:02d}"
    time_index = _hour_to_time_index(hour)

    if calendar == "lunar":
        chart = by_lunar(date_str, time_index, gender_name, False, True, "zh-CN")
    else:
        chart = by_solar(date_str, time_index, gender_name, True, "zh-CN")

    palaces = []
    for p in chart.palaces:
        major_stars_raw = getattr(p, "major_stars", None) or getattr(p, "majorStars", [])
        minor_stars_raw = getattr(p, "minor_stars", None) or getattr(p, "minorStars", [])
        palaces.append({
            "name": _translate_palace_name(p.name),
            "heavenlyStem": _translate_stem(getattr(p, "heavenly_stem", None) or getattr(p, "heavenlyStem", "")),
            "earthlyBranch": _translate_branch(getattr(p, "earthly_branch", None) or getattr(p, "earthlyBranch", "")),
            "majorStars": sorted([_translate_star(s.name) for s in major_stars_raw]),
            "minorStars": sorted([_translate_star(s.name) for s in minor_stars_raw]),
        })

    return {
        "soul": _translate_star(getattr(chart, "soul", "") or ""),
        "body": _translate_star(getattr(chart, "body", "") or ""),
        "fiveElementsClass": getattr(chart, "five_elements_class", None) or getattr(chart, "fiveElementsClass", None),
        "palaces": palaces,
    }
