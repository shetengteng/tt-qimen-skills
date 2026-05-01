"""紫微模块对齐测试：runner 输出 vs fixtures-native / fixtures-ttqimen。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.runners import ziwei_runner
from tests._compare import diff_dict


def _load(path: Path) -> list:
    if not path.exists():
        pytest.skip(f"fixture 缺失：{path}")
    return json.loads(path.read_text(encoding="utf-8"))


_FIXTURES_NATIVE = Path(__file__).resolve().parent.parent / "fixtures-native" / "ziwei-cases.json"
_FIXTURES_TTQIMEN = Path(__file__).resolve().parent.parent / "fixtures-ttqimen" / "ziwei-cases.json"


@pytest.mark.native
@pytest.mark.parametrize("case", _load(_FIXTURES_NATIVE) if _FIXTURES_NATIVE.exists() else [], ids=lambda c: c["id"])
def test_ziwei_vs_native(case):
    expected = case.get("expected") or {}
    if "__error__" in expected:
        pytest.skip(f"fixture 自身错误: {expected['__error__']}")

    actual = ziwei_runner.run(case["input"])
    diffs = diff_dict(actual, expected)

    if diffs:
        msg_lines = [f"案例 {case['id']} 共 {len(diffs)} 处差异:"]
        for d in diffs[:10]:
            msg_lines.append(f"  - {d['path']}: actual={d['actual']!r} expected={d['expected']!r}")
        pytest.fail("\n".join(msg_lines))


@pytest.mark.ttqimen
@pytest.mark.parametrize("case", _load(_FIXTURES_TTQIMEN) if _FIXTURES_TTQIMEN.exists() else [], ids=lambda c: c["id"])
def test_ziwei_vs_ttqimen(case):
    expected = case.get("expected") or {}
    if "__error__" in expected:
        pytest.skip(f"fixture 自身错误: {expected['__error__']}")

    actual = ziwei_runner.run(case["input"])
    diffs = diff_dict(actual, expected)

    if diffs:
        msg_lines = [f"案例 {case['id']} 共 {len(diffs)} 处差异:"]
        for d in diffs[:10]:
            msg_lines.append(f"  - {d['path']}: actual={d['actual']!r} expected={d['expected']!r}")
        pytest.fail("\n".join(msg_lines))
