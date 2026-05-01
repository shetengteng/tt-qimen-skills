"""Conftest for test/qimen-lingqian/ — wires up the skill's local scripts/ on sys.path
and clears stale cached modules from sibling skills before each test runs.
"""

from __future__ import annotations

import sys
from pathlib import Path


_REPO_ROOT = Path(__file__).resolve().parents[2]
_SCRIPTS_DIR = _REPO_ROOT / "skills" / "qimen-lingqian" / "scripts"

_CONFLICT_MODULES = (
    "calculate", "interpret", "errors", "data_loader",
    "city_longitude", "true_solar_time", "solar_lunar",
    "ganzhi", "provider", "skill_runner",
)


def _activate_skill_path() -> None:
    s = str(_SCRIPTS_DIR)
    while s in sys.path:
        sys.path.remove(s)
    sys.path.insert(0, s)
    for m in _CONFLICT_MODULES:
        sys.modules.pop(m, None)


# 收集前（每个 test 文件加载前）调用一次
def pytest_collectstart(collector):  # noqa: D401, ANN001
    _activate_skill_path()


# 每个 test 函数执行前再 reactivate（防止其他 skill conftest 把 path 替换走）
def pytest_runtest_setup(item):  # noqa: D401, ANN001
    _activate_skill_path()
