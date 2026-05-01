"""数据资产加载工具。

JSON 资产由 tt-divination 项目通过 `npm run export-data` 同步生成，
统一格式：
    {
        "_meta": {"source": "...", "exportedAt": "...", "version": "..."},
        "data": {...}
    }

本模块只暴露 `load_json(path)`：返回 wrapped["data"] 部分（去掉 _meta）。
如果调用方需要 _meta，用 `load_full(path)`。
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict

from errors import FortuneError


_DATA_ROOT = Path(__file__).resolve().parent / "data"


def _resolve_path(rel_path: str) -> Path:
    p = (_DATA_ROOT / rel_path).resolve()
    if not p.is_relative_to(_DATA_ROOT):
        raise FortuneError(
            module="shared",
            code="invalid-input",
            message=f"path traversal detected: {rel_path}",
            details={"rel_path": rel_path},
        )
    return p


@lru_cache(maxsize=64)
def load_full(rel_path: str) -> Dict[str, Any]:
    """加载完整 JSON（含 _meta）。"""
    p = _resolve_path(rel_path)
    if not p.exists():
        raise FortuneError(
            module="shared",
            code="empty-dataset",
            message=f"数据资产不存在: {rel_path}",
            details={"resolved": str(p)},
        )
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise FortuneError(
            module="shared",
            code="invariant",
            message=f"数据资产 JSON 解析失败: {rel_path}",
            details={"resolved": str(p), "error": str(e)},
            cause=e,
        ) from e


def load_json(rel_path: str) -> Any:
    """加载 JSON 资产并返回 data 字段（去掉 _meta wrapper）。

    Args:
        rel_path: 相对 scripts/data/ 的路径，如 "bazi/tenGods.json"

    Returns:
        wrapped["data"] 部分（dict / list 等）
    """
    full = load_full(rel_path)
    if isinstance(full, dict) and "data" in full:
        return full["data"]
    return full
