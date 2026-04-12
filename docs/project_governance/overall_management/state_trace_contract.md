# 状态与追踪约定（v0）

## 1. 目标

在不引入重型状态系统的前提下，先明确最小状态真源与 trace 传播规则。

---

## 2. TaskState 最小真源

当前最小字段：

- `task_type`
- `task_stage`
- `slots`
- `recent_results`

### 2.1 责任边界

- 主链编排层负责在调用前后更新阶段相关信息。
- SubAgent 只更新本领域可解释字段，不覆盖无关字段。
- Reply 层只读取状态，不回写状态。
- Runtime / Runner / Agent 不直接访问 Redis，只能通过 TaskState Service 读写状态。

---

## 3. 状态读写原则

1. 先读后写：更新前必须读取当前状态快照。
2. 局部更新：优先使用 merge 更新，不做整对象覆盖。
3. 可回放：关键阶段变化应可通过 trace_id 回溯。

---

## 4. trace_id 传播规则

- `ChatRuntime` 生成 `trace_id` 并写入 `AgentRequest.trace_id`。
- `AgentGraphRunner` 全程使用 `request.trace_id` 记录主链事件日志。
- SubAgent 结果汇总为 `AgentResult` 时保留 `trace_id`。
- `ChatResponse.trace_id` 必须与主链请求的 `trace_id` 对齐。

---

## 5. 起步期最小审计字段（建议）

- `trace_id`
- `session_id`
- `selected_agent`
- `task_type`
- `task_stage`
- `event_time`

以上字段用于最小问题定位，不要求一次性引入完整观测平台。

## 6. Phase 1 最小实现说明

- `TaskState` 当前通过 `TaskStateService -> RedisTaskStateStore` 持久化。
- Redis key 由 `TASK_STATE_REDIS_KEY_PREFIX + session_id` 组成，并使用会话 TTL。
- 主链最小更新点：
  - Main 决策后更新 `task_type/task_stage`
  - SubAgent 完成后追加 `recent_results`


