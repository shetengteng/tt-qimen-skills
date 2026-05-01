"""姓名学 Skill 单测。"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills" / "qimen-xingming" / "scripts"))

from calculate import (  # noqa: E402
    _compute_grid_numbers,
    _element_by_strokes,
    _judge_sancai_level,
    _kangxi_strokes,
    _relate,
    calculate,
)

from errors import FortuneError  # noqa: E402


def test_kangxi_correction_priority() -> None:
    """康熙修正表优先于简化笔画字典。"""
    assert _kangxi_strokes("张") == 11
    assert _kangxi_strokes("伟") == 11
    assert _kangxi_strokes("陈") == 16
    assert _kangxi_strokes("阳") == 17


def test_element_by_strokes() -> None:
    """字五行按笔画末位推衍。"""
    assert _element_by_strokes(11) == "木"
    assert _element_by_strokes(13) == "火"
    assert _element_by_strokes(15) == "土"
    assert _element_by_strokes(17) == "金"
    assert _element_by_strokes(19) == "水"
    assert _element_by_strokes(20) == "水"


def test_grid_numbers_single_surname_single_given() -> None:
    """张(11) + 伟(11) → 单姓单名。"""
    g = _compute_grid_numbers([11, 11], 1, 1)
    assert g == {"tian": 12, "ren": 22, "di": 12, "wai": 2, "zong": 22}


def test_grid_numbers_compound_surname_double_given() -> None:
    """欧(8)阳(17) + 思(9)齐(14) → 复姓双名。"""
    g = _compute_grid_numbers([8, 17, 9, 14], 2, 2)
    assert g["tian"] == 8 + 17  # 25
    assert g["ren"] == 17 + 9   # 26
    assert g["di"] == 9 + 14    # 23
    assert g["zong"] == 8 + 17 + 9 + 14  # 48
    assert g["wai"] == g["zong"] - g["ren"] + 1  # 23


def test_grid_numbers_compound_surname_single_given() -> None:
    """复姓单名分支。"""
    g = _compute_grid_numbers([8, 17, 9], 2, 1)
    assert g["tian"] == 25
    assert g["ren"] == 26
    assert g["di"] == 9 + 1
    assert g["zong"] == 34
    assert g["wai"] == 34 - 26 + 1


def test_grid_numbers_single_surname_double_given() -> None:
    g = _compute_grid_numbers([11, 9, 14], 1, 2)
    assert g["tian"] == 11 + 1
    assert g["ren"] == 11 + 9
    assert g["di"] == 9 + 14
    assert g["zong"] == 11 + 9 + 14
    assert g["wai"] == g["zong"] - g["ren"] + 1


def test_relate() -> None:
    assert _relate("木", "木") == "tongHe"
    assert _relate("木", "火") == "sheng"
    assert _relate("木", "土") == "ke"
    assert _relate("火", "木") == "xie"
    assert _relate("土", "木") == "hao"


def test_sancai_all_same() -> None:
    assert _judge_sancai_level("tongHe", "tongHe", ("木", "木", "木")) == "大吉"


def test_sancai_layer_sheng() -> None:
    assert _judge_sancai_level("sheng", "sheng", ("木", "火", "土")) == "大吉"


def test_sancai_two_ke() -> None:
    assert _judge_sancai_level("ke", "ke", ("木", "土", "水")) == "大凶"


def test_sancai_one_ke() -> None:
    assert _judge_sancai_level("ke", "sheng", ("木", "土", "金")) == "凶"


def test_calculate_zhang_wei() -> None:
    """design §6 教科书 case：张伟。"""
    r = calculate(surname="张", given_name="伟")
    assert r["fullName"] == "张伟"
    assert r["surnameLen"] == 1
    assert r["givenLen"] == 1
    assert r["isCompoundSurname"] is False
    assert r["chars"][0] == {"char": "张", "kangxi": 11, "simplified": 7, "element": "木"}
    assert r["chars"][1] == {"char": "伟", "kangxi": 11, "simplified": 6, "element": "木"}
    assert r["grids"]["tian"]["number"] == 12
    assert r["grids"]["ren"]["number"] == 22
    assert r["grids"]["zong"]["number"] == 22
    assert r["sancai"]["combo"] == ["木", "木", "木"]
    assert r["sancai"]["level"] == "大吉"  # 同行三才
    assert r["overallBadgeKey"] in ("excellent", "good", "fair", "poor")


def test_calculate_compound_surname_ouyang() -> None:
    r = calculate(surname="欧阳", given_name="思齐")
    assert r["isCompoundSurname"] is True
    assert r["surnameLen"] == 2
    assert r["givenLen"] == 2
    assert r["grids"]["tian"]["number"] == 25
    assert r["grids"]["ren"]["number"] == 26
    assert r["grids"]["zong"]["number"] == 48


def test_calculate_rejects_non_cjk() -> None:
    with pytest.raises(Exception) as exc:
        calculate(surname="John", given_name="Smith")
    assert exc.value.code == "invalid-input"


def test_calculate_rejects_empty() -> None:
    with pytest.raises(Exception):
        calculate(surname="", given_name="伟")
    with pytest.raises(Exception):
        calculate(surname="张", given_name="  ")


def test_calculate_rejects_too_long_surname() -> None:
    with pytest.raises(Exception) as exc:
        calculate(surname="张三李", given_name="四")
    assert exc.value.code == "invalid-input"


def test_calculate_rejects_too_long_given() -> None:
    with pytest.raises(Exception):
        calculate(surname="李", given_name="思齐宝")


def test_calculate_unknown_char() -> None:
    """未收录字应抛 strokes-not-found。"""
    with pytest.raises(Exception) as exc:
        calculate(surname="张", given_name="\ufa0e")  # 用 CJK 兼容区中很罕见的字
    assert exc.value.code in ("invalid-input", "strokes-not-found")
