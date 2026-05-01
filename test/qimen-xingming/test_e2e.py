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


SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "skills" / "qimen-xingming" / "scripts"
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
        "name": 'test_e2e_zhang_wei',
        "args": ['--surname', '张', '--given', '伟'],
        "calc_assertions": [
            ('result["fullName"]', '"张伟"'),
            ('result["surnameLen"]', '1'),
            ('result["givenLen"]', '1'),
            ('result["isCompoundSurname"]', 'False'),
            ('"grids" in result', 'True'),
            ('"sancai" in result', 'True'),
            ('"overallScore" in result', 'True'),
            ('len(result["chars"])', '2'),
        ],
    },
    {
        "name": 'test_e2e_compound_surname',
        "args": ['--surname', '司马', '--given', '相如'],
        "calc_assertions": [
            ('result["isCompoundSurname"]', 'True'),
            ('result["surnameLen"]', '2'),
            ('result["givenLen"]', '2'),
            ('len(result["chars"])', '4'),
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
