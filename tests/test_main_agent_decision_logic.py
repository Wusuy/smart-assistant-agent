"""综合测试 Main Agent 的决策和处理逻辑。"""

import pytest

from app.agents.main_agent.service import main_agent_service
from app.agents.shared.models import AgentRequest


def test_main_agent_decides_correctly_for_greeting():
    """测试 Main Agent 对问候语做出正确的决策。"""
    # 创建测试请求
    request = AgentRequest(
        trace_id="test-trace-id",
        session_id="test-session-id",
        user_id="test-user-id",
        user_message="你好",
    )
    
    # 获取决策
    decision = main_agent_service.decide(request)
    
    # 验证决策
    assert decision.agent_name == "main"  # 应该决定由自己处理
    assert decision.task_type is not None
    assert decision.task_stage is not None


def test_main_agent_decides_correctly_for_system_info():
    """测试 Main Agent 对系统信息查询做出正确的决策。"""
    # 创建测试请求
    request = AgentRequest(
        trace_id="test-trace-id",
        session_id="test-session-id",
        user_id="test-user-id",
        user_message="你能做什么",
    )
    
    # 获取决策
    decision = main_agent_service.decide(request)
    
    # 验证决策
    assert decision.agent_name == "main"  # 应该决定由自己处理
    assert decision.task_type is not None
    assert decision.task_stage is not None


def test_main_agent_decides_correctly_for_knowledge_query():
    """测试 Main Agent 对知识查询做出正确的决策（不应由自己处理）。"""
    # 创建测试请求
    request = AgentRequest(
        trace_id="test-trace-id",
        session_id="test-session-id",
        user_id="test-user-id",
        user_message="西湖门票政策",
    )
    
    # 获取决策
    decision = main_agent_service.decide(request)
    
    # 验证决策 - 应该路由到 knowledge agent，而不是自己处理
    assert decision.agent_name != "main"  # 不应该由自己处理
    assert decision.agent_name == "knowledge"  # 应该路由到知识代理
    assert decision.task_type is not None
    assert decision.task_stage is not None