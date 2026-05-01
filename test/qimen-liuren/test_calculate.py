"""小六壬 Skill 算法测试：复用 research/case-inputs/liuren-inputs.json。

注意：tt-qimen 的小六壬 path A 是"数字累加法"，path B 是"地支起卦法"——
两者算法不同，所以本测试 **只对自己的算法做正确性验证**，不与 fixtures 对齐。
对齐性测试见 research/tests/test_liuren.py（path B）。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills" / "qimen-liuren" / "scripts"))

from calculate import calculate, _clock_hour_to_branch_index  # noqa: E402


_ROOT = Path(__file__).resolve().parents[2]
_RESEARCH_INPUTS = _ROOT / "research" / "case-inputs" / "liuren-inputs.json"


def test_palaces_order_correct() -> None:
    """落宫验证：design §2.3 例子，月 5 日 1 时 5 → 落速喜。"""
    r = calculate(month=5, day=1, hour=5, aspect="love")
    assert r["palace"]["name"] == "速喜"
    assert r["path"] == ["小吉", "小吉", "速喜"]


def test_invalid_month_raises() -> None:
    # 注意：FortuneError 在每个 skill 的 errors.py 中独立定义，
    # 跨 skill 测试时同名类不互通；用 type-name 比较 + code 字段更鲁棒。
    with pytest.raises(Exception) as exc:
        calculate(month=13, day=1, hour=1, aspect="overall")
    assert type(exc.value).__name__ == "FortuneError"
    assert exc.value.code == "invalid-input"


def test_invalid_aspect_raises() -> None:
    with pytest.raises(Exception) as exc:
        calculate(month=1, day=1, hour=1, aspect="bogus")
    assert type(exc.value).__name__ == "FortuneError"
    assert exc.value.code == "invalid-input"


def test_clock_hour_branch_mapping() -> None:
    assert _clock_hour_to_branch_index(0) == 1
    assert _clock_hour_to_branch_index(23) == 1
    assert _clock_hour_to_branch_index(1) == 2
    assert _clock_hour_to_branch_index(2) == 2
    assert _clock_hour_to_branch_index(3) == 3
    assert _clock_hour_to_branch_index(11) == 7
    assert _clock_hour_to_branch_index(12) == 7
    assert _clock_hour_to_branch_index(13) == 8


def test_last_id_avoids_repeat() -> None:
    """如果落宫与上次相同，应自动顺移一格。"""
    r1 = calculate(month=1, day=1, hour=1, aspect="overall")
    name1 = r1["palace"]["name"]
    palaces_order = ["大安", "留连", "速喜", "赤口", "小吉", "空亡"]
    last_id = palaces_order.index(name1)
    r2 = calculate(month=1, day=1, hour=1, aspect="overall", last_id=last_id)
    assert r2["palace"]["name"] != name1


def _load_research_inputs() -> list[dict[str, Any]]:
    if not _RESEARCH_INPUTS.exists():
        return []
    return json.loads(_RESEARCH_INPUTS.read_text(encoding="utf-8"))


_INPUTS = _load_research_inputs()


_CATEGORY_TO_ASPECT = {
    "fortune": "overall",
    "career": "career",
    "love": "love",
    "wealth": "wealth",
    "health": "health",
    "travel": "travel",
}


@pytest.mark.parametrize("case", _INPUTS, ids=lambda c: c["id"])
def test_calculate_runs_clean_for_research_inputs(case: dict[str, Any]) -> None:
    """所有 research/case-inputs（ISO 时间 + category）都能跑通。"""
    from datetime import datetime
    from tyme4py.solar import SolarDay

    inp = case["input"]
    now_iso = inp.get("now")
    if not now_iso:
        pytest.skip("case 缺 now")

    dt = datetime.fromisoformat(now_iso.replace("+08:00", ""))
    sd = SolarDay.from_ymd(dt.year, dt.month, dt.day)
    ld = sd.get_lunar_day()
    month = abs(ld.get_lunar_month().get_month())
    day = ld.get_day()
    hour_idx = _clock_hour_to_branch_index(dt.hour)

    aspect = _CATEGORY_TO_ASPECT.get(inp.get("category", "fortune"), "overall")

    r = calculate(
        month=month,
        day=day,
        hour=hour_idx,
        aspect=aspect,
        question=inp.get("question"),
    )
    assert r["palace"]["name"] in ("大安", "留连", "速喜", "赤口", "小吉", "空亡")
    assert len(r["path"]) == 3
    assert r["palace"]["jiXiong"] in ("ji", "xiong", "neutral")
