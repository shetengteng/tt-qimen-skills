"""周公解梦 Skill 解读器。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from skill_runner import run_interpret


_PROMPTS = Path(__file__).resolve().parent.parent / "prompts"


def _format_item_brief(it: dict[str, Any]) -> str:
    return (
        f"  - 《{it['title']}》（{it['category']}）："
        f"{it.get('summary', '')[:60]}"
        f"{'（敏感）' if it.get('sensitive') else ''}"
    )


def _prepare(chart: dict[str, Any], question: Optional[str]) -> dict[str, Any]:
    items = chart.get("items", [])
    query = chart.get("query", "")
    total = chart.get("total", 0)
    category_filter = chart.get("categoryFilter")

    item0 = items[0] if items else {
        "id": "", "title": "（无匹配）", "category": "",
        "keywords": [], "summary": "",
        "classical": "（无匹配，请尝试其他关键词或分类）",
        "classicalSource": "",
        "modern": ["（无匹配）"],
        "advice": "",
        "sensitive": False,
    }

    others = items[1:5] if len(items) >= 2 else []
    others_block = "\n".join(_format_item_brief(it) for it in others) or "  （无其他相关）"

    sensitive_label = "是（输出时请加柔性提示）" if item0.get("sensitive") else "否"
    cat_filter_line = (
        f"（已限定分类：{category_filter}）" if category_filter else ""
    )

    return {
        "query": query,
        "total": total,
        "category_filter_line": cat_filter_line,
        "item0_id": item0.get("id", ""),
        "item0_category": item0.get("category", ""),
        "item0_title": item0.get("title", ""),
        "item0_keywords": "、".join(item0.get("keywords") or []),
        "item0_summary": item0.get("summary", ""),
        "item0_classical": item0.get("classical", "（无）"),
        "item0_classical_source": item0.get("classicalSource", "《周公解梦》公版古籍"),
        "item0_modern": "\n  ".join(item0.get("modern") or ["（无）"]),
        "item0_advice": item0.get("advice", "") or "（无）",
        "item0_sensitive_label": sensitive_label,
        "others_block": others_block,
    }


if __name__ == "__main__":
    raise SystemExit(run_interpret(
        module_name="jiemeng",
        prompts_dir=_PROMPTS,
        prepare_user_vars=_prepare,
        cli_description="周公解梦解读器：JiemengResult JSON → 双视角对照解读",
    ))
