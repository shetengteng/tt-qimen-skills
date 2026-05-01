"""称骨 Skill 解读器。

入参：calculate.py 输出的 ChengguResult JSON
出参：通过 skill_runner 调 LLM，输出五段解读
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from skill_runner import run_interpret


_PROMPTS = Path(__file__).resolve().parent.parent / "prompts"


def _prepare(chart: dict[str, Any], question: Optional[str]) -> dict[str, Any]:
    meta = chart["meta"]
    inp = chart.get("input", {})
    breakdown = chart["breakdown"]
    poem = chart["poem"]

    if inp.get("birthplace") or inp.get("longitude"):
        bp_line = (
            f"出生地：{inp.get('birthplace') or '经度 ' + str(inp.get('longitude')) + '°E'}"
            f"（已应用真太阳时校正）"
        )
    else:
        bp_line = ""

    poem_lines = list(poem.get("poem", []))
    while len(poem_lines) < 4:
        poem_lines.append("")

    return {
        "solar": meta["solar"],
        "lunar": meta["lunar"],
        "gender_title": meta["genderTitle"],
        "birthplace_line": bp_line,
        "year_ganzhi": meta["yearGanzhi"],
        "month_label": breakdown["month"]["label"].replace("生", ""),
        "month_num": meta["monthLunar"],
        "day_label": breakdown["day"]["label"].replace("日", ""),
        "day_num": meta["dayLunar"],
        "hour_branch": meta["hourBranch"],
        "breakdown_year_label": breakdown["year"]["label"],
        "breakdown_year_weight": breakdown["year"]["weight"],
        "breakdown_month_label": breakdown["month"]["label"],
        "breakdown_month_weight": breakdown["month"]["weight"],
        "breakdown_day_label": breakdown["day"]["label"],
        "breakdown_day_weight": breakdown["day"]["weight"],
        "breakdown_hour_label": breakdown["hour"]["label"],
        "breakdown_hour_weight": breakdown["hour"]["weight"],
        "display_weight": chart["displayWeight"],
        "total_weight": chart["totalWeight"],
        "level": poem.get("level"),
        "poem_line_0": poem_lines[0],
        "poem_line_1": poem_lines[1],
        "poem_line_2": poem_lines[2],
        "poem_line_3": poem_lines[3],
        "poem_description": poem.get("description", ""),
    }


if __name__ == "__main__":
    raise SystemExit(run_interpret(
        module_name="chenggu",
        prompts_dir=_PROMPTS,
        prepare_user_vars=_prepare,
        cli_description="称骨解读器：ChengguResult JSON → 五段解读",
    ))
