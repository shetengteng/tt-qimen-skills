"""端到端单测：模拟用户实际场景，subprocess 走 calculate.py → interpret.py 全流程。

校验：
- calculate.py 输出合法 JSON 且关键字段存在
- interpret.py --mock 输出包含 system + user + output 三段
- 整条 pipeline 不抛异常
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest


SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "skills" / "qimen-bazi" / "scripts"
CALCULATE = SCRIPTS_DIR / "calculate.py"
INTERPRET = SCRIPTS_DIR / "interpret.py"


def _run_calculate(args: list[str]) -> dict:
    """跑 calculate.py，返回解析后的 JSON。"""
    proc = subprocess.run(
        [sys.executable, str(CALCULATE), *args],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, (
        f"calculate.py exited with {proc.returncode}\n"
        f"stdout: {proc.stdout}\nstderr: {proc.stderr}"
    )
    return json.loads(proc.stdout)


def _run_pipeline(args: list[str]) -> dict:
    """跑 calculate | interpret --mock，返回 interpret 的输出 JSON。"""
    calc = subprocess.run(
        [sys.executable, str(CALCULATE), *args],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert calc.returncode == 0, f"calculate failed: {calc.stderr}"

    interp = subprocess.run(
        [sys.executable, str(INTERPRET), "--stdin", "--mock"],
        input=calc.stdout,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert interp.returncode == 0, (
        f"interpret.py exited with {interp.returncode}\n"
        f"stdout: {interp.stdout}\nstderr: {interp.stderr}"
    )
    return json.loads(interp.stdout)


SCENARIOS = [
    {
        "name": 'test_e2e_male_solar_1990',
        "args": ['--year', '1990', '--month', '5', '--day', '20', '--hour', '12', '--minute', '0', '--gender', 'male'],
        "calc_assertions": [
            ('result["pillars"]["year"]["ganzhi"]', '"庚午"'),
            ('result["pillars"]["day"]["ganzhi"]', '"乙酉"'),
            ('result["dayMaster"]["element"]', '"木"'),
            ('len(result["decades"])', '10'),
            ('len(result["flowYears"])', '10'),
        ],
    },
    {
        "name": 'test_e2e_female_lunar_with_city',
        "args": ['--calendar', 'lunar', '--year', '1990', '--month', '4', '--day', '27', '--hour', '12', '--gender', 'female', '--birthplace', '上海'],
        "calc_assertions": [
            ('result["meta"]["genderTitle"]', '"坤造"'),
            ('result["input"]["birthplace"]', '"上海"'),
            ('120 < result["input"]["longitude"] < 125', 'True'),
        ],
    },
]


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[s["name"] for s in SCENARIOS])
def test_calculate_outputs_valid_json(scenario):
    """calculate.py 输出合法 JSON 并且关键字段满足业务断言。"""
    result = _run_calculate(scenario["args"])
    for expr, expected in scenario["calc_assertions"]:
        actual = eval(expr, {"result": result})  # noqa: S307
        expected_val = eval(expected, {"result": result})  # noqa: S307
        assert actual == expected_val, (
            f"assertion failed: {expr} = {actual!r}, expected {expected_val!r}"
        )


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[s["name"] for s in SCENARIOS])
def test_pipeline_mock_renders(scenario):
    """端到端 pipeline 用 mock provider 跑通：渲染 system + user prompt 不抛异常。"""
    out = _run_pipeline(scenario["args"])
    assert "system" in out, f"missing 'system' in output: {list(out)}"
    assert "user" in out, f"missing 'user' in output: {list(out)}"
    assert out.get("provider") == "mock"
    assert len(out["system"]) > 100, "system prompt looks too short"
    assert len(out["user"]) > 50, "user prompt looks too short"
