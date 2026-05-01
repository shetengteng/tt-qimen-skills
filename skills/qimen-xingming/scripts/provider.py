"""LLM Provider 抽象层。

支持的 Provider（实际实现见 providers/ 子目录）：
    - doubao（火山方舟，国内首选）
    - openai_compat（OpenAI / DeepSeek / 其他兼容协议）
    - anthropic（Claude，可选 P0+1）
    - mock（开发期 / --mock 模式用，不真调远端）

调用契约：
    provider = make_provider("doubao", model="...", api_key="...")
    text = provider.complete(
        system="<system prompt>",
        user="<user prompt>",
        temperature=0.7,
        max_tokens=2000,
    )

设计取舍：
    - 只用最小子集（system + user → text），不暴露 streaming / tool calling
    - openai_compat 走标准 chat.completions API，配 base_url 即可适配多家
    - mock provider 直接吐回参数预览，方便 --mock 模式打印 prompt
"""

from __future__ import annotations

import abc
import os
from dataclasses import dataclass
from typing import Optional

from errors import FortuneError


@dataclass
class ProviderConfig:
    name: str
    model: str
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 2000
    timeout: float = 60.0


class LlmProvider(abc.ABC):
    """LLM Provider 抽象基类。"""

    name: str

    def __init__(self, config: ProviderConfig) -> None:
        self.config = config

    @abc.abstractmethod
    def complete(
        self,
        *,
        system: str,
        user: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """发起一次同步 chat completion。"""

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} model={self.config.model}>"


class MockProvider(LlmProvider):
    """开发期 mock provider，不真调远端。

    返回 "[MOCK 解读]" 占位 + 完整 system/user prompt 渲染回显，方便人工核查。
    """

    name = "mock"

    def complete(
        self,
        *,
        system: str,
        user: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        return (
            "## [MOCK 解读]\n\n"
            "（这是 --mock 模式的占位输出；真实运行时会调 LLM 输出命理解读）\n\n"
            "---\n\n"
            "### system prompt 长度\n"
            f"{len(system)} 字符\n\n"
            "### user prompt 长度\n"
            f"{len(user)} 字符\n\n"
            "### 请求参数\n"
            f"- model: {self.config.model}\n"
            f"- temperature: {temperature if temperature is not None else self.config.temperature}\n"
            f"- max_tokens: {max_tokens if max_tokens is not None else self.config.max_tokens}\n"
        )


class OpenAICompatProvider(LlmProvider):
    """OpenAI 协议兼容 Provider（OpenAI / DeepSeek / Doubao 火山方舟 / 其他）。

    Doubao 配置示例：
        ProviderConfig(
            name="doubao",
            model="doubao-1-5-pro-32k-250115",
            api_key=os.environ["ARK_API_KEY"],
            base_url="https://ark.cn-beijing.volces.com/api/v3",
        )

    DeepSeek 配置示例：
        ProviderConfig(
            name="deepseek",
            model="deepseek-chat",
            api_key=os.environ["DEEPSEEK_API_KEY"],
            base_url="https://api.deepseek.com",
        )
    """

    name = "openai-compat"

    def complete(
        self,
        *,
        system: str,
        user: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        try:
            from openai import OpenAI
        except ImportError as e:
            raise FortuneError(
                module="provider",
                code="provider-error",
                message="openai 包未安装；请 `pip install openai>=1.40`",
                cause=e,
            ) from e

        if not self.config.api_key:
            raise FortuneError(
                module="provider",
                code="provider-error",
                message=f"{self.config.name} 缺少 api_key",
                details={"provider": self.config.name},
            )

        client = OpenAI(
            api_key=self.config.api_key,
            base_url=self.config.base_url,
            timeout=self.config.timeout,
        )

        try:
            resp = client.chat.completions.create(
                model=self.config.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=temperature if temperature is not None else self.config.temperature,
                max_tokens=max_tokens if max_tokens is not None else self.config.max_tokens,
            )
        except Exception as e:
            raise FortuneError(
                module="provider",
                code="provider-error",
                message=f"{self.config.name} chat.completions 调用失败: {e}",
                cause=e,
            ) from e

        if not resp.choices or not resp.choices[0].message:
            raise FortuneError(
                module="provider",
                code="provider-error",
                message=f"{self.config.name} 返回为空",
                details={"model": self.config.model},
            )

        text = resp.choices[0].message.content or ""
        return text


_DOUBAO_DEFAULT_BASE = "https://ark.cn-beijing.volces.com/api/v3"
_DEEPSEEK_DEFAULT_BASE = "https://api.deepseek.com"


def make_provider(
    name: str,
    *,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: int = 2000,
) -> LlmProvider:
    """工厂函数：根据 name 返回相应 Provider 实例。

    Args:
        name: "doubao" | "deepseek" | "openai" | "mock"
        model: 模型名（不同 provider 默认值不同）
        api_key: 显式 API key；缺省则从环境变量读取
        base_url: 显式 base URL；缺省走 provider 默认
    """

    name = name.lower().strip()

    if name == "mock":
        return MockProvider(
            ProviderConfig(
                name="mock",
                model=model or "mock-1.0",
                temperature=temperature,
                max_tokens=max_tokens,
            )
        )

    if name == "doubao":
        return OpenAICompatProvider(
            ProviderConfig(
                name="doubao",
                model=model or os.environ.get("DOUBAO_MODEL", "doubao-1-5-pro-32k-250115"),
                api_key=api_key or os.environ.get("ARK_API_KEY") or os.environ.get("DOUBAO_API_KEY"),
                base_url=base_url or os.environ.get("DOUBAO_BASE_URL", _DOUBAO_DEFAULT_BASE),
                temperature=temperature,
                max_tokens=max_tokens,
            )
        )

    if name == "deepseek":
        return OpenAICompatProvider(
            ProviderConfig(
                name="deepseek",
                model=model or "deepseek-chat",
                api_key=api_key or os.environ.get("DEEPSEEK_API_KEY"),
                base_url=base_url or _DEEPSEEK_DEFAULT_BASE,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        )

    if name in ("openai", "openai-compat"):
        return OpenAICompatProvider(
            ProviderConfig(
                name="openai",
                model=model or "gpt-4o-mini",
                api_key=api_key or os.environ.get("OPENAI_API_KEY"),
                base_url=base_url or os.environ.get("OPENAI_BASE_URL"),
                temperature=temperature,
                max_tokens=max_tokens,
            )
        )

    raise FortuneError(
        module="provider",
        code="invalid-input",
        message=f"未知 provider name: {name!r}",
        details={"supported": ["doubao", "deepseek", "openai", "mock"]},
    )
