# 渐进迁移路线图

## 1. 文档目的

本文档用于回答一个实际问题：

**如何把 `smart-assistant-agent` 从当前骨架项目，逐步建设成目标架构中的旅游智能体系统。**

本路线图与 [target_architecture_blueprint.md](D:/work/software/project/smart-assistant-agent/docs/project_governance/overall_management/target_architecture_blueprint.md) 配套使用。

其中：

- 蓝图回答“最终要成为什么”
- 路线图回答“先做什么、后做什么、每阶段怎么判定完成”

本路线图明确反对：

- 一次性全量实现终局架构
- 为了抽象而抽象
- 没有真实回归就声称阶段完成

---

## 2. 总体实施原则

## 2.1 先主链，后增强

必须先保证主链清晰、可跑通，再逐步接入更复杂的能力。

优先级永远是：

1. 请求能进
2. 主 Agent 能判
3. SubAgent 能处理
4. 状态能承接
5. 回复能统一输出
6. 工具能真实执行

## 2.2 先最小闭环，后完整治理

治理、观测、回放、策略抽象都重要，但必须服从主链闭环。

新项目初期只做最小必要治理。

## 2.3 先真实能力，再补抽象

任何阶段都不允许只靠 mock 认为架构成立。

至少必须有一部分真实能力链路可用。

## 2.4 状态逐步扩展

状态模型不要求一开始完备。

先落最小的：

- `TaskState`
- `AgentDecision`
- `AgentResult`

后续再逐步补：

- `SessionState`
- `ConversationSummary`
- `ExecutionTrace`

## 2.5 不引入双主链

在新项目中，无论后续如何扩展，都不允许形成：

- 一个 graph 主链
- 一个 agent 主链

双重并行决策中心。

主链始终只能有一条：

`API -> Main Agent -> SubAgent -> Reply Composer`

---

## 3. 阶段划分总览

本项目建议分 5 个阶段推进：

1. Phase 0：项目骨架建立
2. Phase 1：最小可运行闭环
3. Phase 2：知识与查询双闭环
4. Phase 3：预约执行闭环
5. Phase 4：规划与复合任务闭环

其中：

- Phase 0 已经开始
- 后续阶段必须按门禁推进

---

## 4. Phase 0：项目骨架建立

## 4.1 阶段目标

建立新项目的独立仓库与基础目录结构，确保后续开发不受旧项目目录结构限制。

## 4.2 当前阶段范围

本阶段只解决：

- 仓库独立
- 目录清晰
- 最小运行入口
- Main Agent / SubAgent 基础骨架
- 治理文档起步

## 4.3 当前阶段交付物

应包括：

- 独立仓库目录
- FastAPI 入口
- `Main Agent`
- `Knowledge / Query / Booking / Planning` 4 个占位 SubAgent
- `Reply Composer`
- `TaskState` 基础模型
- 项目治理文档

## 4.4 完成判定

满足以下条件视为完成：

1. 项目目录结构符合目标蓝图方向
2. API 主链打通
3. 能完成简单请求分发
4. 有正式的治理文档基线

---

## 5. Phase 1：最小可运行闭环

## 5.1 阶段目标

建立一个真正可运行、可验证、可追踪的最小任务闭环。

这一阶段不追求功能多，而追求：

- 主链成立
- 状态最小可用
- 决策协议稳定
- 输出单点收口

## 5.2 必须完成的核心能力

### 1. Main Agent 最小决策能力

必须明确输出：

- `task_type`
- `task_stage`
- `agent_name`
- `needs_clarification`

### 2. Agent 协议最小闭环

必须稳定落地：

- `AgentRequest`
- `AgentDecision`
- `AgentResult`

### 3. TaskState 最小闭环

必须至少支持：

- 当前任务类型
- 当前任务阶段
- 已知槽位
- 最近结果

### 4. Reply Composer 单点出口

所有 API 响应都必须通过统一回复层。

### 5. 最小日志链路

至少要能追踪：

- 请求进入
- Main Agent 决策
- 调用了哪个 SubAgent
- 最终回复如何生成

## 5.3 本阶段不做

明确不做：

- 复杂多 Agent 串联
- 自由 agent-to-agent 通信
- 大而全状态模型
- 完整可观测平台
- 复杂规划约束

## 5.4 本阶段交付物

- Main Agent 最小决策实现
- 统一 Agent 协议
- TaskState 最小实现
- Reply Composer 实际接管输出
- 基本日志与 trace_id

## 5.5 门禁标准

必须同时满足：

1. 任意请求都走统一主链
2. 不存在绕过 Main Agent 的领域直调 API
3. Reply Composer 成为唯一最终输出出口
4. 至少有基础接口回归验证

## 5.6 Phase 1 收口清单（2026-04-12）

| 条目 | 当前状态 | 是否满足门禁 |
| --- | --- | --- |
| Main Agent 最小决策能力 | 已接入 LLM-first，输出 `agent_name/task_type/task_stage/needs_clarification` | 是 |
| 澄清短路 | `needs_clarification=true` 时主链直接返回，不下钻 SubAgent | 是 |
| Agent 协议字段 | `AgentRequest/AgentDecision/AgentResult` 已落地并用于主链 | 是 |
| Reply Composer 唯一出口 | API 最终响应统一经过 `ReplyComposer` | 是 |
| TaskState 生命周期 | 已通过 `TaskStateService -> RedisTaskStateStore` 接入主链读写 | 是 |
| trace_id 主链透传 | `ChatRuntime -> AgentRequest -> Runner -> AgentResult -> ChatResponse` | 是 |
| 最小日志链路 | 已记录 request/decision/routing/completion/reply 关键事件 | 是 |
| 门禁测试 | 已新增 `tests/test_phase1_gate.py` 覆盖主链门禁点 | 是 |

### 5.6.1 阶段结论

- 当前代码满足 Phase 1 门禁标准。
- Phase 1 可关闭，下一步进入 Phase 2（知识与查询双闭环）准备。

---

## 6. Phase 2：知识与查询双闭环

## 6.1 阶段目标

先把最稳、最基础的两类能力做成真实闭环：

- 知识问答
- 实时查询

这是最适合先打磨 Agent 架构的两个领域。

## 6.2 必须完成的核心能力

### 1. Knowledge Agent 真实闭环

必须具备：

- 接收主 Agent 请求
- 调用 Retrieval / Knowledge 能力
- 产生结构化知识结论
- 输出引用信息
- 由 Reply Composer 统一生成回复

### 2. Query Agent 真实闭环

必须具备：

- 接收主 Agent 请求
- 调用 Tool Gateway
- 处理只读查询工具
- 输出结构化查询结果

### 3. Tool Gateway 最小稳定版

至少支持：

- 工具注册
- 查询类工具调用
- 统一 ToolResult
- 错误标准化

### 4. LLM 边界初步固定

本阶段要明确：

- Main Agent 可调用 LLM 做任务理解
- Knowledge Agent 可调用 LLM 做规则解释
- Query Agent 只允许少量 LLM 辅助解释
- 工具事实不能由 LLM 决定

## 6.3 本阶段交付物

- Retrieval Service 基础版
- Query Tool Gateway 基础版
- Knowledge Agent 真实可用
- Query Agent 真实可用
- 统一 ToolResult 协议

## 6.4 门禁标准

必须满足：

1. 至少一个知识问答请求走完整真实链路
2. 至少一个查询请求走完整真实工具链路
3. 返回结果可区分“模型解释”和“工具事实”
4. Reply Composer 能统一封装两类结果
5. 不允许知识和查询模块直接输出最终响应

---

## 7. Phase 3：预约执行闭环

## 7.1 阶段目标

引入事务型能力，让系统具备从“理解任务”到“推进预约执行”的能力。

这是新项目第一次进入高风险场景，因此必须在前两阶段稳定后再做。

## 7.2 必须完成的核心能力

### 1. Booking Agent 真实任务推进

Booking Agent 必须支持：

- 收集缺失参数
- 识别当前是否能执行
- 执行前预检查
- 触发写类工具
- 统一处理执行结果

### 2. 写类 Tool Gateway 策略

必须支持：

- 写工具与读工具分层
- 显式执行权限
- 统一失败处理
- 缺失参数结构化返回

### 3. TaskState 增强

本阶段应增强：

- booking 相关 slot
- 当前执行阶段
- 最近执行结果
- 待确认项

### 4. 澄清机制正式落地

主 Agent 和 Booking Agent 之间必须形成稳定澄清机制：

- 主 Agent 可要求澄清
- Booking Agent 可返回缺失字段
- Reply Composer 能输出明确下一步提示

## 7.3 本阶段不做

不做：

- 大规模并发事务协同
- 多 SubAgent 自由链式调用
- 高级策略引擎

## 7.4 本阶段交付物

- Booking Agent 真正接入写类工具
- Precheck 流程
- Clarify 协议
- Booking 任务状态推进逻辑

## 7.5 门禁标准

必须满足：

1. Booking 请求能从理解走到执行准备
2. 写操作不能绕过 Tool Gateway
3. 缺失参数与失败原因必须结构化
4. 至少有一个真实 booking 类接口回归

---

## 8. Phase 4：规划与复合任务闭环

## 8.1 阶段目标

将系统从单点任务型助手升级为可以处理复合旅游任务的智能体系统。

这是新项目向“真正旅游助手”演进的关键阶段。

## 8.2 必须完成的核心能力

### 1. Planning Agent 真实闭环

必须具备：

- 偏好理解
- 约束收集
- 工具与 Planner 联动
- 结构化规划输出

### 2. 复合任务支持

Main Agent 必须开始支持：

- 一个请求串联多个 SubAgent
- 先知识，再查询，再规划
- 先查询，再决定是否进入预约推进

### 3. 状态模型增强

本阶段再逐步引入：

- `SessionState`
- `ConversationSummary`
- `ExecutionTrace`

这些对象只在真正需要时补充，不要求一开始全量完整。

### 4. 可观测增强

需要开始记录：

- Main Agent 决策轨迹
- SubAgent 调用序列
- Tool 调用轨迹
- 关键状态变化

## 8.3 本阶段交付物

- Planning Agent 真实约束规划链
- 复合任务调度能力
- ExecutionTrace 初版
- 更完整的日志与回放信息

## 8.4 门禁标准

必须满足：

1. 至少一个复合请求可串联多个 SubAgent
2. Main Agent 是唯一任务协调中心
3. 规划结果能明确区分“事实约束”和“生成建议”
4. 至少有基础 trace 能复盘请求过程

---

## 9. 暂不进入主路线的事项

以下事项重要，但不应过早进入主路线：

- 多 Agent 自由通信
- 全量长期记忆设计
- 复杂自治反思机制
- 高级 prompt 管理平台
- 全量治理平台
- 大而全插件系统

这些能力只有在主链稳定之后才值得评估。

---

## 10. 每阶段统一验收模板

每一阶段验收都至少回答以下问题：

### 1. 主链是否仍然唯一

- 是否所有请求仍通过 Main Agent 进入

### 2. 状态是否仍然统一

- 是否没有出现新的隐式状态真源

### 3. 输出是否仍然单点收口

- 是否所有最终回复仍经过 Reply Composer

### 4. 工具是否仍然受控

- 是否没有出现绕过 Tool Gateway 的真实执行

### 5. 是否有真实接口回归

- 是否至少有一条真实能力链路被验证

---

## 11. 当前建议的近期优先级

基于当前新项目状态，建议接下来优先做：

1. 强化 Main Agent 的 `AgentDecision`
2. 把 `TaskState` 接入主链
3. 落一个真实 `Knowledge Agent`
4. 落一个真实 `Query Agent`
5. 让 `Reply Composer` 开始接收更结构化结果

这 5 项完成后，新项目就会从“骨架”进入“最小真实闭环”阶段。

---

## 12. 一句话结论

本路线图的核心原则是：

**先建立唯一主链和最小真实闭环，再逐步扩展 Agent 能力，而不是一开始就追求完整终局架构。**
