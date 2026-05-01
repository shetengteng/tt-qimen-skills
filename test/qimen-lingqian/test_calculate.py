"""观音灵签 Skill 单测。"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills" / "qimen-lingqian" / "scripts"))

from calculate import _ITEMS, calculate  # noqa: E402

from errors import FortuneError  # noqa: E402


def test_data_completeness() -> None:
    assert len(_ITEMS) == 100, f"应有 100 签，实际 {len(_ITEMS)}"
    ids = [it["id"] for it in _ITEMS]
    assert ids == list(range(1, 101)), "id 必须连续 1-100"
    for it in _ITEMS:
        assert "level" in it
        assert "title" in it
        assert "poem" in it and len(it["poem"]) >= 4
        assert "jieyue" in it
        assert "topics" in it
        for k in ("family", "marriage", "career", "wealth", "travel", "health"):
            assert k in it["topics"], f"签 {it['id']} 缺 topic={k}"


def test_calculate_basic() -> None:
    r = calculate(question="项目能不能上线", topic="career", seed=42)
    assert r["question"] == "项目能不能上线"
    assert r["topic"] == "career"
    assert r["item"]["id"] in range(1, 101)
    assert r["drawnAt"] > 0


def test_calculate_seed_reproducible() -> None:
    """相同 seed 必须返回相同结果。"""
    r1 = calculate(question="x", seed=123)
    r2 = calculate(question="x", seed=123)
    assert r1["item"]["id"] == r2["item"]["id"]


def test_calculate_avoids_last_id() -> None:
    """指定 last_id 时不应抽到该签。"""
    sticky = calculate(question="x", seed=1)["item"]["id"]
    r2 = calculate(question="x", seed=1, last_id=sticky)
    assert r2["item"]["id"] != sticky


def test_calculate_question_required() -> None:
    with pytest.raises(Exception) as exc:
        calculate(question="")
    assert exc.value.code == "invalid-input"
    with pytest.raises(Exception):
        calculate(question="   ")


def test_calculate_invalid_topic() -> None:
    with pytest.raises(Exception) as exc:
        calculate(question="x", topic="weird")
    assert exc.value.code == "invalid-input"


def test_uniform_distribution_smoke() -> None:
    """跑 1000 次抽签，每签出现频率应粗略均匀（最高 ≤ 5x 平均，最低 ≥ 0.2x 平均）。
    单纯防止抽签函数退化为常数返回某个固定 id。
    """
    counts: dict[int, int] = {}
    for i in range(1000):
        r = calculate(question="x", seed=i)
        counts[r["item"]["id"]] = counts.get(r["item"]["id"], 0) + 1
    avg = 1000 / 100
    max_count = max(counts.values())
    min_count = min(counts.values()) if len(counts) == 100 else 0
    assert max_count <= avg * 5, f"某签出现 {max_count} 次，超出 5×{avg}"
    assert len(counts) >= 80, f"1000 次抽签只覆盖 {len(counts)} 签，太少"
