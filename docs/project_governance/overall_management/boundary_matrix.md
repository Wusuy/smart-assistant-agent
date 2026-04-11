# 主链与边界职责矩阵

## 1. 主链定义

项目唯一主链：

`API -> Main Agent -> SubAgent -> Reply Composer`

任何核心能力都不允许绕过该主链直接输出用户最终回复。

---

## 2. 目录职责矩阵

| 目录 | 允许职责 | 禁止职责 |
| --- | --- | --- |
| `app/api/` | 接口接入、请求校验、协议映射 | 写业务决策、写工具执行 |
| `app/orchestration/` | 主链编排、调用顺序控制 | 实现领域业务细节 |
| `app/agents/` | 主 Agent 决策、SubAgent 领域处理 | 直接跨 Agent 自由协商 |
| `app/capabilities/` | 可复用能力（检索、解析、规划等） | 直接返回最终用户回复 |
| `app/tools/` | 工具注册、路由、权限与执行 | 承担主链决策 |
| `app/state/` | 状态模型和状态管理 | 直接做业务执行 |
| `app/reply/` | 统一回复装配与收口 | 调度工具和跨域决策 |

---

## 3. 禁止绕过清单

- 禁止在 `app/api/` 直接调用任意 SubAgent 并返回最终话术。
- 禁止在 SubAgent 内直接拼装 `ChatResponse`。
- 禁止在 Agent 内部直接调用外部系统写操作（必须经 Tool Gateway）。
- 禁止在多个目录同时持有同类状态真源。

---

## 4. 依赖方向（起步期）

建议依赖方向：

1. `api -> orchestration`
2. `orchestration -> agents/reply/state`
3. `agents -> capabilities/tools/state`
4. `reply -> shared contracts`

禁止反向依赖（例如 `state -> api`、`tools -> orchestration`）。


