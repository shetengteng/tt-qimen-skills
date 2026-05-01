"""解梦模块对齐测试：注意 fuse.js vs rapidfuzz 的 score 是反向归一化的。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.runners import jiemeng_runner


def _load(path: Path) -> list:
    if not path.exists():
        pytest.skip(f"fixture 缺失：{path}")
    return json.loads(path.read_text(encoding="utf-8"))


_FIXTURES_NATIVE = Path(__file__).resolve().parent.parent / "fixtures-native" / "jiemeng-cases.json"
_FIXTURES_TTQIMEN = Path(__file__).resolve().parent.parent / "fixtures-ttqimen" / "jiemeng-cases.json"


def _top_recall(actual_top: list, expected_top: list, k: int = 5) -> float:
    """计算 Top-K 召回率：actual 与 expected 的 id 集合交集 / expected 的 id 集合大小。"""

    if not expected_top:
        return 1.0
    actual_ids = {x["id"] for x in actual_top[:k]}
    expected_ids = {x["id"] for x in expected_top[:k]}
    if not expected_ids:
        return 1.0
    return len(actual_ids & expected_ids) / len(expected_ids)


@pytest.mark.native
@pytest.mark.parametrize("case", _load(_FIXTURES_NATIVE) if _FIXTURES_NATIVE.exists() else [], ids=lambda c: c["id"])
def test_jiemeng_vs_native(case):
    expected = case.get("expected") or {}
    if "__error__" in expected:
        pytest.skip(f"fixture 自身错误: {expected['__error__']}")

    actual = jiemeng_runner.run(case["input"])
    actual_top = actual.get("top", [])
    expected_top = expected.get("top", [])

    recall = _top_recall(actual_top, expected_top, k=5)
    if recall < 0.85:
        pytest.fail(
            f"案例 {case['id']} 的 Top-5 召回率 {recall:.2f} < 0.85；\n"
            f"  actual_top: {[(x['id'], x['keyword']) for x in actual_top[:5]]}\n"
            f"  expected_top: {[(x['id'], x['keyword']) for x in expected_top[:5]]}"
        )


@pytest.mark.ttqimen
@pytest.mark.parametrize("case", _load(_FIXTURES_TTQIMEN) if _FIXTURES_TTQIMEN.exists() else [], ids=lambda c: c["id"])
def test_jiemeng_vs_ttqimen(case):
    expected = case.get("expected") or {}
    if "__error__" in expected:
        pytest.skip(f"fixture 自身错误: {expected['__error__']}")

    actual = jiemeng_runner.run(case["input"])
    actual_top = actual.get("top", [])
    expected_top = expected.get("top", [])

    recall = _top_recall(actual_top, expected_top, k=5)
    if recall < 0.85:
        pytest.fail(
            f"案例 {case['id']} 的 Top-5 召回率 {recall:.2f} < 0.85；\n"
            f"  actual_top: {[(x['id'], x['keyword']) for x in actual_top[:5]]}\n"
            f"  expected_top: {[(x['id'], x['keyword']) for x in expected_top[:5]]}"
        )
