"""姓名学 Skill 解读器。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from skill_runner import run_interpret


_PROMPTS = Path(__file__).resolve().parent.parent / "prompts"


_RELATION_CN = {
    "sheng": "相生",
    "ke": "相克",
    "tongHe": "比和",
    "xie": "气泄",
    "hao": "被害",
}


def _format_chars(chars: list[dict[str, Any]]) -> str:
    return "\n".join(
        f"  {i+1}. {c['char']}：康熙 {c['kangxi']} · 简化 {c['simplified']} · {c['element']}"
        for i, c in enumerate(chars)
    )


def _prepare(chart: dict[str, Any], question: Optional[str]) -> dict[str, Any]:
    grids = chart["grids"]
    sancai = chart["sancai"]
    inp = chart.get("input", {})

    bg_parts = []
    if inp.get("gender"):
        bg_parts.append("男" if inp["gender"] == "male" else "女")
    if inp.get("birthYear"):
        bg_parts.append(f"出生年 {inp['birthYear']}")
    bg = "、".join(bg_parts) if bg_parts else "（无）"

    surname_kind = "复姓" if chart.get("isCompoundSurname") else "单姓"

    return {
        "full_name": chart["fullName"],
        "surname_kind": surname_kind,
        "surname_len": chart["surnameLen"],
        "given_len": chart["givenLen"],
        "chars_block": _format_chars(chart["chars"]),
        "tian_n": grids["tian"]["number"],
        "tian_level": grids["tian"]["entry"]["level"],
        "tian_element": grids["tian"]["entry"]["element"],
        "tian_summary": grids["tian"]["entry"]["summary"],
        "ren_n": grids["ren"]["number"],
        "ren_level": grids["ren"]["entry"]["level"],
        "ren_element": grids["ren"]["entry"]["element"],
        "ren_summary": grids["ren"]["entry"]["summary"],
        "di_n": grids["di"]["number"],
        "di_level": grids["di"]["entry"]["level"],
        "di_element": grids["di"]["entry"]["element"],
        "di_summary": grids["di"]["entry"]["summary"],
        "wai_n": grids["wai"]["number"],
        "wai_level": grids["wai"]["entry"]["level"],
        "wai_element": grids["wai"]["entry"]["element"],
        "wai_summary": grids["wai"]["entry"]["summary"],
        "zong_n": grids["zong"]["number"],
        "zong_level": grids["zong"]["entry"]["level"],
        "zong_element": grids["zong"]["entry"]["element"],
        "zong_summary": grids["zong"]["entry"]["summary"],
        "sancai_combo": "-".join(sancai["combo"]),
        "sancai_level": sancai["level"],
        "sancai_summary": sancai["summary"],
        "tian_to_ren_cn": _RELATION_CN.get(sancai["tianToRen"], sancai["tianToRen"]),
        "ren_to_di_cn": _RELATION_CN.get(sancai["renToDi"], sancai["renToDi"]),
        "overall_score": chart["overallScore"],
        "overall_badge": chart["overallBadge"],
        "overall_badge_key": chart["overallBadgeKey"],
        "input_bg": bg,
    }


if __name__ == "__main__":
    raise SystemExit(run_interpret(
        module_name="xingming",
        prompts_dir=_PROMPTS,
        prepare_user_vars=_prepare,
        cli_description="姓名学解读器：XingmingResult JSON → 六段解读",
    ))
