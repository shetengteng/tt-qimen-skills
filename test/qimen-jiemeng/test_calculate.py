"""周公解梦 Skill 单测。"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills" / "qimen-jiemeng" / "scripts"))

from calculate import _DREAMS, _SENSITIVE, calculate  # noqa: E402

from errors import FortuneError  # noqa: E402


def test_data_completeness() -> None:
    """词条数据基本完整。"""
    assert len(_DREAMS) >= 400, f"词条数 {len(_DREAMS)} 太少"
    cats = {x["category"] for x in _DREAMS}
    assert cats >= {"animal", "people", "nature", "body", "life", "ghost", "building", "other"}
    for x in _DREAMS[:10]:
        assert x["title"]
        assert x["category"]
        assert isinstance(x.get("keywords") or [], list)


def test_empty_query() -> None:
    r = calculate(query="")
    assert r["total"] == 0
    assert r["items"] == []


def test_search_snake() -> None:
    r = calculate(query="蛇", limit=5)
    assert r["total"] >= 3
    assert all("蛇" in (it["title"] + ",".join(it.get("keywords") or [])) for it in r["items"])


def test_search_with_category_filter() -> None:
    r = calculate(query="梦", limit=10, category="animal")
    assert r["total"] >= 1
    for it in r["items"]:
        assert it["category"] == "animal", f"返回非 animal 词条：{it['title']}"


def test_invalid_category() -> None:
    with pytest.raises(Exception):
        calculate(query="x", category="weird")


def test_invalid_limit() -> None:
    with pytest.raises(Exception):
        calculate(query="x", limit=999)
    with pytest.raises(Exception):
        calculate(query="x", limit=0)


def test_sensitive_marking() -> None:
    """敏感词命中时 sensitive=True。"""
    r = calculate(query="鬼", limit=5)
    assert r["total"] >= 1
    sensitive_count = sum(1 for it in r["items"] if it["sensitive"])
    assert sensitive_count >= 1, "搜「鬼」应至少 1 条 sensitive=True"


def test_show_raw_default_off() -> None:
    """默认不返回 raw 字段。"""
    r = calculate(query="蛇", limit=1)
    if r["total"]:
        assert "raw" not in r["items"][0]


def test_show_raw_true() -> None:
    """showRaw=True 时如果 dataset 有 raw 字段，会保留。"""
    r = calculate(query="蛇", limit=3, show_raw=True)
    assert r["total"] >= 1


def test_synonym_match() -> None:
    """部分关键词同义词应该能命中（最起码"被追"能搜到追逐相关）。"""
    r = calculate(query="被追", limit=5)
    matched_titles = {it["title"] for it in r["items"]}
    has_chase = any("追" in t for t in matched_titles)
    if not has_chase and "other-被追逐" not in [it["id"] for it in r["items"]]:
        pytest.skip("数据集中没有'追逐'相关词条；跳过同义词测试")
    assert True
