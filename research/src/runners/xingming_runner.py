"""Python 端姓名 runner：纯查表实现，使用与 Node 端同款的笔画 demo 字典。"""

from __future__ import annotations

from typing import Any, Dict

STROKES_DEMO: Dict[str, int] = {
    "张": 11, "三": 3, "李": 7, "雷": 13, "韩": 17, "梅": 11, "王": 4, "二": 2, "麻": 11, "子": 3,
    "欧": 15, "阳": 17, "锋": 15, "诸": 16, "葛": 15, "亮": 9, "龘": 48, "陳": 16, "建": 9, "華": 14,
    "陈": 16, "林": 8, "婉": 11, "清": 12,
}


def run(case_input: Dict[str, Any]) -> Dict[str, Any]:
    if case_input.get("checkStrokesCoverage"):
        return {"coverageStatus": "partial", "sampleStrokesCount": len(STROKES_DEMO)}

    if case_input.get("checkNumerology81"):
        return {"numerology81Coverage": "需要后端断言"}

    name = case_input.get("fullName", "")
    chars = list(name)
    strokes = [STROKES_DEMO.get(ch) for ch in chars]
    total = sum(s for s in strokes if s is not None)
    return {
        "name": name,
        "chars": chars,
        "strokes": strokes,
        "totalStrokes": total,
        "canCompute": all(s is not None for s in strokes),
    }
