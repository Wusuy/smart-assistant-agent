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

---

## 3. 状态读写原则

1. 先读后写：更新前必须读取当前状态快照。
2. 局部更新：优先使用 merge 更新，不做整对象覆盖。
3. 可回放：关键阶段变化应可通过 trace_id 回溯。

---

## 4. trace_id 传播规则

- `ChatRuntime` 生成 `trace_id`。
- 同一请求链路内，`trace_id` 应随日志与错误一路透传。
- 对外返回时必须包含 `trace_id`。

---

## 5. 起步期最小审计字段（建议）

- `trace_id`
- `session_id`
- `selected_agent`
- `task_type`
- `task_stage`
- `event_time`

以上字段用于最小问题定位，不要求一次性引入完整观测平台。


