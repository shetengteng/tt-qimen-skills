"""老黄历 Skill 对齐测试：calculate.py vs fixtures-ttqimen/huangli-cases.json。"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest


_ROOT = Path(__file__).resolve().parents[2]
_RESEARCH = _ROOT / "research"
_INPUTS_FILE = _RESEARCH / "case-inputs" / "huangli-inputs.json"
_FIXTURES_FILE = _RESEARCH / "fixtures-ttqimen" / "huangli-cases.json"


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills" / "qimen-huangli" / "scripts"))

from calculate import calculate  # noqa: E402


def _load_inputs() -> list[dict[str, Any]]:
    if not _INPUTS_FILE.exists():
        pytest.skip(f"缺失 case-inputs：{_INPUTS_FILE}")
    return json.loads(_INPUTS_FILE.read_text(encoding="utf-8"))


def _load_fixtures() -> dict[str, dict[str, Any]]:
    if not _FIXTURES_FILE.exists():
        pytest.skip(f"缺失 fixtures-ttqimen：{_FIXTURES_FILE}")
    cases = json.loads(_FIXTURES_FILE.read_text(encoding="utf-8"))
    return {c["id"]: c["expected"] for c in cases}


def _project_to_fixture_shape(actual: dict[str, Any]) -> dict[str, Any]:
    d = actual["day"]
    return {
        "solarDate": {"y": d["year"], "m": d["month"], "d": d["day"]},
        "lunarDate": d["lunarDate"],
        "ganzhi": {
            "year": d["pillarYear"],
            "month": d["pillarMonth"],
            "day": d["pillarDay"],
        },
        "term": d["term"],
        "constellation": d["constellation"],
        "duty": d["duty"],
    }


def _diff(actual: Any, expected: Any, path: str = "") -> list[dict[str, Any]]:
    diffs: list[dict[str, Any]] = []
    if isinstance(expected, dict) and isinstance(actual, dict):
        for k in sorted(expected.keys()):
            new_path = f"{path}.{k}" if path else k
            if k not in actual:
                diffs.append({"path": new_path, "actual": "<MISSING>", "expected": expected[k]})
            else:
                diffs.extend(_diff(actual[k], expected[k], new_path))
        return diffs
    if actual != expected:
        diffs.append({"path": path, "actual": actual, "expected": expected})
    return diffs


_INPUTS = _load_inputs() if _INPUTS_FILE.exists() else []


@pytest.mark.parametrize("case_input", _INPUTS, ids=lambda c: c["id"])
def test_calculate_aligns_with_ttqimen_fixture(case_input: dict[str, Any]) -> None:
    fixtures = _load_fixtures()
    cid = case_input["id"]
    if cid not in fixtures:
        pytest.skip(f"fixture 中无该 case：{cid}")
    expected = fixtures[cid]
    if isinstance(expected, dict) and "__error__" in expected:
        pytest.skip(f"fixture 标记为已知失败：{expected['__error__']}")

    inp = case_input["input"]
    actual = calculate(
        mode="day",
        year=int(inp["year"]),
        month=int(inp["month"]),
        day=int(inp["day"]),
    )
    projected = _project_to_fixture_shape(actual)

    diffs = _diff(projected, expected)
    if diffs:
        lines = [f"案例 {cid} 共 {len(diffs)} 处差异："]
        for d in diffs[:10]:
            lines.append(f"  - {d['path']}: actual={d['actual']!r} expected={d['expected']!r}")
        pytest.fail("\n".join(lines))
