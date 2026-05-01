"""紫微 PoC 与 tt-qimen fixture 的星耀集合对齐测试。

由于 tt-qimen 与 py-iztro 在 stars 列表内的"内部排序"上有差异（语义无关，
仅为 UI 显示顺序），本测试用 set 语义比对每个宫位的 majorStars 和 minorStars。
fiveElementsClass / soul / body / palace.{name,heavenlyStem,earthlyBranch}
则要求逐字段相等。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills" / "qimen-ziwei" / "scripts"))

from calculate import calculate  # noqa: E402


_ROOT = Path(__file__).resolve().parents[2]
_FIXTURES = _ROOT / "research" / "fixtures-ttqimen" / "ziwei-cases.json"


def _load_cases() -> list[dict[str, object]]:
    return json.loads(_FIXTURES.read_text(encoding="utf-8"))


_CASES = _load_cases()


@pytest.mark.parametrize(
    "case",
    _CASES,
    ids=[c["id"] for c in _CASES],
)
def test_alignment(case: dict) -> None:
    inp = case["input"]
    expected = case["expected"]

    result = calculate(
        calendar=inp["calendar"],
        year=inp["year"],
        month=inp["month"],
        day=inp["day"],
        hour=inp["hour"],
        minute=inp.get("minute", 0),
        gender=inp["gender"],
        is_leap_month=inp.get("isLeapMonth", False),
        fix_leap=inp.get("fixLeap", True),
    )

    assert result["soul"] == expected["soul"], f"soul mismatch: {result['soul']} != {expected['soul']}"
    assert result["body"] == expected["body"], f"body mismatch: {result['body']} != {expected['body']}"
    assert result["fiveElementsClass"] == expected["fiveElementsClass"], (
        f"fiveElementsClass mismatch: {result['fiveElementsClass']} "
        f"!= {expected['fiveElementsClass']}"
    )

    assert len(result["palaces"]) == len(expected["palaces"]) == 12

    for actual_p, exp_p in zip(result["palaces"], expected["palaces"]):
        assert actual_p["name"] == exp_p["name"]
        assert actual_p["heavenlyStem"] == exp_p["heavenlyStem"]
        assert actual_p["earthlyBranch"] == exp_p["earthlyBranch"]
        assert set(actual_p["majorStars"]) == set(exp_p["majorStars"]), (
            f"{exp_p['name']} majorStars: "
            f"actual={actual_p['majorStars']} expected={exp_p['majorStars']}"
        )
        assert set(actual_p["minorStars"]) == set(exp_p["minorStars"]), (
            f"{exp_p['name']} minorStars: "
            f"actual={actual_p['minorStars']} expected={exp_p['minorStars']}"
        )
