"""本文件用于验证配置模型的最小可用性。

本文件的作用是确保配置字段已在 Settings 中声明，
并校验示例环境文件 `.env.example` 已建立，便于团队统一配置。
"""

from pathlib import Path

from app.common.config import Settings


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_env_example_exists():
    """验证项目根目录存在 `.env.example` 示例配置文件。"""
    assert (PROJECT_ROOT / ".env.example").exists(), "缺少示例配置文件 .env.example"


def test_settings_contains_runtime_fields():
    """验证运行期关键配置字段能够被 Settings 正常加载。"""
    settings = Settings()

    assert settings.llm_provider
    assert settings.llm_timeout > 0
    assert settings.ticket_api_timeout > 0
    assert settings.redis_url
    assert settings.assistant_session_ttl_seconds > 0
    assert settings.history_state_redis_key_prefix
    assert settings.assistant_history_max_messages > 0

