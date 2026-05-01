"""统一错误类型 FortuneError。

设计原则（与 tt-divination/src/lib/errors.ts 对齐）：
    - 所有跨模块的异常都包成 FortuneError
    - module 标识来源（bazi/ziwei/...）
    - code 标识错误类别（invalid-input/out-of-range/invariant/...）
    - userMessage 是用户可见的友好文案，message 是技术调试用
"""

from __future__ import annotations

from typing import Any, Mapping, Optional


VALID_CODES = frozenset(
    {
        "invalid-input",      # 入参格式不对/缺失
        "out-of-range",       # 入参超出支持范围
        "invariant",          # 内部不变量被违反（理论不该发生）
        "empty-dataset",      # 数据资产缺失
        "provider-error",     # LLM Provider 调用失败
        "unknown",            # 兜底
    }
)


class FortuneError(Exception):
    """命理模块统一异常类型。"""

    def __init__(
        self,
        module: str,
        code: str,
        message: str,
        *,
        user_message: Optional[str] = None,
        details: Optional[Mapping[str, Any]] = None,
        cause: Optional[BaseException] = None,
    ) -> None:
        if code not in VALID_CODES:
            code = "unknown"
        super().__init__(message)
        self.module = module
        self.code = code
        self.message = message
        self.user_message = user_message or self._default_user_message(code)
        self.details = dict(details) if details else {}
        self.__cause__ = cause

    @staticmethod
    def _default_user_message(code: str) -> str:
        return {
            "invalid-input": "输入信息有误，请检查后重试。",
            "out-of-range": "提供的日期超出当前支持范围。",
            "invariant": "命理算法内部出现异常，请稍后再试。",
            "empty-dataset": "命理数据资产缺失，请联系开发者。",
            "provider-error": "AI 解读服务暂时不可用，请稍后再试。",
            "unknown": "发生未知错误。",
        }.get(code, "发生未知错误。")

    def to_dict(self) -> dict[str, Any]:
        return {
            "module": self.module,
            "code": self.code,
            "message": self.message,
            "user_message": self.user_message,
            "details": dict(self.details),
        }

    def __repr__(self) -> str:
        return (
            f"FortuneError(module={self.module!r}, code={self.code!r}, "
            f"message={self.message!r}, details={self.details!r})"
        )

    @classmethod
    def is_(cls, err: Any) -> bool:
        return isinstance(err, cls)
