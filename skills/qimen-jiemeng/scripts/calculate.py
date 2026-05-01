"""周公解梦 Skill 计算器：JiemengInput → JiemengResult JSON。

算法：rapidfuzz 模糊搜索 495 词条
    - 多字段加权（keywords 0.55、title 0.30、summary 0.15）
    - 分类过滤（可选）
    - 敏感词标记（命中即 sensitive=true）
    - 默认裁掉 raw 古文字段（showRaw=true 时保留）

CLI：
    python3 calculate.py --query "蛇"
    python3 calculate.py --query "黑蛇 追" --category animal --limit 5
    python3 calculate.py --query "梦到去世的爷爷" --show-raw
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from rapidfuzz import fuzz, process

from data_loader import load_json
from errors import FortuneError


_DREAMS: list[dict[str, Any]] = load_json("dreams.json")
_SENSITIVE: list[str] = load_json("sensitiveWords.json")
_CATEGORIES: list[dict[str, str]] = load_json("categories.json")
_VALID_CATEGORIES = {c["key"] for c in _CATEGORIES}


def _is_sensitive(item: dict[str, Any]) -> bool:
    haystack = (
        item.get("title", "")
        + (item.get("classical") or "")
        + ",".join(item.get("keywords") or [])
    )
    return any(w in haystack for w in _SENSITIVE)


def _build_search_corpus() -> list[tuple[int, str, float]]:
    """把每条词条按 keyword/title/summary 加权拆成可搜索的字符串列表。
    返回 (item_index, search_string, weight)
    """
    corpus: list[tuple[int, str, float]] = []
    for i, item in enumerate(_DREAMS):
        for kw in item.get("keywords") or []:
            corpus.append((i, kw, 0.55))
        corpus.append((i, item.get("title", ""), 0.30))
        if item.get("summary"):
            corpus.append((i, item["summary"], 0.15))
    return corpus


_CORPUS = _build_search_corpus()


def _search(query: str, limit: int, category: str | None) -> list[dict[str, Any]]:
    """模糊搜索词条。每个 item 取所有字段最高分作为它的总分。"""
    if not query.strip():
        return []

    item_scores: dict[int, float] = {}
    for idx, text, weight in _CORPUS:
        if not text:
            continue
        ratio = fuzz.partial_ratio(query, text) / 100.0
        weighted = ratio * weight
        if idx not in item_scores or weighted > item_scores[idx]:
            item_scores[idx] = weighted

    sorted_items = sorted(item_scores.items(), key=lambda x: x[1], reverse=True)
    results: list[dict[str, Any]] = []
    for idx, score in sorted_items:
        item = _DREAMS[idx]
        if category and item.get("category") != category:
            continue
        if score < 0.15:
            continue
        results.append({**item, "_score": round(score, 3)})
        if len(results) >= limit:
            break

    return results


def calculate(
    *,
    query: str,
    category: str | None = None,
    limit: int = 5,
    show_raw: bool = False,
) -> dict[str, Any]:
    if not query or not query.strip():
        return {"query": "", "total": 0, "items": []}
    if not (1 <= limit <= 20):
        raise FortuneError(
            module="jiemeng",
            code="invalid-input",
            message=f"limit {limit} 必须在 [1,20]",
        )
    if category is not None and category not in _VALID_CATEGORIES:
        raise FortuneError(
            module="jiemeng",
            code="invalid-input",
            message=f"category={category} 不在 {sorted(_VALID_CATEGORIES)}",
        )

    items = _search(query.strip(), limit=limit, category=category)
    for it in items:
        it["sensitive"] = _is_sensitive(it)
        if not show_raw:
            it.pop("raw", None)

    return {
        "query": query.strip(),
        "total": len(items),
        "items": items,
        "categoryFilter": category,
    }


def _build_argparser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="qimen-jiemeng.calculate",
        description="周公解梦搜索器：JiemengInput → JiemengResult JSON",
    )
    p.add_argument("--query", required=True, help="梦境关键词或描述")
    p.add_argument("--category", choices=sorted(_VALID_CATEGORIES))
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--show-raw", action="store_true")
    p.add_argument("--pretty", action="store_true")
    return p


def main() -> int:
    args = _build_argparser().parse_args()
    try:
        result = calculate(
            query=args.query,
            category=args.category,
            limit=args.limit,
            show_raw=args.show_raw,
        )
    except FortuneError as e:
        json.dump({"error": e.to_dict()}, sys.stdout, ensure_ascii=False,
                  indent=2 if args.pretty else None)
        sys.stdout.write("\n")
        return 1

    json.dump(result, sys.stdout, ensure_ascii=False,
              indent=2 if args.pretty else None)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
