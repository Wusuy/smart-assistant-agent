"""测试 Main Agent 原生自处理能力。"""

import pytest

from app.agents.main_agent.service import main_agent_service
from app.agents.shared.models import AgentRequest, AgentDecision


def test_main_agent_greeting_handling():
    """测试 Main Agent 处理问候语。"""
    # 创建测试请求
    request = AgentRequest(
        trace_id="test-trace-id",
        session_id="test-session-id",
        user_id="test-user-id",
        user_message="你好",
    )
    
    # 创建决策，指定 agent_name 为 "main"
    decision = AgentDecision(
        agent_name="main",
        task_type="session_control",
        task_stage="completed"
    )
    
    # 调用 handle 方法
    result = main_agent_service.handle(request, decision)
    
    # 验证结果
    assert result.agent_name == "main"
    assert result.task_type == "session_control"
    assert result.reply_draft is not None
    assert isinstance(result.reply_draft, str)
    assert len(result.reply_draft) > 0


def test_main_agent_system_info_handling():
    """测试 Main Agent 处理系统信息查询。"""
    # 创建测试请求
    request = AgentRequest(
        trace_id="test-trace-id",
        session_id="test-session-id",
        user_id="test-user-id",
        user_message="你能做什么",
    )
    
    # 创建决策，指定 agent_name 为 "main"
    decision = AgentDecision(
        agent_name="main",
        task_type="session_control",
        task_stage="completed"
    )
    
    # 调用 handle 方法
    result = main_agent_service.handle(request, decision)
    
    # 验证结果
    assert result.agent_name == "main"
    assert result.task_type == "session_control"
    assert result.reply_draft is not None
    assert isinstance(result.reply_draft, str)
    assert len(result.reply_draft) > 0


def test_main_agent_farewell_handling():
    """测试 Main Agent 处理告别语。"""
    # 创建测试请求
    request = AgentRequest(
        trace_id="test-trace-id",
        session_id="test-session-id",
        user_id="test-user-id",
        user_message="再见",
    )
    
    # 创建决策，指定 agent_name 为 "main"
    decision = AgentDecision(
        agent_name="main",
        task_type="session_control",
        task_stage="completed"
    )
    
    # 调用 handle 方法
    result = main_agent_service.handle(request, decision)
    
    # 验证结果
    assert result.agent_name == "main"
    assert result.task_type == "session_control"
    assert result.reply_draft is not None
    assert isinstance(result.reply_draft, str)
    assert len(result.reply_draft) > 0