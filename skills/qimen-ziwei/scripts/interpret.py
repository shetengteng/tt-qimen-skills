"""紫微 Skill 解读器。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from skill_runner import run_interpret


_PROMPTS = Path(__file__).resolve().parent.parent / "prompts"


def _format_palaces(palaces: list[dict[str, Any]]) -> str:
    lines = []
    for p in palaces:
        maj = " ".join(p["majorStars"]) if p["majorStars"] else "—"
        minor = " ".join(p["minorStars"]) if p["minorStars"] else "—"
        lines.append(
            f"  {p['name']:8s}{p['heavenlyStem']}{p['earthlyBranch']}"
            f" · 主星 {maj} · 副星 {minor}"
        )
    return "\n".join(lines)


def _ming_palace(palaces: list[dict[str, Any]]) -> dict[str, Any] | None:
    for p in palaces:
        if p["name"] == "命宫":
            return p
    return None


def _ziwei_palace(palaces: list[dict[str, Any]]) -> dict[str, Any] | None:
    for p in palaces:
        if "紫微" in p["majorStars"]:
            return p
    return None


def _summarize_palace(label: str, p: dict[str, Any] | None) -> str:
    if p is None:
        return f"  {label}：未找到"
    maj = "、".join(p["majorStars"]) if p["majorStars"] else "（空宫，借对宫主星）"
    minor = "、".join(p["minorStars"]) if p["minorStars"] else "（无白名单副星）"
    return (
        f"  {label}：{p['name']}（{p['heavenlyStem']}{p['earthlyBranch']}）"
        f"\n    主星：{maj}"
        f"\n    副星：{minor}"
    )


def _format_natal_sihua(natal: dict[str, Any]) -> str:
    if not natal:
        return "  （无四化数据）"
    lines = []
    for key in ("lu", "quan", "ke", "ji"):
        if key in natal:
            v = natal[key]
            lines.append(f"  化{v['mutagen']} → {v['star']} 落在 {v['palaceName']}（{v['earthlyBranch']}）")
    return "\n".join(lines) if lines else "  （无四化数据）"


def _format_decadals(decadals: list[dict[str, Any]]) -> str:
    if not decadals:
        return "  （无大限数据）"
    lines = []
    for d in decadals:
        rng = d.get("range") or [0, 0]
        lines.append(f"  {rng[0]:>3d}-{rng[1]:>3d} 岁  {d['heavenlyStem']}{d['earthlyBranch']}  {d['palaceName']}")
    return "\n".join(lines)


def _format_horoscope(hs: dict[str, Any] | None) -> str:
    if not hs or hs.get("error"):
        return "  （无运限数据）"
    lines = [f"  目标日：{hs.get('targetDate')}（{hs.get('lunarDate')}）"]
    for level_name, label in [("decadal", "大限"), ("yearly", "流年"), ("age", "小限"), ("monthly", "月运")]:
        lv = hs.get(level_name)
        if lv:
            mu = "/".join(lv.get("mutagen") or [])
            lines.append(f"  {label}：{lv.get('heavenlyStem')}{lv.get('earthlyBranch')} 化 [{mu}]")
    return "\n".join(lines)


def _format_flow_years(fy: list[dict[str, Any]] | None, n: int = 5) -> str:
    if not fy:
        return "  （无流年数据）"
    lines = []
    for f in fy[:n]:
        mu = "/".join(f.get("mutagen") or [])
        marker = " ◀ 当年" if f.get("current") else ""
        lines.append(f"  {f['year']}  {f['ganzhi']}  化 [{mu}]{marker}")
    return "\n".join(lines)


def _format_palace_readings(readings: list[dict[str, Any]] | None, n: int = 8) -> str:
    if not readings:
        return "  （无主星论命）"
    lines = []
    for r in readings[:n]:
        lines.append(f"  {r['palaceName']} × {r['star']}（{r['verdict']}）：{r['text']}")
    return "\n".join(lines)


def _prepare(chart: dict[str, Any], question: Optional[str]) -> dict[str, Any]:
    palaces = chart["palaces"]
    meta = chart.get("meta", {}) or {}
    inp = chart.get("input", {}) or {}

    ming = _ming_palace(palaces)
    ziwei = _ziwei_palace(palaces)

    bg_parts = []
    if inp.get("calendar") == "lunar":
        bg_parts.append("（输入为农历）")
    if inp.get("isLeapMonth"):
        bg_parts.append("闰月")
    if meta.get("trueSolarOffsetMinutes"):
        bg_parts.append(f"真太阳时已校正 {meta['trueSolarOffsetMinutes']} 分钟")
    if question:
        bg_parts.append(f"用户追问：{question}")
    bg = "；".join(bg_parts) if bg_parts else "（无）"

    birthplace_line = ""
    if meta.get("birthCity") or meta.get("longitude"):
        loc = meta.get("birthCity") or f"经度 {meta.get('longitude')}"
        birthplace_line = f"出生地：{loc}"

    sanfang = chart.get("sanfangSizheng") or {}

    return {
        "solar_str": meta.get("solar") or f"{inp['year']}-{inp['month']}-{inp['day']} (输入)",
        "lunar_str": meta.get("lunar") or "—",
        "chinese_date": meta.get("chineseDate") or "—",
        "gender_cn": "男" if inp.get("gender") == "male" else "女",
        "birthplace_line": birthplace_line,
        "soul": chart["soul"],
        "body": chart["body"],
        "five_elements_class": chart["fiveElementsClass"],
        "palaces_block": _format_palaces(palaces),
        "ming_palace_summary": _summarize_palace("命宫", ming),
        "ziwei_palace_summary": _summarize_palace("紫微所在", ziwei),
        "natal_sihua_block": _format_natal_sihua(chart.get("natalSihua") or {}),
        "sanfang_summary": sanfang.get("summary", "—"),
        "decadals_block": _format_decadals(chart.get("decadals") or []),
        "horoscope_block": _format_horoscope(chart.get("horoscope")),
        "flow_years_block": _format_flow_years(chart.get("flowYears")),
        "palace_major_readings_block": _format_palace_readings(chart.get("palaceMajorReadings"), n=14),
        "minor_star_readings_block": _format_palace_readings(chart.get("minorStarReadings"), n=12),
        "input_bg": bg,
    }


if __name__ == "__main__":
    raise SystemExit(run_interpret(
        module_name="ziwei",
        prompts_dir=_PROMPTS,
        prepare_user_vars=_prepare,
        cli_description="紫微解读器：ZiweiResult JSON → 六段命盘解读",
    ))
