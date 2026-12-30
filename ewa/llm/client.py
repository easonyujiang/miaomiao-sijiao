"""统一的 LLM 客户端

封装 Kimi (Moonshot) 和 DeepSeek 的 API 调用。
提供 chat() 和 chat_json() 两个主要接口。

优先级：Kimi → DeepSeek → 返回 None

可通过环境变量覆盖默认 endpoint 和模型：
- MOONSHOT_API_KEY / KIMI_API_KEY
- MOONSHOT_BASE_URL（默认 https://api.moonshot.cn/v1）
- MOONSHOT_MODEL（默认 moonshot-v1-8k）
- DEEPSEEK_API_KEY
- DEEPSEEK_BASE_URL（默认 https://api.deepseek.com/v1）
- DEEPSEEK_MODEL（默认 deepseek-chat）
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from ewa.config import MOONSHOT_API_KEY, DEEPSEEK_API_KEY

logger = logging.getLogger(__name__)


class LLMClient:
    """统一的 LLM 调用客户端。

    >>> client = LLMClient()
    >>> answer = await client.chat("你是猫娘", "你好")
    >>> result = await client.chat_json("你是JSON评分助手", "{...}")
    """

    import os as _os

    # Provider 配置（允许通过环境变量覆盖 endpoint、模型和温度）
    _PROVIDERS = [
        {
            "name": "kimi",
            "api_key_attr": "kimi_key",
            "api_url": _os.getenv("MOONSHOT_BASE_URL", "https://api.moonshot.cn/v1").rstrip("/") + "/chat/completions",
            "model": _os.getenv("MOONSHOT_MODEL", "moonshot-v1-8k"),
            "temperature": float(_os.getenv("MOONSHOT_TEMPERATURE", "0.1")),
        },
        {
            "name": "deepseek",
            "api_key_attr": "deepseek_key",
            "api_url": _os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1").rstrip("/") + "/chat/completions",
            "model": _os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
            "temperature": float(_os.getenv("DEEPSEEK_TEMPERATURE", "0.1")),
        },
    ]

    def __init__(self) -> None:
        self._kimi_key = MOONSHOT_API_KEY
        self._deepseek_key = DEEPSEEK_API_KEY

    @property
    def is_available(self) -> bool:
        """是否有可用的 LLM provider。"""
        return bool(self._kimi_key or self._deepseek_key)

    async def chat(
        self,
        system: str,
        user: str,
        max_tokens: int = 600,
        temperature: float = 0.1,
        timeout: int = 20,
    ) -> str | None:
        """发送聊天请求，返回文本回复。

        Args:
            system: 系统提示词
            user: 用户消息
            max_tokens: 最大输出 token 数
            temperature: 生成温度
            timeout: 请求超时秒数

        Returns:
            LLM 返回的文本内容，或 None（所有 provider 不可用）
        """
        for provider in self._PROVIDERS:
            api_key = self._kimi_key if provider["name"] == "kimi" else self._deepseek_key
            if not api_key:
                continue

            result = await self._call(
                api_url=provider["api_url"],
                api_key=api_key,
                model=provider["model"],
                system=system,
                user=user,
                max_tokens=max_tokens,
                temperature=provider.get("temperature", temperature),
                timeout=timeout,
            )
            if result is not None:
                return result

        return None

    async def chat_json(
        self,
        system: str,
        user: str,
        max_tokens: int = 300,
        timeout: int = 20,
    ) -> dict[str, Any] | None:
        """发送聊天请求，返回解析后的 JSON 对象。

        自动处理 LLM 返回的各种 JSON 格式：
        - 纯 JSON
        - ```json ... ``` 代码块
        - 文本中的 { ... }

        Returns:
            解析后的 dict，或 None
        """
        text = await self.chat(
            system=system,
            user=user,
            max_tokens=max_tokens,
            temperature=0.1,
            timeout=timeout,
        )
        if text is None:
            return None
        return self._parse_json(text)

    @staticmethod
    async def _call(
        api_url: str,
        api_key: str,
        model: str,
        system: str,
        user: str,
        max_tokens: int,
        temperature: float,
        timeout: int,
    ) -> str | None:
        """执行实际的 HTTP 调用。"""
        try:
            import httpx

            async with httpx.AsyncClient(timeout=timeout) as client:
                res = await client.post(
                    api_url,
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={
                        "model": model,
                        "messages": [
                            {"role": "system", "content": system},
                            {"role": "user", "content": user},
                        ],
                        "max_tokens": max_tokens,
                        "temperature": temperature,
                    },
                )
                if res.status_code == 200:
                    return res.json()["choices"][0]["message"]["content"]
                logger.warning("LLM %s 返回 %s: %s", api_url, res.status_code, res.text[:200])
        except Exception as exc:
            logger.warning("LLM %s 调用失败: %s", api_url, exc)

        return None

    @staticmethod
    def _parse_json(text: str) -> dict[str, Any] | None:
        """从 LLM 返回文本中提取 JSON 对象。"""
        # 直接解析
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # 提取 ```json ... ``` 块
        m = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1))
            except json.JSONDecodeError:
                pass

        # 提取 { ... }
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                pass

        return None
