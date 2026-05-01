"""老黄历 Skill 解读器。

支持两种 mode（取自 calculate.py 输出）：
    - day：单日完整黄历
    - find-good-day：未来 N 天内吉日 TOP 候选

入参：calculate.py 输出的 HuangliResult JSON
出参：通过 skill_runner 调 LLM
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from skill_runner import run_interpret


_PROMPTS = Path(__file__).resolve().parent.parent / "prompts"

_MATTER_CN = {
    "general": "通用",
    "jisi": "祭祀",
    "qifu": "祈福",
    "jiaqu": "嫁娶/结婚",
    "chuxing": "出行",
    "qianyue": "签约/立券",
    "kaishi": "开市/开业",
    "dongtu": "动土/修造",
    "ruzhai": "入宅/搬家",
    "potu": "破土/安葬",
}
_VERDICT_CN = {"yi": "宜", "ji": "忌", "ping": "平"}


def _format_day_body(chart: dict[str, Any]) -> str:
    d = chart["day"]
    matter = chart["matter"]
    matter_key = matter["key"]
    matter_cn = _MATTER_CN.get(matter_key, matter_key)
    verdict = matter["verdict"]
    verdict_cn = _VERDICT_CN.get(verdict, verdict)

    lucky = "\n".join(
        f"  · {h['name']}（{h['ganzhi']}）· {h['star']}"
        for h in d["luckyHours"][:6]
    ) or "  （无）"

    chong = d["chong"]
    return (
        f"日期：{d['dateIso']} 周{d['weekday']} · {d['lunarMonthDay']}（{d['lunarYearGanzhi']} 年）\n"
        f"格局：{d['ecliptic']} · {d['duty']} 日 · {d['twelveStar']}\n"
        f"星座：{d['constellation']}（{d['zodiac']}年）\n"
        f"\n"
        f"【宜】{('、'.join(d['recommends'][:6])) or '（无）'}\n"
        f"【忌】{('、'.join(d['avoids'][:6])) or '（无）'}\n"
        f"【吉神】{('、'.join(d['gods'][:4])) or '（无）'}\n"
        f"【凶神】{('、'.join(d['fiends'][:4])) or '（无）'}\n"
        f"\n"
        f"【您问的事】{matter_cn}（{matter_key}）→ 传统口径：{verdict_cn}\n"
        f"\n"
        f"【黄道吉时】（共 {len(d['luckyHours'])} 个）\n{lucky}\n"
        f"\n"
        f"【其他】\n"
        f"  · 节气：{d['term']}（{d['solarFestival'] or ''}{d['lunarFestival'] or ''}）\n"
        f"  · 冲煞：冲{chong['zodiac']}（{chong['ganzhi']}）· 煞{d['shaDirection']}方\n"
        f"  · 喜神：{d['joyDirection']} · 财神：{d['wealthDirection']} · "
        f"福神：{d['fuDirection']}\n"
        f"  · 彭祖百忌：{d['pengzuGan']}；{d['pengzuZhi']}\n"
        f"  · 胎神：{d['fetus']}"
    )


def _format_find_good_day_body(chart: dict[str, Any]) -> str:
    matter = chart["matter"]
    matter_cn = _MATTER_CN.get(matter, matter)
    candidates = chart.get("candidates", [])
    range_days = chart.get("rangeDays", "?")
    start = chart.get("from", "?")

    if not candidates:
        return (
            f"事由：{matter_cn}（{matter}）\n"
            f"扫描范围：从 {start} 起未来 {range_days} 天\n"
            f"\n"
            f"【未发现传统口径上『宜』该事的日子。】\n"
            f"建议：扩大范围（30 天 / 60 天）再扫描；或考虑接受『平』日。"
        )

    rows = []
    for i, c in enumerate(candidates[:7], 1):
        rows.append(
            f"  {i}. {c['dateIso']} 周{c['weekday']} {c['lunarMonthDay']} | "
            f"{c['ecliptic']} {c['duty']} | 黄道时辰 {c['luckyHourCount']} | "
            f"得分 {c['score']}"
        )

    return (
        f"事由：{matter_cn}（{matter}）\n"
        f"扫描范围：从 {start} 起未来 {range_days} 天\n"
        f"\n"
        f"【候选吉日】\n" + "\n".join(rows)
    )


def _prepare(chart: dict[str, Any], question: Optional[str]) -> dict[str, Any]:
    mode = chart.get("mode", "day")
    if mode == "day":
        body = _format_day_body(chart)
        section_title = "mode=day"
    else:
        body = _format_find_good_day_body(chart)
        section_title = "mode=find-good-day"

    if question:
        body += f"\n\n【用户提问】{question}"

    return {
        "mode": mode,
        "body": body,
        "mode_section_title": section_title,
    }


if __name__ == "__main__":
    raise SystemExit(run_interpret(
        module_name="huangli",
        prompts_dir=_PROMPTS,
        prepare_user_vars=_prepare,
        cli_description="老黄历解读器：HuangliResult JSON → 多段解读",
    ))
