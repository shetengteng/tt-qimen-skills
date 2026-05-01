"""Skill 通用运行器：把 calculate 输出 + prompt 模板 + LLM Provider 编排起来。

每个 skill 的 interpret.py 只需要：
    from skill_runner import run_interpret
    run_interpret(
        module_name='liuren',
        prompts_dir=Path(__file__).resolve().parent.parent / 'prompts',
        prepare_user_vars=lambda chart, question: {...},  # 可选，默认 chart 字段直接灌入
    )

避免 8 个 skill 各自抄一份 interpret.py。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Callable, Optional

from errors import FortuneError
from provider import LlmProvider, make_provider


PrepareUserVars = Callable[[dict[str, Any], Optional[str]], dict[str, Any]]


def _load_prompt(prompts_dir: Path, name: str) -> str:
    p = prompts_dir / f"{name}.md"
    if not p.exists():
        raise FortuneError(
            module="shared",
            code="invariant",
            message=f"prompt 模板不存在: {p}",
        )
    return p.read_text(encoding="utf-8")


def _extract_template_body(template: str) -> str:
    """如果模板含 ``` 包裹的代码块，返回该代码块；否则返回去除首尾空白后的全文。"""
    start = template.find("```\n")
    if start < 0:
        start = template.find("```")
        if start >= 0:
            nl = template.find("\n", start)
            if nl >= 0:
                start = nl + 1
        else:
            return template.strip()
    else:
        start = start + 4

    end = template.find("\n```", start)
    if end < 0:
        return template[start:].strip()
    return template[start:end]


def render_user_prompt(
    prompts_dir: Path,
    chart: dict[str, Any],
    *,
    user_question: Optional[str] = None,
    prepare_user_vars: Optional[PrepareUserVars] = None,
    extra_vars: Optional[dict[str, Any]] = None,
) -> str:
    template = _load_prompt(prompts_dir, "user")
    body = _extract_template_body(template)

    if prepare_user_vars is not None:
        vars_ = prepare_user_vars(chart, user_question)
    else:
        vars_ = dict(chart)

    if extra_vars:
        vars_.update(extra_vars)

    if "user_question_section" not in vars_:
        vars_["user_question_section"] = (
            f"\n用户提问：{user_question}" if user_question else ""
        )

    try:
        rendered = body.format(**vars_)
    except KeyError as e:
        raise FortuneError(
            module="shared",
            code="invariant",
            message=f"user prompt 占位符缺失: {e!r}",
            details={"missing_key": str(e), "available": sorted(vars_.keys())},
            cause=e,
        ) from e

    return rendered.lstrip("\n").rstrip()


def render_system_prompt(prompts_dir: Path) -> str:
    return _load_prompt(prompts_dir, "system").rstrip()


def interpret(
    chart: dict[str, Any],
    *,
    provider: LlmProvider,
    prompts_dir: Path,
    user_question: Optional[str] = None,
    prepare_user_vars: Optional[PrepareUserVars] = None,
    extra_vars: Optional[dict[str, Any]] = None,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
) -> dict[str, Any]:
    sys_prompt = render_system_prompt(prompts_dir)
    user_prompt = render_user_prompt(
        prompts_dir,
        chart,
        user_question=user_question,
        prepare_user_vars=prepare_user_vars,
        extra_vars=extra_vars,
    )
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


def _build_argparser(prog: str, description: str) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog=prog, description=description)
    p.add_argument("--chart-file", help="calculate.py 输出 JSON 的文件路径")
    p.add_argument("--json", help="完整 chart JSON 字符串")
    p.add_argument("--stdin", action="store_true", help="从 stdin 读 chart JSON")
    p.add_argument("--question", help="用户具体问题（追问场景用）")
    p.add_argument(
        "--provider",
        default=os.environ.get("FORTUNE_PROVIDER", "doubao"),
        choices=["doubao", "deepseek", "openai", "mock"],
    )
    p.add_argument("--model")
    p.add_argument("--temperature", type=float, default=0.7)
    p.add_argument("--max-tokens", type=int, default=2000)
    p.add_argument("--mock", action="store_true")
    p.add_argument("--print-prompt", action="store_true")
    p.add_argument("--pretty", action="store_true")
    return p


def _load_chart(args: argparse.Namespace, module: str) -> dict[str, Any]:
    if args.chart_file:
        return json.loads(Path(args.chart_file).read_text(encoding="utf-8"))
    if args.json:
        return json.loads(args.json)
    if args.stdin or not sys.stdin.isatty():
        raw = sys.stdin.read()
        if not raw.strip():
            raise FortuneError(
                module=module,
                code="invalid-input",
                message="stdin 为空；--stdin / --chart-file / --json 三选一",
            )
        return json.loads(raw)
    raise FortuneError(
        module=module,
        code="invalid-input",
        message="必须提供 --chart-file / --json / --stdin 之一",
    )


def run_interpret(
    *,
    module_name: str,
    prompts_dir: Path,
    prepare_user_vars: Optional[PrepareUserVars] = None,
    cli_description: Optional[str] = None,
) -> int:
    """Skill 标准 interpret.py 主入口。"""
    args = _build_argparser(
        prog=f"qimen-{module_name}.interpret",
        description=cli_description or f"{module_name} 解读器",
    ).parse_args()

    try:
        chart = _load_chart(args, module_name)
    except FortuneError as e:
        json.dump({"error": e.to_dict()}, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return 1

    if args.print_prompt:
        sys_p = render_system_prompt(prompts_dir)
        user_p = render_user_prompt(
            prompts_dir,
            chart,
            user_question=args.question,
            prepare_user_vars=prepare_user_vars,
        )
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
            prompts_dir=prompts_dir,
            user_question=args.question,
            prepare_user_vars=prepare_user_vars,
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
