"""本文件用于封装项目内最小 LLM 调用能力。

本文件的作用是提供统一的 OpenAI-compatible 调用入口，
并返回结构化 JSON 结果给上层 Agent 决策逻辑使用。
"""

import json
import re
from typing import Any

import httpx
from time import sleep
from app.common.config import settings

import logging
logger = logging.getLogger(__name__)

class LLMClient:
    """最小 LLM 客户端，负责请求组装与结构化结果解析。"""

    def _build_chat_url(self) -> str:
        return f"{settings.llm_base_url.rstrip('/')}/v1/chat/completions"

    @staticmethod
    def _normalize_content(raw_content: Any) -> str:
        if isinstance(raw_content, str):
            return raw_content.strip()
        if isinstance(raw_content, list):
            # 兼容部分模型返回分段内容的结构。
            text_parts: list[str] = []
            for item in raw_content:
                if isinstance(item, dict) and item.get("type") == "text":
                    text_parts.append(str(item.get("text", "")))
            return "".join(text_parts).strip()
        raise ValueError("LLM 返回内容格式不受支持")

    @staticmethod
    def _extract_json(content: str) -> dict:
        cleaned = content.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?", "", cleaned).strip()
            cleaned = re.sub(r"```$", "", cleaned).strip()

        parsed = json.loads(cleaned)
        if not isinstance(parsed, dict):
            raise ValueError("LLM 输出不是 JSON 对象")
        return parsed

    def _call_llm(self, system_prompt: str, user_prompt: str) -> str:
        """内部方法：调用 LLM 并返回原始内容。"""
        if settings.llm_provider != "openai_compatible":
            raise ValueError("当前仅支持 openai_compatible provider")
        if not settings.llm_api_key:
            raise ValueError("LLM_API_KEY 未配置")
        if not settings.llm_model:
            raise ValueError("LLM_MODEL 未配置")
        if not settings.llm_base_url:
            raise ValueError("LLM_BASE_URL 未配置")

        max_retries = 1
        retry_delay = 1
        last_exception = None

        for attempt in range(max_retries + 1):
            try:
                response = httpx.post(
                    self._build_chat_url(),
                    headers={
                        "Authorization": f"Bearer {settings.llm_api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": settings.llm_model,
                        "temperature": settings.llm_temperature,
                        "max_tokens": settings.llm_max_output_tokens,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                    timeout=settings.llm_timeout,
                )
                response.raise_for_status()

                body = response.json()

                choices = body.get("choices")
                if not choices:
                    logger.error(
                        "LLM 返回空 choices，attempt=%s raw body=%s",
                        attempt,
                        body,
                    )
                    raise ValueError("LLM_EMPTY_RESPONSE")

                try:
                    raw_content = choices[0]["message"]["content"]
                except (KeyError, IndexError, TypeError) as exc:
                    logger.error(
                        "LLM 响应结构异常，attempt=%s raw body=%s",
                        attempt,
                        body,
                    )
                    raise ValueError("LLM 响应缺少 choices.message.content") from exc

                return self._normalize_content(raw_content)

            except httpx.TimeoutException as e:
                last_exception = ValueError(f"LLM 请求超时: {str(e)}")
            except httpx.HTTPStatusError as e:
                logger.error(
                    "LLM HTTP 状态异常，attempt=%s status=%s body=%s",
                    attempt,
                    e.response.status_code if e.response else None,
                    e.response.text if e.response else None,
                )
                last_exception = ValueError(f"LLM HTTP 错误: {str(e)}")
            except httpx.RequestError as e:
                last_exception = ValueError(f"LLM 请求错误: {str(e)}")
            except Exception as e:
                last_exception = ValueError(f"LLM 调用失败: {str(e)}")

            if attempt < max_retries:
                logger.warning(
                    "LLM 调用失败，准备重试 attempt=%s error=%s",
                    attempt,
                    last_exception,
                )
                sleep(retry_delay)

        raise last_exception if last_exception else ValueError("LLM 调用失败")

    def invoke_json(self, system_prompt: str, user_prompt: str) -> dict:
        """调用 LLM 并返回 JSON 格式结果。"""
        content = self._call_llm(system_prompt, user_prompt)
        return self._extract_json(content)

    def invoke(self, system_prompt: str, user_prompt: str) -> str:
        """调用 LLM 生成自然语言回答。"""
        return self._call_llm(system_prompt, user_prompt)


llm_client = LLMClient()