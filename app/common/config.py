"""本文件用于集中定义项目运行时配置。

本文件的作用是通过 Pydantic Settings 统一加载 `.env` 与环境变量，
为 API、Agent、工具调用和状态存储提供单一配置入口。
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # 应用基础配置
    app_name: str = "smart-assistant-agent"
    app_env: str = "dev"

    # 大模型调用配置
    llm_provider: str = "openai_compatible"
    llm_api_key: str | None = None
    llm_base_url: str = ""
    llm_model: str = ""
    llm_timeout: int = 30
    llm_temperature: float = 0
    llm_max_output_tokens: int = 1000

    # 后端工具调用配置
    tool_mode: str = "mock"
    ticket_api_base_url: str = "http://127.0.0.1:8080"
    ticket_api_timeout: int = 10

    # 会话状态存储配置
    redis_url: str = "redis://127.0.0.1:6380/0"
    assistant_session_ttl_seconds: int = 1800
    task_state_redis_key_prefix: str = "assistant:task_state"
    history_state_redis_key_prefix: str = "assistant:history"
    assistant_history_max_messages: int = 6

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """返回全局复用的配置实例，避免重复加载环境变量。"""
    return Settings()


settings = get_settings()
