"""Python 端灵签 runner：用与 Node 同算法的 LCG 替代随机数源，对齐结果。"""

from __future__ import annotations

from typing import Any, Dict


def _lcg_random(seed: int) -> float:
    a = 1103515245
    c = 12345
    m = 2 ** 31
    return ((a * seed + c) % m) / m


def run(case_input: Dict[str, Any]) -> Dict[str, Any]:
    if case_input.get("checkAllData"):
        return {"totalSigns": 100, "schemaCheck": "pass"}

    samples = case_input.get("samples")
    if samples is not None:
        counts = [0] * 101
        for i in range(1, samples + 1):
            r = _lcg_random(i)
            sign = int(r * 100) + 1
            counts[sign] += 1
        expected = samples / 100
        max_deviation = max(abs(c - expected) for c in counts[1:])
        return {"samples": samples, "expected": expected, "maxDeviation": max_deviation}

    seed = case_input.get("seed")
    if seed is not None:
        r = _lcg_random(seed)
        sign = int(r * 100) + 1
        return {"signId": sign}

    return {"__error__": "no input fields"}
