"""观音灵签 Skill 解读器。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from skill_runner import run_interpret


_PROMPTS = Path(__file__).resolve().parent.parent / "prompts"


_TOPIC_CN = {
    "overall": "总体",
    "family": "家宅",
    "marriage": "婚姻/感情",
    "career": "事业",
    "wealth": "财富",
    "travel": "出行",
    "health": "健康",
}


def _trunc(text: str, n: int) -> str:
    return text if len(text) <= n else text[:n].rstrip() + "…"


def _prepare(chart: dict[str, Any], question: Optional[str]) -> dict[str, Any]:
    item = chart["item"]
    topic = chart.get("topic", "overall")
    topic_cn = _TOPIC_CN.get(topic, topic)

    poem = list(item.get("poem", []))
    while len(poem) < 4:
        poem.append("")

    topic_text = (
        item.get("topics", {}).get(topic)
        or item.get("topics", {}).get("overall")
        or "（无对应 topic 文案，可参考整体解曰）"
    )

    raw = item.get("raw") or {}

    return {
        "question": question or chart.get("question", "（未明示）"),
        "topic_cn": topic_cn,
        "item_id": item["id"],
        "item_level": item["level"],
        "item_title": item["title"],
        "poem_line_0": poem[0],
        "poem_line_1": poem[1],
        "poem_line_2": poem[2],
        "poem_line_3": poem[3],
        "jieyue": item.get("jieyue", ""),
        "topic_text": topic_text,
        "diangu_short": _trunc(item.get("diangu", ""), 200),
        "raw_jieyue": _trunc(raw.get("jieyue", ""), 200),
        "raw_xianji": _trunc(raw.get("xianji", ""), 200),
    }


if __name__ == "__main__":
    raise SystemExit(run_interpret(
        module_name="lingqian",
        prompts_dir=_PROMPTS,
        prepare_user_vars=_prepare,
        cli_description="观音灵签解读器：LingqianResult JSON → 六段解读",
    ))
