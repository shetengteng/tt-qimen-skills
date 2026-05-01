"""Runner 通用基类与工具。

每个 runner 是『把 case_input(dict) → calculated_result(dict)』的纯函数包装，
方便测试层批量调用并与 fixtures 对齐。
"""

from __future__ import annotations

from typing import Any, Callable, Dict


class RunnerError(Exception):
    """Runner 内部错误（用于在结果 JSON 里捕获）。"""

    def __init__(self, message: str, cause: Exception | None = None) -> None:
        super().__init__(message)
        self.cause = cause


def safe_call(fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Dict[str, Any]:
    """把任意 runner 调用封装为 {ok, result, error} 格式，避免 pytest 因为单个 case 异常而中断。"""

    try:
        return {"ok": True, "result": fn(*args, **kwargs)}
    except Exception as exc:  # noqa: BLE001 - 报告需要捕获所有错误
        return {
            "ok": False,
            "error": {
                "type": exc.__class__.__name__,
                "message": str(exc),
            },
        }
