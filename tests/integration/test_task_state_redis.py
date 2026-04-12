"""Redis 真实实例集成测试：验证 TaskState 在真实 Redis 环境下的读写与序列化。"""

import time
from uuid import uuid4

import pytest

from app.state.task.models import TaskState
from app.state.task.service import task_state_service


def test_redis_connection():
    """验证能否连接到真实 Redis 实例。"""
    # 尝试加载一个不存在的 session，测试连接是否成功
    session_id = f"test-{uuid4()}"
    try:
        result = task_state_service.load_task_state(session_id)
        # 能返回 TaskState 对象说明连接成功
        assert result is not None
    except Exception as e:
        pytest.fail(f"Redis 连接失败: {str(e)}")


def test_task_state_initialization():
    """验证新 session 初始化时是否能正常返回默认 TaskState。"""
    session_id = f"test-{uuid4()}"
    state = task_state_service.load_task_state(session_id)
    
    assert state is not None
    assert state.task_type == "knowledge_consultation"
    assert state.task_stage == "understanding"
    assert state.slots == {}
    assert state.recent_results == []


def test_task_state_save_and_load():
    """验证 TaskState 的保存与读取功能。"""
    session_id = f"test-{uuid4()}"
    
    # 初始化状态
    initial_state = task_state_service.load_task_state(session_id)
    assert initial_state is not None
    
    # 修改状态
    initial_state.task_type = "ticket_query"
    initial_state.task_stage = "querying"
    initial_state.slots = {"ticket_id": "12345"}
    initial_state.recent_results = [{"summary": "测试结果", "details": {}}]
    
    # 保存状态
    task_state_service.save_task_state(session_id, initial_state)
    
    # 重新加载状态
    loaded_state = task_state_service.load_task_state(session_id)
    
    # 验证加载的状态与保存的状态一致
    assert loaded_state is not None
    assert loaded_state.task_type == "ticket_query"
    assert loaded_state.task_stage == "querying"
    assert loaded_state.slots == {"ticket_id": "12345"}
    assert len(loaded_state.recent_results) == 1
    assert loaded_state.recent_results[0]["summary"] == "测试结果"


def test_recent_results_serialization():
    """验证 recent_results 列表字段的序列化/反序列化。"""
    session_id = f"test-{uuid4()}"
    
    # 初始化状态
    state = task_state_service.load_task_state(session_id)
    
    # 添加多个结果
    state.recent_results = [
        {"summary": "结果1", "details": {"key1": "value1"}},
        {"summary": "结果2", "details": {"key2": "value2"}},
        {"summary": "结果3", "details": {"key3": "value3"}}
    ]
    
    # 保存并重新加载
    task_state_service.save_task_state(session_id, state)
    loaded_state = task_state_service.load_task_state(session_id)
    
    # 验证列表完整性
    assert len(loaded_state.recent_results) == 3
    assert loaded_state.recent_results[0]["summary"] == "结果1"
    assert loaded_state.recent_results[1]["summary"] == "结果2"
    assert loaded_state.recent_results[2]["summary"] == "结果3"


def test_redis_key_format():
    """验证 Redis key 是否遵循正确的前缀规则。"""
    from app.common.config import settings
    from app.state.task.stores.redis_store import RedisTaskStateStore
    
    store = RedisTaskStateStore()
    session_id = "test-session"
    expected_key = f"{settings.task_state_redis_key_prefix}:{session_id}"
    actual_key = store._build_key(session_id)
    
    assert actual_key == expected_key


def test_ttl_behavior():
    """验证 Redis key 是否设置了正确的 TTL。"""
    from app.common.config import settings
    from app.state.task.stores.redis_store import RedisTaskStateStore
    
    session_id = f"test-{uuid4()}"
    store = RedisTaskStateStore()
    
    # 创建并保存状态
    state = TaskState()
    store.save(session_id, state)
    
    # 验证 TTL 设置
    client = store._get_redis_client()
    key = store._build_key(session_id)
    ttl = client.ttl(key)
    
    # TTL 应该在合理范围内（接近但不超过设置值）
    assert ttl > 0
    assert ttl <= settings.assistant_session_ttl_seconds