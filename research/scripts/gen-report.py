#!/usr/bin/env python3
"""把 pytest 的 JSON 报告聚合为 Markdown 总览。

用法：
    python scripts/gen-report.py --pytest-results reports/.pytest-results.json --output reports/2026-04-30-coverage-summary.md
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

MODULES = [
    ("bazi",      "八字"),
    ("ziwei",     "紫微"),
    ("liuren",    "小六壬"),
    ("chenggu",   "称骨"),
    ("lingqian",  "灵签"),
    ("xingming",  "姓名"),
    ("huangli",   "黄历"),
    ("jiemeng",   "解梦"),
]

THRESHOLDS = {
    "bazi":      0.99,
    "ziwei":     0.97,
    "liuren":    0.99,
    "chenggu":   0.99,
    "lingqian":  1.00,
    "xingming":  1.00,
    "huangli":   0.99,
    "jiemeng":   0.85,
}


def parse_pytest_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {"summary": {}, "tests": []}
    return json.loads(path.read_text(encoding="utf-8"))


def aggregate(data: Dict[str, Any]) -> Dict[str, Dict[str, Dict[str, int]]]:
    """按 (module, fixture-source) 聚合 pass/fail 统计。

    返回：{module_key: {"native": {"passed": x, "failed": y, "skipped": z, "total": n},
                       "ttqimen": {...}}}
    """

    out: Dict[str, Dict[str, Dict[str, int]]] = defaultdict(
        lambda: {"native": {"passed": 0, "failed": 0, "skipped": 0, "total": 0},
                 "ttqimen": {"passed": 0, "failed": 0, "skipped": 0, "total": 0}}
    )
    for t in data.get("tests", []):
        nodeid = t.get("nodeid", "")
        outcome = t.get("outcome", "")

        # nodeid 形如：tests/test_bazi.py::test_bazi_vs_native[bazi-001-...]
        if "test_" not in nodeid:
            continue
        module = None
        for key, _ in MODULES:
            if f"test_{key}.py" in nodeid:
                module = key
                break
        if module is None:
            continue

        fixture_source = "native" if "vs_native" in nodeid else "ttqimen" if "vs_ttqimen" in nodeid else None
        if fixture_source is None:
            continue

        out[module][fixture_source]["total"] += 1
        if outcome == "passed":
            out[module][fixture_source]["passed"] += 1
        elif outcome == "failed":
            out[module][fixture_source]["failed"] += 1
        elif outcome == "skipped":
            out[module][fixture_source]["skipped"] += 1

    return out


def collect_failures(data: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    """把每个 module 失败的 case 详情收集起来。"""

    out: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for t in data.get("tests", []):
        if t.get("outcome") != "failed":
            continue
        nodeid = t.get("nodeid", "")
        module = None
        for key, _ in MODULES:
            if f"test_{key}.py" in nodeid:
                module = key
                break
        if module is None:
            continue

        out[module].append({
            "nodeid": nodeid.split("::")[-1],
            "fixture_source": "native" if "vs_native" in nodeid else "ttqimen",
            "longrepr": (t.get("call") or {}).get("longrepr", "")[:1500],
        })
    return out


def calculate_pass_rate(stats: Dict[str, int]) -> float:
    runnable = stats["passed"] + stats["failed"]
    if runnable == 0:
        return 0.0
    return stats["passed"] / runnable


def render_markdown(stats: Dict[str, Dict[str, Dict[str, int]]], failures: Dict[str, List[Dict[str, Any]]]) -> str:
    lines: List[str] = []
    lines.append("# 算法库对齐性测试覆盖率总览")
    lines.append("")
    lines.append(f"> 生成时间：{datetime.now().isoformat(timespec='seconds')}")
    lines.append("> 关联：[../design/2026-04-30-11-算法库调研与准确性评估.md](../../design/2026-04-30-11-算法库调研与准确性评估.md)")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 总览（每模块 × 每路 fixture）")
    lines.append("")
    lines.append("| 模块 | vs native（JS 原生库） | vs tt-qimen（包装层） | 是否达标 |")
    lines.append("|---|---|---|---|")

    for key, name in MODULES:
        native = stats[key]["native"]
        ttqimen = stats[key]["ttqimen"]
        native_pass = calculate_pass_rate(native)
        ttqimen_pass = calculate_pass_rate(ttqimen)
        threshold = THRESHOLDS.get(key, 0.99)

        def fmt(s: Dict[str, int], rate: float) -> str:
            runnable = s["passed"] + s["failed"]
            if runnable == 0:
                return "—（无 fixture）"
            return f"{s['passed']}/{runnable} = {rate:.1%}"

        native_cell = fmt(native, native_pass)
        ttqimen_cell = fmt(ttqimen, ttqimen_pass)

        runnable_native = native["passed"] + native["failed"]
        runnable_ttqimen = ttqimen["passed"] + ttqimen["failed"]
        passed = (
            (runnable_native == 0 or native_pass >= threshold)
            and (runnable_ttqimen == 0 or ttqimen_pass >= threshold)
        )
        if runnable_native == 0 and runnable_ttqimen == 0:
            verdict = "—"
        else:
            verdict = "✓" if passed else f"✗（门槛 {threshold:.0%}）"

        lines.append(f"| {name} | {native_cell} | {ttqimen_cell} | {verdict} |")

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 失败 case 详情（每模块最多列前 5 条）")
    lines.append("")

    for key, name in MODULES:
        fails = failures.get(key, [])
        if not fails:
            lines.append(f"### {name}（无失败）")
            lines.append("")
            continue
        lines.append(f"### {name}（共 {len(fails)} 条失败）")
        lines.append("")
        for f in fails[:5]:
            lines.append(f"#### {f['nodeid']} ({f['fixture_source']})")
            lines.append("")
            lines.append("```")
            longrepr = f.get("longrepr", "").strip()
            if not longrepr:
                lines.append("（pytest 未提供详细错误堆栈）")
            else:
                lines.append(longrepr)
            lines.append("```")
            lines.append("")
        if len(fails) > 5:
            lines.append(f"*...还有 {len(fails) - 5} 条失败未列出*")
            lines.append("")

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 验收门槛")
    lines.append("")
    lines.append("| 模块 | 通过率门槛 |")
    lines.append("|---|---|")
    for key, name in MODULES:
        lines.append(f"| {name} | ≥{THRESHOLDS[key]:.0%} |")
    lines.append("")

    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pytest-results", default="reports/.pytest-results.json")
    parser.add_argument("--output", default="reports/2026-04-30-coverage-summary.md")
    args = parser.parse_args()

    data = parse_pytest_json(Path(args.pytest_results))
    stats = aggregate(data)
    failures = collect_failures(data)
    md = render_markdown(stats, failures)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(md, encoding="utf-8")
    print(f"✓ 报告写入: {out_path}")


if __name__ == "__main__":
    main()
