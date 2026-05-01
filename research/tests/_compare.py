"""字段级 dict 比对工具，输出『字段级 diff 列表』方便测试报告聚合。"""

from __future__ import annotations

from typing import Any, Dict, List


def diff_dict(actual: Any, expected: Any, path: str = "") -> List[Dict[str, Any]]:
    """递归 diff，返回所有不一致的字段。

    返回格式：
        [{"path": "pillars.year", "actual": "庚午", "expected": "庚午"}]
    """

    diffs: List[Dict[str, Any]] = []

    if isinstance(expected, dict) and isinstance(actual, dict):
        keys = set(expected.keys()) | set(actual.keys())
        for k in sorted(keys):
            new_path = f"{path}.{k}" if path else k
            if k not in actual:
                diffs.append({"path": new_path, "actual": "<MISSING>", "expected": expected.get(k)})
            elif k not in expected:
                diffs.append({"path": new_path, "actual": actual.get(k), "expected": "<MISSING>"})
            else:
                diffs.extend(diff_dict(actual[k], expected[k], new_path))
        return diffs

    if isinstance(expected, list) and isinstance(actual, list):
        if len(expected) != len(actual):
            diffs.append({
                "path": path,
                "actual": f"<list-length={len(actual)}>",
                "expected": f"<list-length={len(expected)}>",
            })
        for i in range(min(len(expected), len(actual))):
            diffs.extend(diff_dict(actual[i], expected[i], f"{path}[{i}]"))
        return diffs

    if actual != expected:
        diffs.append({"path": path, "actual": actual, "expected": expected})

    return diffs


def calculate_pass_rate(total_diffs: int, total_fields: int) -> float:
    if total_fields == 0:
        return 1.0
    return max(0.0, 1.0 - total_diffs / total_fields)
