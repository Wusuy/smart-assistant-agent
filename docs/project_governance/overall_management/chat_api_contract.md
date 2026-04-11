# Chat API 契约基线（v0）

## 1. 接口信息

- 路径：`POST /api/assistant/chat`
- 说明：接收用户输入并走统一主链，返回统一回复结果。

---

## 2. 请求体（ChatRequest）

| 字段 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `session_id` | `str` | 是 | `min_length=1` |
| `user_id` | `str` | 是 | `min_length=1` |
| `message` | `str` | 是 | `min_length=1` |
| `auth_token` | `str | None` | 否 | 起步阶段可空 |

---

## 3. 响应体（ChatResponse）

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `session_id` | `str` | 会话标识 |
| `reply` | `str` | 统一回复文本 |
| `task_type` | `str` | 任务类型 |
| `task_stage` | `str` | 任务阶段 |
| `trace_id` | `str` | 请求追踪标识 |

---

## 4. 起步阶段错误语义（建议）

| code | 说明 |
| --- | --- |
| `INVALID_REQUEST` | 请求字段校验失败 |
| `UNAUTHORIZED` | 鉴权失败或凭证缺失 |
| `ROUTE_DECISION_ERROR` | 主 Agent 路由决策非法 |
| `SUBAGENT_EXECUTION_ERROR` | 子 Agent 执行异常 |
| `INTERNAL_ERROR` | 系统内部异常 |

---

## 5. 兼容策略

1. 响应新增字段允许，但不得删除现有字段。
2. 错误码可新增，不应复用旧码改变语义。
3. 重大协议变化应升级文档版本号（`v0 -> v1`）。


