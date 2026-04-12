"""LLM 真实提供方 smoke test：验证 Main Agent 的真实 LLM 调用链。"""

from uuid import uuid4

import pytest

from app.agents.main_agent.service import main_agent_service
from app.agents.shared.models import AgentRequest


def test_llm_connection():
    """验证是否能成功连接到真实 LLM 提供方。"""
    request = AgentRequest(
        trace_id=str(uuid4()),
        session_id=f"test-{uuid4()}",
        user_id=f"test-user-{uuid4()}",
        user_message="帮我查一下西湖的开放时间"
    )
    
    try:
        decision = main_agent_service.decide(request)
        # 只要能返回决策，说明 LLM 连接成功
        assert decision is not None
        assert decision.agent_name is not None
    except Exception as e:
        pytest.fail(f"LLM 连接失败: {str(e)}")


def test_llm_structured_output():
    """验证 LLM 是否能返回合法的结构化输出。"""
    request = AgentRequest(
        trace_id=str(uuid4()),
        session_id=f"test-{uuid4()}",
        user_id=f"test-user-{uuid4()}",
        user_message="帮我查一下西湖的开放时间"
    )
    
    decision = main_agent_service.decide(request)
    
    # 验证决策字段完整性
    assert decision.agent_name is not None
    assert decision.task_type is not None
    assert decision.task_stage is not None
    assert decision.needs_clarification is not None
    assert decision.decision_source is not None


def test_main_agent_knowledge_routing():
    """测试知识类输入的路由。"""
    request = AgentRequest(
        trace_id=str(uuid4()),
        session_id=f"test-{uuid4()}",
        user_id=f"test-user-{uuid4()}",
        user_message="西湖景区的门票政策是什么"
    )
    
    decision = main_agent_service.decide(request)
    
    # 应该路由到 knowledge agent
    assert decision.agent_name in ["knowledge", "knowledge_agent"]
    assert decision.task_type == "knowledge_consultation"


def test_main_agent_query_routing():
    """测试查询类输入的路由。"""
    request = AgentRequest(
        trace_id=str(uuid4()),
        session_id=f"test-{uuid4()}",
        user_id=f"test-user-{uuid4()}",
        user_message="查一下明天西湖的门票库存"
    )
    
    decision = main_agent_service.decide(request)
    
    # 应该路由到 query agent
    assert decision.agent_name in ["query", "query_agent"]
    assert decision.task_type == "ticket_query"


def test_main_agent_planning_routing():
    """测试规划类输入的路由。"""
    request = AgentRequest(
        trace_id=str(uuid4()),
        session_id=f"test-{uuid4()}",
        user_id=f"test-user-{uuid4()}",
        user_message="帮我规划一下明天的西湖游玩路线"
    )
    
    decision = main_agent_service.decide(request)
    
    # 应该路由到 planning agent
    assert decision.agent_name in ["planning", "planning_agent"]
    assert decision.task_type == "trip_planning"


def test_clarification_branch():
    """测试澄清分支。"""
    request = AgentRequest(
        trace_id=str(uuid4()),
        session_id=f"test-{uuid4()}",
        user_id=f"test-user-{uuid4()}",
        user_message="帮我查库存"
    )
    
    decision = main_agent_service.decide(request)
    
    # 信息不足，应该需要澄清
    assert decision.needs_clarification is True
    assert decision.clarification_prompt is not None