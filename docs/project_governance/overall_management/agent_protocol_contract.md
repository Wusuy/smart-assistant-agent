# Agent 协议基线（v0）

## 1. 文档目的

定义起步阶段 Agent 协议最小字段，避免多模块并行开发时出现字段分叉。

---

## 2. AgentRequest（最小必需）

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `trace_id` | `str` | 是 | 请求链路追踪标识，由 Runtime 生成并透传 |
| `session_id` | `str` | 是 | 会话标识 |
| `user_id` | `str` | 是 | 用户标识 |
| `user_message` | `str` | 是 | 用户原始输入 |
| `auth_token` | `str | None` | 否 | 鉴权凭证 |
| `task_type` | `str | None` | 否 | 当前任务类型 |
| `task_stage` | `str | None` | 否 | 当前任务阶段 |
| `state` | `dict` | 是 | 最小状态快照 |

---

## 3. AgentDecision（最小必需）

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `agent_name` | `knowledge | query | booking | planning` | 是 | 目标 Agent 名称（白名单） |
| `task_type` | `str` | 是 | 目标任务类型 |
| `task_stage` | `str` | 是 | 目标任务阶段 |
| `needs_clarification` | `bool` | 是 | 是否需要先向用户澄清 |
| `clarification_prompt` | `str | None` | 是 | 澄清提示语（无需澄清时可为 `null`） |
| `decision_source` | `str` | 是 | 决策来源，当前固定为 `llm` |

### 3.1 下一步预留字段（先不强制）

---

## 4. AgentResult（最小必需）

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `trace_id` | `str \| None` | 否 | 当前结果对应的链路追踪标识 |
| `agent_name` | `str` | 是 | 处理 Agent 名称 |
| `task_type` | `str` | 是 | 当前任务类型 |
| `task_stage` | `str` | 是 | 当前任务阶段 |
| `reply_draft` | `str` | 是 | 领域草稿回复 |
| `facts` | `dict` | 是 | 结构化事实 |

---

## 5. 协议变更规则

1. 新增字段：允许向后兼容新增，默认给出可空值或默认值。
2. 删除字段：禁止直接删除，需先经历一个废弃周期。
3. 重命名字段：禁止直接改名，需保留旧字段并标记废弃。
4. 每次协议调整必须同步更新本文件与对应模型实现。
