"""八字 Skill 解读器：BaziChart JSON → LLM 命理解读文本。

输入：calculate.py 输出的 BaziChart JSON（stdin / 文件 / --json）
输出：
    - 默认：调 LLM 输出完整解读
    - --mock：跳过 LLM 调用，打印 system+user 两段 prompt 的渲染预览
    - --print-prompt：仅渲染 prompt 不调 LLM（独立于 mock，便于人工 review）

CLI 用法：
    # 联管 calculate→interpret
    python3 calculate.py --calendar lunar --year 1990 --month 4 --day 27 \
        --hour 12 --minute 0 --gender male \
        | python3 interpret.py --stdin --mock

    # 独立调用
    python3 interpret.py --chart-file /path/chart.json --provider doubao
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Optional

from errors import FortuneError
from provider import LlmProvider, make_provider


_PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


def _load_prompt(name: str) -> str:
    p = _PROMPTS_DIR / f"{name}.md"
    if not p.exists():
        raise FortuneError(
            module="bazi",
            code="invariant",
            message=f"prompt 模板不存在: {p}",
        )
    return p.read_text(encoding="utf-8")


def _pillar_meaning(p: dict[str, Any]) -> str:
    """一柱的一句话特征（供 LLM 解读时索引）。"""
    return f"{p['ganElement']}·{p['zhiElement']}相，纳音{p['nayin']}"


def _format_elements(elements: dict[str, float]) -> str:
    name_map = {"wood": "木", "fire": "火", "earth": "土", "metal": "金", "water": "水"}
    parts = [f"{name_map[k]} {round(v, 2):g}" for k, v in elements.items()]
    return " / ".join(parts)


def _format_decades_lines(decades: list[dict[str, Any]]) -> str:
    lines = []
    for d in decades:
        lines.append(
            f"  {d['ageStart']:>3}–{d['ageEnd']:<3}岁（{d['yearStart']}–{d['yearEnd']}）"
            f"{d['ganzhi']}  {d['tenGod']}"
        )
    return "\n".join(lines)


def _day_master_label(strength: str, element: str) -> str:
    return f"日主{strength}，自坐{element}局"


def render_user_prompt(
    chart: dict[str, Any],
    user_question: Optional[str] = None,
) -> str:
    """从 BaziChart 渲染 user prompt。"""
    template = _load_prompt("user")

    chart_template_start = template.find("```\n") + 4
    chart_template_end = template.find("\n```", chart_template_start)
    if chart_template_start < 4 or chart_template_end < 0:
        raise FortuneError(
            module="bazi",
            code="invariant",
            message="user.md 缺少 ``` 包裹的模板段",
        )
    template_body = template[chart_template_start:chart_template_end]

    pillars = chart["pillars"]
    dm = chart["dayMaster"]
    pattern = chart["pattern"]
    cl = chart["childLimit"]
    inp = chart.get("input", {})

    if inp.get("birthplace") or inp.get("longitude"):
        bp_text = (
            f"出生地：{inp.get('birthplace') or '经度 '+str(inp.get('longitude'))+'°E'}"
            f"（已应用真太阳时校正）"
        )
    else:
        bp_text = ""

    pattern_through = ""
    if pattern.get("through"):
        through_map = {"year": "年柱", "month": "月柱", "hour": "时柱"}
        pattern_through = f"，{through_map.get(pattern['through'], pattern['through'])}透出"

    favorable = "、".join(chart["favorableElements"]) if chart["favorableElements"] else "无"
    unfavorable = (
        "、".join(chart["unfavorableElements"]) if chart["unfavorableElements"] else "无"
    )

    rendered = template_body.format(
        solar=chart["meta"]["solar"],
        lunar=chart["meta"]["lunar"],
        gender_title=chart["meta"]["genderTitle"],
        birthplace_line=bp_text,
        year_pillar=pillars["year"]["ganzhi"],
        year_meaning=_pillar_meaning(pillars["year"]),
        month_pillar=pillars["month"]["ganzhi"],
        month_meaning=_pillar_meaning(pillars["month"]),
        day_pillar=pillars["day"]["ganzhi"],
        day_meaning=_pillar_meaning(pillars["day"]),
        hour_pillar=pillars["hour"]["ganzhi"],
        hour_meaning=_pillar_meaning(pillars["hour"]),
        day_master_stem=dm["stem"],
        day_master_yinYang=dm["yinYang"],
        day_master_yinyang=dm["yinYang"],
        day_master_element=dm["element"],
        day_master_label=_day_master_label(chart["strength"], dm["element"]),
        pattern_name=pattern["name"],
        pattern_main_god=pattern["monthMainTenGod"],
        pattern_through=pattern_through,
        elements_summary=_format_elements(chart["elements"]),
        strength=chart["strength"],
        favorable=favorable,
        unfavorable=unfavorable,
        child_limit_start_age=cl["yearCount"],
        child_limit_start_months=cl["monthCount"],
        decades_lines=_format_decades_lines(chart["decades"]),
        user_question_section=(
            f"\n用户提问：{user_question}" if user_question else ""
        ),
    )

    rendered = rendered.lstrip("\n").rstrip()
    return rendered


def render_system_prompt() -> str:
    return _load_prompt("system").rstrip()


def interpret(
    chart: dict[str, Any],
    *,
    provider: LlmProvider,
    user_question: Optional[str] = None,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
) -> dict[str, Any]:
    """调 LLM 解读命盘。返回 {system, user, output, provider}。"""
    sys_prompt = render_system_prompt()
    user_prompt = render_user_prompt(chart, user_question)

    output = provider.complete(
        system=sys_prompt,
        user=user_prompt,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return {
        "system": sys_prompt,
        "user": user_prompt,
        "output": output,
        "provider": provider.config.name,
        "model": provider.config.model,
    }


def _build_argparser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="qimen-bazi.interpret",
        description="八字解读器：BaziChart JSON → LLM 解读文本",
    )
    p.add_argument("--chart-file", help="BaziChart JSON 文件路径")
    p.add_argument("--json", help="完整 BaziChart JSON 字符串")
    p.add_argument("--stdin", action="store_true", help="从 stdin 读 BaziChart JSON")
    p.add_argument("--question", help="用户的具体问题（如'今年事业如何'）")
    p.add_argument(
        "--provider",
        default=os.environ.get("BAZI_PROVIDER", "doubao"),
        choices=["doubao", "deepseek", "openai", "mock"],
    )
    p.add_argument("--model", help="模型名（不传则用 provider 默认）")
    p.add_argument("--temperature", type=float, default=0.7)
    p.add_argument("--max-tokens", type=int, default=2000)
    p.add_argument(
        "--mock",
        action="store_true",
        help="不调远端 LLM，使用内置 MockProvider；适合开发/调试 prompt",
    )
    p.add_argument(
        "--print-prompt",
        action="store_true",
        help="只渲染 prompt（system + user）打印到 stdout，不调 LLM",
    )
    p.add_argument("--pretty", action="store_true", help="格式化输出 JSON")
    return p


def _load_chart(args: argparse.Namespace) -> dict[str, Any]:
    if args.chart_file:
        return json.loads(Path(args.chart_file).read_text(encoding="utf-8"))
    if args.json:
        return json.loads(args.json)
    if args.stdin or not sys.stdin.isatty():
        raw = sys.stdin.read()
        if not raw.strip():
            raise FortuneError(
                module="bazi",
                code="invalid-input",
                message="stdin 为空；--stdin / --chart-file / --json 三选一",
            )
        return json.loads(raw)
    raise FortuneError(
        module="bazi",
        code="invalid-input",
        message="必须提供 --chart-file / --json / --stdin 之一",
    )


def main() -> int:
    args = _build_argparser().parse_args()

    try:
        chart = _load_chart(args)
    except FortuneError as e:
        json.dump({"error": e.to_dict()}, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return 1

    if args.print_prompt:
        sys_p = render_system_prompt()
        user_p = render_user_prompt(chart, args.question)
        print("===== system =====")
        print(sys_p)
        print("\n===== user =====")
        print(user_p)
        return 0

    provider_name = "mock" if args.mock else args.provider
    provider = make_provider(
        provider_name,
        model=args.model,
        temperature=args.temperature,
        max_tokens=args.max_tokens,
    )

    try:
        result = interpret(
            chart,
            provider=provider,
            user_question=args.question,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
        )
    except FortuneError as e:
        json.dump({"error": e.to_dict()}, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return 1

    json.dump(
        result,
        sys.stdout,
        ensure_ascii=False,
        indent=2 if args.pretty else None,
    )
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
