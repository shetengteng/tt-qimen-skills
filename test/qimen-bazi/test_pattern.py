"""八字格局识别完整版单测（对齐 tt-divination/src/modules/bazi/core/pattern.ts）。"""

from __future__ import annotations

import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills" / "qimen-bazi" / "scripts"))

from calculate import (  # noqa: E402
    _detect_pattern,
    _PATTERN_COMMENT,
    _ZAQI_BRANCHES,
)


def _mk_pillar(gan: str, zhi: str, ten_god: str, hide_stems: list | None = None) -> dict:
    return {
        "gan": gan,
        "zhi": zhi,
        "tenGod": ten_god,
        "hideStems": hide_stems or [],
        "_monthMainTenGod": None,
    }


def test_jianlu_yang_day_yang_branch() -> None:
    """阳日干 + 月支同性（甲日寅月，比肩） → 建禄格。"""
    month = _mk_pillar("丙", "寅", "食神")
    month["_monthMainTenGod"] = "比肩"
    year = _mk_pillar("甲", "子", "比肩")
    hour = _mk_pillar("壬", "申", "偏印")
    r = _detect_pattern(month, year, hour, "甲")
    assert r["name"] == "建禄格"
    assert r["monthMainTenGod"] == "比肩"
    assert r["through"] is None
    assert r["comment"] == _PATTERN_COMMENT["建禄格"]


def test_yueren_yang_day_yang_branch_jiecai() -> None:
    """阳日干 + 月支劫财（甲日卯月） → 月刃格。"""
    month = _mk_pillar("乙", "卯", "劫财")
    month["_monthMainTenGod"] = "劫财"
    year = _mk_pillar("丙", "寅", "食神")
    hour = _mk_pillar("丙", "寅", "食神")
    r = _detect_pattern(month, year, hour, "甲")
    assert r["name"] == "月刃格"


def test_yueren_yin_day_falls_back_to_jianlu() -> None:
    """阴日干 + 劫财（乙日寅月） → 按 ts 简化逻辑归建禄格。"""
    month = _mk_pillar("甲", "寅", "劫财")
    month["_monthMainTenGod"] = "劫财"
    year = _mk_pillar("丙", "寅", "食神")
    hour = _mk_pillar("丙", "寅", "食神")
    r = _detect_pattern(month, year, hour, "乙")
    assert r["name"] == "建禄格"


def test_zhengguan_through_year() -> None:
    """月支正官 + 年柱透官 → 正官格 + through=year。"""
    month = _mk_pillar("辛", "酉", "正官")
    month["_monthMainTenGod"] = "正官"
    year = _mk_pillar("辛", "未", "正官")
    hour = _mk_pillar("壬", "申", "偏印")
    r = _detect_pattern(month, year, hour, "甲")
    assert r["name"] == "正官格"
    assert r["through"] == "year"


def test_zhengguan_through_month_self() -> None:
    """月柱自身天干透出本气十神（如月柱辛酉，本气正官） → through=month。"""
    month = _mk_pillar("辛", "酉", "正官")
    month["_monthMainTenGod"] = "正官"
    year = _mk_pillar("丙", "寅", "食神")
    hour = _mk_pillar("丙", "寅", "食神")
    r = _detect_pattern(month, year, hour, "甲")
    assert r["name"] == "正官格"
    assert r["through"] == "month"


def test_zhengguan_through_hour() -> None:
    month = _mk_pillar("癸", "酉", "正印")
    month["_monthMainTenGod"] = "正官"
    year = _mk_pillar("丙", "寅", "食神")
    hour = _mk_pillar("辛", "未", "正官")
    r = _detect_pattern(month, year, hour, "甲")
    assert r["name"] == "正官格"
    assert r["through"] == "hour"


def test_zaqi_branch_no_through_falls_back() -> None:
    """月支辰戌丑未 + 本气十神未透 → 退化杂气格。"""
    month = _mk_pillar("壬", "辰", "偏印")
    month["_monthMainTenGod"] = "偏财"  # 辰土对甲木是偏财
    year = _mk_pillar("丙", "寅", "食神")
    hour = _mk_pillar("丙", "寅", "食神")
    r = _detect_pattern(month, year, hour, "甲")
    assert r["name"] == "杂气格"
    assert r["monthMainTenGod"] == "偏财"


def test_zaqi_branch_with_through_keeps_candidate() -> None:
    """月支为杂气库但本气透干 → 仍立候选格局。"""
    month = _mk_pillar("戊", "辰", "偏财")
    month["_monthMainTenGod"] = "偏财"
    year = _mk_pillar("戊", "寅", "偏财")
    hour = _mk_pillar("丙", "寅", "食神")
    r = _detect_pattern(month, year, hour, "甲")
    assert r["name"] == "偏财格"
    assert r["through"] == "year"


def test_all_8_main_patterns_cover() -> None:
    """覆盖 8 大正格命名。"""
    for ten_god, name in [
        ("正官", "正官格"),
        ("七杀", "七杀格"),
        ("正财", "正财格"),
        ("偏财", "偏财格"),
        ("正印", "正印格"),
        ("偏印", "偏印格"),
        ("食神", "食神格"),
        ("伤官", "伤官格"),
    ]:
        month = _mk_pillar("丙", "酉", "正官")  # 非杂气支
        month["_monthMainTenGod"] = ten_god
        year = _mk_pillar("丙", "酉", ten_god)
        hour = _mk_pillar("壬", "申", "偏印")
        r = _detect_pattern(month, year, hour, "甲")
        assert r["name"] == name, f"{ten_god} → {r['name']}"


def test_all_zaqi_branches_listed() -> None:
    assert _ZAQI_BRANCHES == {"辰", "戌", "丑", "未"}
