"""pytest 全局 fixture：双路 ground truth 加载器。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
FIXTURES_NATIVE = ROOT / "fixtures-native"
FIXTURES_TTQIMEN = ROOT / "fixtures-ttqimen"
INPUTS = ROOT / "case-inputs"


def _load_json(path: Path) -> list:
    if not path.exists():
        pytest.skip(f"fixture 缺失：{path}（请先运行 make fixtures）")
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def case_inputs():
    """加载 case-inputs/<module>-inputs.json 的人工编排测试矩阵。"""

    def _load(module: str) -> list:
        return _load_json(INPUTS / f"{module}-inputs.json")

    return _load


@pytest.fixture(scope="session")
def fixtures_native():
    """加载 fixtures-native/<module>-cases.json 的原生 JS 库 ground truth。"""

    def _load(module: str) -> list:
        return _load_json(FIXTURES_NATIVE / f"{module}-cases.json")

    return _load


@pytest.fixture(scope="session")
def fixtures_ttqimen():
    """加载 fixtures-ttqimen/<module>-cases.json 的 tt-qimen 包装层 ground truth。"""

    def _load(module: str) -> list:
        return _load_json(FIXTURES_TTQIMEN / f"{module}-cases.json")

    return _load
