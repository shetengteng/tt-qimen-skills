"""八字 Skill 计算器：BirthInput → BaziChart JSON。

输入：JSON / CLI 参数（calendar, year, month, day, hour, minute, gender, birthplace?, longitude?）
输出：BaziChart JSON（pillars, dayMaster, elements, strength, decades, pattern, ... ）

字段对齐策略：
    - 与 research/fixtures-ttqimen/bazi-cases.json 100% 对齐的核心字段（path A 已实证）：
      pillars.{year,month,day,hour}, dayMaster, childLimit, decades(10 段)
    - 给 LLM 解读补充：pillars.*.nayin/tenGod/hideStems, elements 权重, strength 旺衰,
      favorable/unfavorable, pattern 粗版, meta 人类可读时间
    - 暂不输出（P3.2+ 补）：flowYears, shensha 详表, interpret 模板段

CLI 用法：
    python3 calculate.py --calendar solar --year 1990 --month 5 --day 20 \
        --hour 12 --minute 0 --gender male --birthplace 北京
    python3 calculate.py --json '{"calendar":"solar","year":1990,...}'
    cat input.json | python3 calculate.py --stdin
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from typing import Any, Optional

from tyme4py.eightchar import ChildLimit, Gender
from tyme4py.eightchar.provider.impl import (
    DefaultChildLimitProvider,
)  # noqa: F401  保活默认 provider

from data_loader import load_json
from errors import FortuneError
from solar_lunar import BirthInput, to_solar_time
from ganzhi import (
    branch_element,
    branch_yinyang,
    stem_element,
    stem_yinyang,
)


_TEN_STAR_NAMES = (
    "比肩", "劫财",
    "食神", "伤官",
    "偏财", "正财",
    "七杀", "正官",
    "偏印", "正印",
)


_ELEMENT_KEYS: dict[str, str] = {
    "木": "wood",
    "火": "fire",
    "土": "earth",
    "金": "metal",
    "水": "water",
}


_HOUR_LABELS = (
    "子时", "丑时", "寅时", "卯时", "辰时", "巳时",
    "午时", "未时", "申时", "酉时", "戌时", "亥时",
)


_SHENG: dict[str, str] = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
_KE: dict[str, str] = {"木": "土", "火": "金", "土": "水", "金": "木", "水": "火"}


def _ten_star(stem_name: str, day_master_name: str) -> str:
    """计算天干相对日主的十神名。

    用 tyme4py 的 HeavenStem.get_ten_star，索引→中文名映射与 tt-qimen 一致。
    """
    from tyme4py.sixtycycle import HeavenStem

    dm = HeavenStem.from_name(day_master_name)
    s = HeavenStem.from_name(stem_name)
    idx = dm.get_ten_star(s).get_index()
    return _TEN_STAR_NAMES[idx]


def _hide_stems(branch_name: str) -> list[dict[str, Any]]:
    """从 tyme4py 取地支藏干，权重按 tt-qimen 规则映射（0.7 / 0.2 / 0.1）。"""
    from tyme4py.sixtycycle import EarthBranch

    eb = EarthBranch.from_name(branch_name)
    hide_list = eb.get_hide_heaven_stems()

    if len(hide_list) == 1:
        h = hide_list[0]
        return [{
            "gan": h.get_heaven_stem().get_name(),
            "element": h.get_heaven_stem().get_element().get_name(),
            "weight": 0.7,
            "type": "main",
        }]

    out: list[dict[str, Any]] = []
    for h in hide_list:
        t = h.get_type()
        t_val = t.value if hasattr(t, "value") else t
        if t_val == 2:
            weight, kind = 0.7, "main"
        elif t_val == 1:
            weight, kind = 0.2, "middle"
        else:
            weight, kind = 0.1, "residual"
        out.append({
            "gan": h.get_heaven_stem().get_name(),
            "element": h.get_heaven_stem().get_element().get_name(),
            "weight": weight,
            "type": kind,
        })
    return out


def _build_pillar(
    cycle_name: str,
    day_master_name: str,
    is_day_pillar: bool,
) -> dict[str, Any]:
    """单柱信息：干 / 支 / 五行 / 阴阳 / 纳音 / 十神 / 藏干。"""
    from tyme4py.sixtycycle import SixtyCycle

    cycle = SixtyCycle.from_name(cycle_name)
    stem = cycle.get_heaven_stem()
    branch = cycle.get_earth_branch()

    gan_name = stem.get_name()
    zhi_name = branch.get_name()

    return {
        "gan": gan_name,
        "zhi": zhi_name,
        "ganzhi": cycle_name,
        "ganElement": stem_element(gan_name),
        "zhiElement": branch_element(zhi_name),
        "ganYinYang": stem_yinyang(gan_name),
        "zhiYinYang": branch_yinyang(zhi_name),
        "nayin": cycle.get_sound().get_name(),
        "tenGod": "日主" if is_day_pillar else _ten_star(gan_name, day_master_name),
        "hideStems": _hide_stems(zhi_name),
    }


def _sum_elements(
    pillars: list[dict[str, Any]],
    month_zhi_element: str,
) -> dict[str, float]:
    """五行权重求和：天干 1.0 + 藏干（0.7/0.2/0.1）；月令本气 ×1.5。"""
    score: dict[str, float] = {"wood": 0, "fire": 0, "earth": 0, "metal": 0, "water": 0}
    for p in pillars:
        score[_ELEMENT_KEYS[p["ganElement"]]] += 1.0
        for h in p["hideStems"]:
            score[_ELEMENT_KEYS[h["element"]]] += h["weight"]

    month_key = _ELEMENT_KEYS[month_zhi_element]
    score[month_key] = round(score[month_key] * 1.5, 3)
    return score


def _judge_strength(elements: dict[str, float], dm_element: str) -> str:
    total = sum(elements.values()) or 1.0
    me = elements[_ELEMENT_KEYS[dm_element]]
    avg = total / 5
    ratio = me / avg
    if ratio >= 1.6:
        return "极旺"
    if ratio >= 1.2:
        return "偏旺"
    if ratio >= 0.8:
        return "中和"
    if ratio >= 0.4:
        return "偏弱"
    return "极弱"


def _pick_favorable(strength: str, dm_element: str) -> dict[str, list[str]]:
    """喜用 / 忌神（MVP 简化规则，与 tt-qimen 一致）。"""
    is_strong = strength in ("极旺", "偏旺")
    is_weak = strength in ("极弱", "偏弱")

    def _inverse(m: dict[str, str], target: str) -> str:
        for k, v in m.items():
            if v == target:
                return k
        return target

    if is_weak:
        yin = _inverse(_SHENG, dm_element)
        return {
            "favorable": [yin, dm_element],
            "unfavorable": [_KE[dm_element], _SHENG[dm_element]],
        }
    if is_strong:
        guan = _inverse(_KE, dm_element)
        shang = _SHENG[dm_element]
        return {
            "favorable": [guan, shang],
            "unfavorable": [dm_element, _inverse(_SHENG, dm_element)],
        }
    return {
        "favorable": [_SHENG[dm_element], _KE[dm_element]],
        "unfavorable": [],
    }


_PATTERN_TENGOD_MAP = {
    "正官": "正官格",
    "七杀": "七杀格",
    "正财": "正财格",
    "偏财": "偏财格",
    "正印": "正印格",
    "偏印": "偏印格",
    "食神": "食神格",
    "伤官": "伤官格",
}

_PATTERN_COMMENT = {
    "正官格": "正气端方，宜守正道而成名",
    "七杀格": "锋芒外显，制化得宜可立威权",
    "正财格": "勤俭务实，按部就班可成富局",
    "偏财格": "机变灵活，长袖善舞而聚财",
    "正印格": "学识深厚，得长辈与文凭之助",
    "偏印格": "心思缜密，宜技术 / 玄学 / 宗教",
    "食神格": "温润和顺，重生活与艺术",
    "伤官格": "才华横溢，需配印或财方为大用",
    "建禄格": "自坐根气，独立自强可成大事",
    "月刃格": "刚强果断，宜动不宜静，得制可贵",
    "杂气格": "财官印俱在墓库，需冲开方显",
}

_ZAQI_BRANCHES = {"辰", "戌", "丑", "未"}


_FLOW_YEAR_HINTS = load_json("flowYearHints.json")
_FLOW_YEAR_V2 = _FLOW_YEAR_HINTS["v2"]
_FLOW_YEAR_V1 = _FLOW_YEAR_HINTS["v1"]


def _judge_tendency(element: str, favorable: list[str], unfavorable: list[str]) -> str:
    if element in favorable:
        return "favorable"
    if element in unfavorable:
        return "unfavorable"
    return "neutral"


# ---------------------------------------------------------------------------
# 神煞详表（基于经典对照表，覆盖核心 8 大神煞）
#
# 算法源自《三命通会》《渊海子平》经典口诀：
#   - 天乙贵人（年/日干 → 见地支）
#   - 文昌贵人（年/日干 → 见地支）
#   - 桃花（年/日支 → 见地支）
#   - 驿马（年/日支 → 见地支）
#   - 华盖（年/日支 → 见地支）
#   - 羊刃（日干 → 见地支）
#   - 红艳（日干 → 见地支）
#   - 亡神（年/日支 → 见地支）
#
# tt-divination 用 `lunisolar/plugin-char8ex` 50+ 神煞规则；这里精选 8 大常用，
# 后续可继续补充。每条神煞输出 ShenshaHit 结构，含 pillar / category / short。
# ---------------------------------------------------------------------------

_TIANYI_NOBLE = {
    "甲": ["丑", "未"], "戊": ["丑", "未"], "庚": ["丑", "未"],
    "乙": ["子", "申"], "己": ["子", "申"],
    "丙": ["亥", "酉"], "丁": ["亥", "酉"],
    "壬": ["卯", "巳"], "癸": ["卯", "巳"],
    "辛": ["寅", "午"],
}

_WENCHANG = {
    "甲": "巳", "乙": "午", "丙": "申", "丁": "酉", "戊": "申",
    "己": "酉", "庚": "亥", "辛": "子", "壬": "寅", "癸": "卯",
}

_PEACH_BLOSSOM = {
    "申": "酉", "子": "酉", "辰": "酉",
    "寅": "卯", "午": "卯", "戌": "卯",
    "巳": "午", "酉": "午", "丑": "午",
    "亥": "子", "卯": "子", "未": "子",
}

_YIMA = {
    "申": "寅", "子": "寅", "辰": "寅",
    "寅": "申", "午": "申", "戌": "申",
    "巳": "亥", "酉": "亥", "丑": "亥",
    "亥": "巳", "卯": "巳", "未": "巳",
}

_HUAGAI = {
    "申": "辰", "子": "辰", "辰": "辰",
    "寅": "戌", "午": "戌", "戌": "戌",
    "巳": "丑", "酉": "丑", "丑": "丑",
    "亥": "未", "卯": "未", "未": "未",
}

_YANGREN = {
    "甲": "卯", "乙": "辰", "丙": "午", "丁": "未", "戊": "午",
    "己": "未", "庚": "酉", "辛": "戌", "壬": "子", "癸": "丑",
}

_HONGYAN = {
    "甲": "午", "乙": "午",
    "丙": "寅", "丁": "未",
    "戊": "辰", "己": "辰",
    "庚": "戌", "辛": "酉",
    "壬": "子", "癸": "申",
}

_WANGSHEN = {
    "申": "亥", "子": "亥", "辰": "亥",
    "寅": "巳", "午": "巳", "戌": "巳",
    "巳": "申", "酉": "申", "丑": "申",
    "亥": "寅", "卯": "寅", "未": "寅",
}


_SHENSHA_DEFS = [
    ("天乙贵人", _TIANYI_NOBLE, "stem", "auspicious", "命中贵人扶持，逢凶化吉"),
    ("文昌贵人", _WENCHANG, "stem", "auspicious", "聪慧文采、利学业考试"),
    ("桃花", _PEACH_BLOSSOM, "branch", "neutral", "异性缘 / 人缘旺，需自律"),
    ("驿马", _YIMA, "branch", "neutral", "动象、远行、迁徙、变化"),
    ("华盖", _HUAGAI, "branch", "neutral", "孤高、艺术、宗教、玄学"),
    ("羊刃", _YANGREN, "stem", "inauspicious", "刚强、激烈、需制化"),
    ("红艳", _HONGYAN, "stem", "neutral", "情感丰沛、桃花重"),
    ("亡神", _WANGSHEN, "branch", "inauspicious", "暗损、谋私心思重"),
]


def _detect_shensha(
    pillars: dict[str, dict[str, Any]],
    day_master_name: str,
    day_master_branch: str,
    year_branch: str,
) -> list[dict[str, Any]]:
    """4 柱神煞探测：返回 ShenshaHit list（含 pillar/name/category/short）。

    每个 pillar 检查 8 大神煞：
        - stem 类（天乙/文昌/羊刃/红艳）以日干为锚点
        - branch 类（桃花/驿马/华盖/亡神）以年支或日支为锚点
    """
    hits: list[dict[str, Any]] = []

    for pname, pillar in pillars.items():
        zhi = pillar["zhi"]
        for ssname, table, ref_kind, category, short in _SHENSHA_DEFS:
            if ref_kind == "stem":
                refs = table.get(day_master_name)
            else:
                refs_y = table.get(year_branch)
                refs_d = table.get(day_master_branch)
                refs = []
                if refs_y is not None:
                    refs = [refs_y] if isinstance(refs_y, str) else list(refs_y)
                if refs_d is not None and refs_d not in refs:
                    if isinstance(refs_d, str):
                        refs.append(refs_d)
                    else:
                        refs.extend(refs_d)

            if refs is None:
                continue
            if isinstance(refs, str):
                refs = [refs]
            if zhi in refs:
                hits.append({
                    "name": ssname,
                    "pillar": pname,
                    "category": category,
                    "short": short,
                })

    return hits


def _build_flow_years(
    start_year: int,
    day_master_name: str,
    favorable: list[str],
    unfavorable: list[str],
    strength: str,
) -> list[dict[str, Any]]:
    """流年 10 段（当年起 10 年）。

    与 tt-divination/src/modules/bazi/core/bazi.ts > buildFlowYears 一致：
        1. SixtyCycleYear.from_year(year) → ganzhi
        2. tenGod = 年柱天干十神
        3. tendency = 元素 vs 喜用/忌神
        4. v2 表（ganzhi_strength） 优先 → fallback v1 表（tenGod_tendency）
        5. 输出 hint + tags
    """
    from tyme4py.sixtycycle import SixtyCycleYear

    out: list[dict[str, Any]] = []
    for i in range(10):
        year = start_year + i
        sixty_year = SixtyCycleYear.from_year(year)
        cycle = sixty_year.get_sixty_cycle()
        stem = cycle.get_heaven_stem()
        branch = cycle.get_earth_branch()
        gan_name = stem.get_name()
        zhi_name = branch.get_name()
        element = stem.get_element().get_name()
        ganzhi = cycle.get_name()
        ten_god = _ten_star(gan_name, day_master_name)
        tendency = _judge_tendency(element, favorable, unfavorable)

        v2_key = f"{ganzhi}_{strength}"
        hint_obj = _FLOW_YEAR_V2.get(v2_key)
        if hint_obj is None:
            v1_key = f"{ten_god}_{tendency}"
            hint_obj = _FLOW_YEAR_V1.get(v1_key) or {"hint": "", "tags": []}

        out.append({
            "year": year,
            "ganzhi": ganzhi,
            "gan": gan_name,
            "zhi": zhi_name,
            "element": element,
            "tenGod": ten_god,
            "tendency": tendency,
            "hint": hint_obj.get("hint", ""),
            "tags": list(hint_obj.get("tags", [])),
            "current": i == 0,
        })
    return out


def _detect_pattern(
    month_pillar: dict[str, Any],
    year_pillar: dict[str, Any],
    hour_pillar: dict[str, Any],
    day_master_name: str,
) -> dict[str, Any]:
    """格局识别（完整版，对齐 tt-divination/src/modules/bazi/core/pattern.ts）。

    步骤：
        1. 取月支本气十神
        2. 比肩 / 劫财 → 建禄 / 月刃
        3. 其他十神 → 候选格局名
        4. 透干判断：year / month / hour 哪一柱天干十神 == 候选十神
        5. 月支为辰戌丑未（杂气库）+ 本气未透 → 退化为杂气格
    """
    month_main_ten_god = month_pillar.get("_monthMainTenGod") or "比肩"

    if month_main_ten_god in ("比肩", "劫财"):
        is_yang_day = stem_yinyang(day_master_name) == "阳"
        if month_main_ten_god == "比肩":
            name = "建禄格"
        else:
            name = "月刃格" if is_yang_day else "建禄格"
        return {
            "name": name,
            "monthMainTenGod": month_main_ten_god,
            "through": None,
            "comment": _PATTERN_COMMENT[name],
        }

    candidate = _PATTERN_TENGOD_MAP.get(month_main_ten_god)
    if not candidate:
        return {
            "name": "杂气格",
            "monthMainTenGod": month_main_ten_god,
            "through": None,
            "comment": _PATTERN_COMMENT["杂气格"],
        }

    through: Optional[str] = None
    if year_pillar.get("tenGod") == month_main_ten_god:
        through = "year"
    elif month_pillar.get("tenGod") == month_main_ten_god:
        through = "month"
    elif hour_pillar.get("tenGod") == month_main_ten_god:
        through = "hour"

    if not through and month_pillar["zhi"] in _ZAQI_BRANCHES:
        return {
            "name": "杂气格",
            "monthMainTenGod": month_main_ten_god,
            "through": None,
            "comment": _PATTERN_COMMENT["杂气格"],
        }

    return {
        "name": candidate,
        "monthMainTenGod": month_main_ten_god,
        "through": through,
        "comment": _PATTERN_COMMENT[candidate],
    }


def _format_hour_label(hour: int) -> str:
    if hour in (23, 0):
        return _HOUR_LABELS[0]
    idx = ((hour + 1) // 2) % 12
    return _HOUR_LABELS[idx]


def calculate(birth: BirthInput) -> dict[str, Any]:
    """八字主入口。返回完整的 BaziChart JSON 结构。"""
    try:
        return _calculate_internal(birth)
    except FortuneError:
        raise
    except Exception as e:
        raise FortuneError(
            module="bazi",
            code="invalid-input",
            message=f"calculate failed: {e}",
            details={"birth": vars(birth)},
            cause=e,
        ) from e


def _calculate_internal(birth: BirthInput) -> dict[str, Any]:
    solar = to_solar_time(birth)
    eight_char = solar.get_lunar_hour().get_eight_char()

    year_gz = eight_char.get_year().get_name()
    month_gz = eight_char.get_month().get_name()
    day_gz = eight_char.get_day().get_name()
    hour_gz = eight_char.get_hour().get_name()

    day_master_stem = eight_char.get_day().get_heaven_stem()
    day_master_name = day_master_stem.get_name()
    day_master_element = day_master_stem.get_element().get_name()
    yy = day_master_stem.get_yin_yang()
    yy_val = yy.value if hasattr(yy, "value") else yy
    day_master_yinyang = "阳" if yy_val == 1 else "阴"

    year_pillar = _build_pillar(year_gz, day_master_name, is_day_pillar=False)
    month_pillar = _build_pillar(month_gz, day_master_name, is_day_pillar=False)
    day_pillar = _build_pillar(day_gz, day_master_name, is_day_pillar=True)
    hour_pillar = _build_pillar(hour_gz, day_master_name, is_day_pillar=False)

    month_zhi_element = month_pillar["zhiElement"]
    month_main_hide = next(
        (h for h in month_pillar["hideStems"] if h["type"] == "main"),
        month_pillar["hideStems"][0],
    )
    month_main_ten_god = _ten_star(month_main_hide["gan"], day_master_name)
    month_pillar["_monthMainTenGod"] = month_main_ten_god

    elements = _sum_elements(
        [year_pillar, month_pillar, day_pillar, hour_pillar],
        month_zhi_element,
    )
    strength = _judge_strength(elements, day_master_element)
    fav = _pick_favorable(strength, day_master_element)
    pattern = _detect_pattern(month_pillar, year_pillar, hour_pillar, day_master_name)

    month_pillar.pop("_monthMainTenGod", None)

    child_limit = ChildLimit(
        solar,
        Gender.MAN if birth.gender == "male" else Gender.WOMAN,
    )

    decades: list[dict[str, Any]] = []
    cur = child_limit.get_start_decade_fortune()
    for _ in range(10):
        cycle = cur.get_sixty_cycle()
        stem = cycle.get_heaven_stem()
        branch = cycle.get_earth_branch()
        ten_god_gan = _ten_star(stem.get_name(), day_master_name)
        ten_god_zhi = _ten_star(
            branch.get_hide_heaven_stem_main().get_name(),
            day_master_name,
        )
        decades.append({
            "ageStart": cur.get_start_age(),
            "ageEnd": cur.get_end_age(),
            "yearStart": cur.get_start_sixty_cycle_year().get_year(),
            "yearEnd": cur.get_end_sixty_cycle_year().get_year(),
            "ganzhi": cycle.get_name(),
            "gan": stem.get_name(),
            "zhi": branch.get_name(),
            "element": stem.get_element().get_name(),
            "tenGod": f"{ten_god_gan} · {ten_god_zhi}",
            "tenGodGan": ten_god_gan,
        })
        cur = cur.next(1)

    pillars_dict = {
        "year": year_pillar,
        "month": month_pillar,
        "day": day_pillar,
        "hour": hour_pillar,
    }
    shensha = _detect_shensha(
        pillars_dict,
        day_master_name,
        day_pillar["zhi"],
        year_pillar["zhi"],
    )

    solar_day = solar.get_solar_day()
    lunar_day = solar_day.get_lunar_day()
    from datetime import datetime
    current_solar_year = datetime.now().year
    flow_years = _build_flow_years(
        current_solar_year,
        day_master_name,
        fav["favorable"],
        fav["unfavorable"],
        strength,
    )

    current_decade_idx: Optional[int] = None
    for i, dec in enumerate(decades):
        if dec["yearStart"] <= current_solar_year <= dec["yearEnd"]:
            current_decade_idx = i
            dec["current"] = True
            break

    meta = {
        "solar": f"{solar_day.__str__()} {_format_hour_label(birth.hour)}",
        "solarEn": f"{solar_day.__str__()} {birth.hour:02d}:{birth.minute:02d}",
        "lunar": lunar_day.__str__(),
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
        "pillars": {
            "year": year_pillar,
            "month": month_pillar,
            "day": day_pillar,
            "hour": hour_pillar,
        },
        "dayMaster": {
            "stem": day_master_name,
            "element": day_master_element,
            "yinYang": day_master_yinyang,
        },
        "elements": elements,
        "strength": strength,
        "favorableElements": fav["favorable"],
        "unfavorableElements": fav["unfavorable"],
        "pattern": pattern,
        "childLimit": {
            "yearCount": child_limit.get_year_count(),
            "monthCount": child_limit.get_month_count(),
        },
        "decades": decades,
        "currentDecadeIdx": current_decade_idx,
        "flowYears": flow_years,
        "currentFlowYearIdx": 0,
        "shensha": shensha,
    }


def _build_argparser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="qimen-bazi.calculate",
        description="八字命盘计算器：BirthInput → BaziChart JSON",
    )
    p.add_argument("--json", help="完整 JSON 字符串（含 calendar/year/.../gender 等）")
    p.add_argument("--stdin", action="store_true", help="从 stdin 读 JSON")
    p.add_argument("--calendar", choices=["solar", "lunar"], default="solar")
    p.add_argument("--year", type=int)
    p.add_argument("--month", type=int)
    p.add_argument("--day", type=int)
    p.add_argument("--hour", type=int, default=12)
    p.add_argument("--minute", type=int, default=0)
    p.add_argument("--gender", choices=["male", "female"], default="male")
    p.add_argument("--birthplace", help="出生城市（中文/拼音），自动查表得到经度→真太阳时校正")
    p.add_argument("--longitude", type=float, help="经度（°E），优先级高于 birthplace")
    p.add_argument("--pretty", action="store_true", help="格式化输出 JSON")
    return p


def _birth_from_args(args: argparse.Namespace) -> BirthInput:
    if args.json:
        data = json.loads(args.json)
    elif args.stdin:
        data = json.loads(sys.stdin.read())
    else:
        if args.year is None or args.month is None or args.day is None:
            raise FortuneError(
                module="bazi",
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
