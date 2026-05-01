"""小六壬 Skill 解读器。

入参：calculate.py 输出的 LiurenResult JSON
出参：通过 skill_runner 调 LLM，输出五段解读
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from skill_runner import run_interpret


_PROMPTS = Path(__file__).resolve().parent.parent / "prompts"


_ASPECT_CN = {
    "overall": "总体",
    "career": "事业",
    "love": "感情",
    "wealth": "财富",
    "health": "健康",
    "travel": "出行",
}

_JIXIONG_CN = {"ji": "吉", "xiong": "凶", "neutral": "平"}


def _prepare(chart: dict[str, Any], question: Optional[str]) -> dict[str, Any]:
    palace = chart["palace"]
    aspect = chart.get("aspect", "overall")
    aspect_cn = _ASPECT_CN.get(aspect, aspect)

    path_str = " → ".join(chart.get("path", []))
    suitable = "\n".join(f"- {x}" for x in palace.get("suitable", []))
    avoid = "\n".join(f"- {x}" for x in palace.get("avoid", []))

    palace_reading = (palace.get("readings") or {}).get(aspect, "（无对应维度文案）")

    return {
        "lunar_label": chart.get("lunarDateLabel") or "（自定义）",
        "hour_label": chart.get("hourBranchLabel") or "",
        "month": chart["steps"]["month"],
        "day": chart["steps"]["day"],
        "hour": chart["steps"]["hour"],
        "aspect_cn": aspect_cn,
        "question_text": chart.get("question") or "未明示",
        "path_str": path_str,
        "palace_name": palace.get("name"),
        "palace_tag": palace.get("tag"),
        "palace_element": palace.get("element"),
        "palace_symbol": palace.get("symbol", ""),
        "jixiong_cn": _JIXIONG_CN.get(palace.get("jiXiong", "neutral"), "平"),
        "palace_reading": palace_reading,
        "suitable_lines": suitable,
        "avoid_lines": avoid,
    }


if __name__ == "__main__":
    raise SystemExit(run_interpret(
        module_name="liuren",
        prompts_dir=_PROMPTS,
        prepare_user_vars=_prepare,
        cli_description="小六壬解读器：LiurenResult JSON → 五段解读",
    ))
