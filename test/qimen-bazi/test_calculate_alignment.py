"""八字 Skill 对齐测试：calculate.py 输出 vs research/fixtures-ttqimen/bazi-cases.json。

设计：
    - 复用 research/case-inputs/bazi-inputs.json 作为输入矩阵
    - 复用 research/fixtures-ttqimen/bazi-cases.json 作为期望值（path A 已实证）
    - 只比对 fixture 中存在的字段（pillars 简化形式 / dayMaster / childLimit / decades）
      不要求 calculate.py 输出与 fixture 完全等价（因为 calculate.py 多出 elements/pattern/...）
    - 失败时打印前 10 处 diff，便于调试

运行：
    cd skills/qimen-bazi && pytest tests/ -v
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest


_ROOT = Path(__file__).resolve().parents[2]
_RESEARCH = _ROOT / "research"
_INPUTS_FILE = _RESEARCH / "case-inputs" / "bazi-inputs.json"
_FIXTURES_FILE = _RESEARCH / "fixtures-ttqimen" / "bazi-cases.json"


sys.path.insert(0, str(_ROOT / "skills" / "qimen-bazi" / "scripts"))

from calculate import calculate  # noqa: E402
from solar_lunar import BirthInput  # noqa: E402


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
    """把 calculate.py 的完整输出投影成与 fixture 同样的最小子集形态。"""
    pillars_full = actual["pillars"]
    return {
        "pillars": {
            "year": pillars_full["year"]["ganzhi"],
            "month": pillars_full["month"]["ganzhi"],
            "day": pillars_full["day"]["ganzhi"],
            "hour": pillars_full["hour"]["ganzhi"],
        },
        "dayMaster": actual["dayMaster"],
        "childLimit": actual["childLimit"],
        "decades": [
            {"ageStart": d["ageStart"], "ganzhi": d["ganzhi"]}
            for d in actual["decades"]
        ],
    }


def _diff(actual: Any, expected: Any, path: str = "") -> list[dict[str, Any]]:
    """递归 diff（仅以 expected 为基准，actual 多出的字段不算 diff）。"""
    diffs: list[dict[str, Any]] = []
    if isinstance(expected, dict) and isinstance(actual, dict):
        for k in sorted(expected.keys()):
            new_path = f"{path}.{k}" if path else k
            if k not in actual:
                diffs.append({"path": new_path, "actual": "<MISSING>", "expected": expected[k]})
            else:
                diffs.extend(_diff(actual[k], expected[k], new_path))
        return diffs
    if isinstance(expected, list) and isinstance(actual, list):
        if len(expected) != len(actual):
            diffs.append({
                "path": path,
                "actual": f"<len={len(actual)}>",
                "expected": f"<len={len(expected)}>",
            })
        for i in range(min(len(expected), len(actual))):
            diffs.extend(_diff(actual[i], expected[i], f"{path}[{i}]"))
        return diffs
    if actual != expected:
        diffs.append({"path": path, "actual": actual, "expected": expected})
    return diffs


_INPUTS = _load_inputs() if _INPUTS_FILE.exists() else []


@pytest.mark.parametrize("case_input", _INPUTS, ids=lambda c: c["id"])
def test_calculate_aligns_with_ttqimen_fixture(case_input: dict[str, Any]) -> None:
    """每个 case 都与 fixtures-ttqimen 对齐（path A 已 100% 通过 → skill 也必须通过）。"""
    fixtures = _load_fixtures()

    cid = case_input["id"]
    if cid not in fixtures:
        pytest.skip(f"fixture 中无该 case：{cid}")

    expected = fixtures[cid]
    if isinstance(expected, dict) and "__error__" in expected:
        pytest.skip(f"fixture 标记为已知失败：{expected['__error__']}")

    inp = case_input["input"]
    birth = BirthInput(
        year=int(inp["year"]),
        month=int(inp["month"]),
        day=int(inp["day"]),
        hour=int(inp.get("hour", 12)),
        minute=int(inp.get("minute", 0)),
        gender=str(inp.get("gender", "male")),
        calendar=str(inp.get("calendar", "solar")),
        longitude=inp.get("longitude"),
        birthplace=inp.get("birthplace"),
    )

    actual = calculate(birth)
    projected = _project_to_fixture_shape(actual)

    diffs = _diff(projected, expected)
    if diffs:
        lines = [f"案例 {cid} 共 {len(diffs)} 处差异："]
        for d in diffs[:10]:
            lines.append(f"  - {d['path']}: actual={d['actual']!r} expected={d['expected']!r}")
        pytest.fail("\n".join(lines))
