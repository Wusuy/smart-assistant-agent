# 目标架构总纲

## 1. 文档定位

本文档定义 `smart-assistant-agent` 的正式目标架构。

它服务于两个目的：

1. 说明这个新项目最终应演进成什么系统
2. 约束实现路径，避免重新走回旧项目中“职责交叉、状态分散、边界模糊”的问题

这份文档是新项目的架构基线，不是一次性全量落地清单。

换句话说：

- 它描述的是目标形态
- 但必须兼顾渐进实施
- 不允许为了追求架构漂亮而牺牲实现稳定性

---

## 2. 项目最终定位

本项目最终定位为：

**一个以主 Agent 为任务中枢、以多个职责单一的领域 SubAgent 为协作单元、以统一状态和统一协议为基础的旅游服务智能体系统。**

它不是单纯的问答系统，也不是简单的流程分诊器，而是一个围绕“用户旅游任务”运转的智能助手。

该系统面向游客提供的核心能力包括：

- 景区规则咨询
- 静态知识问答
- 实时票务查询
- 预约与订单相关任务推进
- 多轮任务承接
- 个性化游玩规划
- 跨能力协同决策

---

## 3. 新项目要解决的根本问题

相对于旧项目，新项目必须从设计上解决以下问题：

### 1. 主链唯一

系统必须有明确唯一的主任务链，不允许出现多个并行主控逻辑。

### 2. 决策与执行分离

LLM 负责理解和决策辅助，工具和后端负责事实和执行。

### 3. 状态集中

所有多轮上下文、任务阶段、关键参数、最近结果都必须归入统一状态模型。

### 4. 输出统一

最终用户回复必须从统一出口产生，不允许多个模块分别生成最终话术。

### 5. 扩展可控

新增一个 Agent、一个 Tool、一个能力域时，不应该污染主链结构。

---

## 4. 设计原则

## 4.1 任务优先

系统围绕用户要完成的任务组织，而不是围绕固定 flow 名称组织。

例如：

- “我明天带老人去西湖，要不要预约，顺便帮我规划一下半天路线”

这类请求本质是一个复合任务，不是简单落到某个单独 flow 即可结束。

因此，新系统必须优先理解：

- 用户目标是什么
- 当前任务处于哪个阶段
- 下一步应该推进什么

而不是只做单轮类别判断。

## 4.2 主 Agent 单点协调

系统必须只有一个主 Agent 负责全局任务推进。

它负责：

- 任务理解
- 阶段判断
- 调度 SubAgent
- 决定澄清、推进或结束
- 汇总最终结果

不允许多个模块同时承担全局任务决策职责。

## 4.3 SubAgent 单一职责

每个 SubAgent 只处理一个领域，不承担全局协调责任。

SubAgent 的目标是：

- 处理领域任务
- 调用相应能力和工具
- 返回结构化结果

而不是接管全局对话。

## 4.4 结构化协议优先

模块之间应通过结构化对象协作，而不是自由文本协作。

统一协议的目的不是抽象过度，而是保证：

- 边界清晰
- 调试容易
- 回放可追踪
- 扩展可维护

## 4.5 工具执行受控

所有真实查询和事务执行都必须经过统一 Tool Gateway。

模型不直接控制：

- 工具权限
- 写操作放行
- 最终业务事实

## 4.6 回复单点收口

所有最终用户回复都必须经过统一 Reply Composer。

领域模块可以产出：

- reply draft
- facts
- suggestions
- references

但不能直接绕过系统生成最终响应。

## 4.7 渐进落地

新项目必须从最小闭环开始，不允许一开始就把所有终局抽象全部落地。

初期优先级必须是：

1. 主链跑通
2. 状态清晰
3. 协议最小可用
4. 单点出口建立

而不是一次性建全全部治理和抽象层。

---

## 5. 系统总体结构

目标系统分为 7 个核心层次：

1. API 接入层
2. 主 Agent 决策层
3. 领域 SubAgent 层
4. 能力服务层
5. 工具执行层
6. 状态管理层
7. 回复装配层

### 总体结构图

```mermaid
flowchart TD
    A["用户请求"] --> B["API Gateway"]
    B --> C["Main Agent"]
    C --> D1["Knowledge Agent"]
    C --> D2["Query Agent"]
    C --> D3["Booking Agent"]
    C --> D4["Planning Agent"]

    D1 --> E1["Retrieval / Knowledge Service"]
    D2 --> E2["Tool Gateway"]
    D3 --> E2
    D4 --> E3["Planner Service"]
    D4 --> E2

    C --> F["Shared Task State"]
    D1 --> F
    D2 --> F
    D3 --> F
    D4 --> F

    C --> G["Reply Composer"]
    G --> H["统一用户回复"]
```

---

## 6. 主 Agent 设计

## 6.1 主 Agent 的定位

主 Agent 是系统唯一的任务中枢。

它不是：

- 简单分类器
- 工具执行器
- 文案生成器

它是：

- 用户目标理解器
- 任务状态推进器
- SubAgent 协调器
- 风险和澄清控制器

## 6.2 主 Agent 的职责

主 Agent 负责：

1. 理解用户当前请求的真实目标
2. 判断任务类型
3. 判断任务阶段
4. 决定是否需要澄清
5. 决定调用哪个 SubAgent
6. 决定是否继续调用其他 SubAgent
7. 汇总结构化结果
8. 交由 Reply Composer 输出

## 6.3 主 Agent 是否调用 LLM

是。

主 Agent 是最适合调用 LLM 的核心层。

它调用 LLM 的职责是：

- 理解复杂用户目标
- 识别多轮语义承接
- 判断当前任务推进阶段
- 生成澄清问题
- 形成下一步决策建议

它不应该用 LLM 做：

- 直接执行工具
- 生成真实业务事实
- 决定写操作是否成功

## 6.4 主 Agent 输出

主 Agent 输出必须是结构化决策，而不是自由文本说明。

初期至少要输出：

- `task_type`
- `task_stage`
- `selected_agent`
- `needs_clarification`
- `clarification_prompt`

---

## 7. SubAgent 设计

## 7.1 总体原则

SubAgent 是领域处理单元，不是自由自治个体。

每个 SubAgent：

- 接收主 Agent 的结构化请求
- 在自己领域内完成处理
- 返回结构化结果
- 不与其他 SubAgent 自由交流

SubAgent 之间的协调全部由主 Agent 负责。

## 7.2 Knowledge Agent

职责：

- 回答景区规则、公告、须知、政策相关问题
- 给出引用依据
- 输出规则结论和约束信息

是否调用 LLM：

- 是

是否调用 Tool：

- 一般不调用写类工具
- 主要依赖检索与知识解释能力

输出重点：

- `facts`
- `references`
- `policy_constraints`

## 7.3 Query Agent

职责：

- 处理只读业务查询
- 查询库存、订单状态、票种、开放时间等
- 输出可验证查询结果

是否调用 LLM：

- 可以，但应克制

LLM 主要用于：

- 用户查询意图消歧
- 结果解释

事实真相来源：

- Tool Gateway

## 7.4 Booking Agent

职责：

- 推进预约、下单、改签、取消相关任务
- 收集缺失参数
- 触发预检查
- 在条件满足时调用写类工具

是否调用 LLM：

- 是

LLM 主要用于：

- 参数补全
- 澄清提问
- 预约流程推进

写操作是否由 LLM 决定：

- 否

写操作必须经：

- Tool Gateway
- 显式权限控制
- 显式执行阶段控制

## 7.5 Planning Agent

职责：

- 处理游玩建议和路线规划
- 融合开放时间、票务状态、用户偏好、景区特征等约束
- 生成结构化规划结果

是否调用 LLM：

- 是

LLM 主要用于：

- 理解用户偏好
- 判断规划风格
- 解释规划结果

真实约束是否由 LLM 决定：

- 否

真实约束应来源于：

- Planner Service
- Tool Gateway
- 明确上下文数据

---

## 8. Agent 间协作原则

## 8.1 不采用自由多 Agent 对话

本项目不采用多个 Agent 自由对话协商方案。

原因：

1. 旅游场景中真实约束多，事实必须可追踪
2. 自由文本协作会放大状态漂移
3. 调试和治理成本会显著增加

## 8.2 采用主 Agent 单点协调

采用如下协作模式：

```text
Main Agent -> SubAgent
SubAgent -> Main Agent
Main Agent -> Reply Composer
```

这意味着：

- SubAgent 不直接调用彼此
- SubAgent 不共享自由文本对话
- 所有跨领域协作都经过主 Agent 汇总决策

---

## 9. LLM 调用边界

## 9.1 应该调用 LLM 的地方

LLM 适合用于：

- 用户目标理解
- 多轮语义承接
- 任务阶段判断
- 复杂槽位补全
- 规则解释
- 偏好提取
- 结果归纳
- 澄清提问

## 9.2 不应该让 LLM 主导的地方

LLM 不应主导：

- 工具权限控制
- 外部系统执行
- 订单真实状态判定
- 库存真实结果判定
- 持久化状态真相
- 写操作最终放行

## 9.3 LLM 在本项目中的统一角色

在本项目中，LLM 的角色统一定义为：

**理解器、补全器、解释器、归纳器**

而不是：

**工具执行器、事实真相源、事务控制器**

---

## 10. 状态模型设计

## 10.1 状态模型目标

系统必须以统一状态模型支撑多轮任务推进。

但新项目不追求一开始就把所有状态抽象做满。

初期只要求最小闭环可用。

## 10.2 初期必须落地的核心状态对象

初期只强制落 3 个对象：

### 1. TaskState

记录：

- `task_type`
- `task_stage`
- `slots`
- `recent_results`

### 2. AgentDecision

记录：

- 主 Agent 决定调用谁
- 当前阶段是什么
- 是否需要澄清

### 3. AgentResult

记录：

- 当前 Agent 处理结果
- reply draft
- facts
- 建议动作

## 10.3 后续再逐步补充的状态对象

以下对象不是初期必需，但应预留演进空间：

- SessionState
- ConversationSummary
- ExecutionTrace
- UserPreferenceProfile

原则是：

- 先跑通主链
- 再逐步增强状态维度

---

## 11. 接口与协议原则

## 11.1 Agent 协议

所有 Agent 都应遵循统一请求和统一结果协议。

初期不追求超大而全，只要求字段足够支撑主链。

### AgentRequest 最小要求

- session_id
- user_id
- user_message
- auth_token
- task_type
- task_stage
- state

### AgentResult 最小要求

- agent_name
- task_type
- task_stage
- reply_draft
- facts

## 11.2 Tool 协议

所有 Tool 必须使用统一输入输出契约。

至少包括：

- tool_name
- input_payload
- read_or_write
- success
- code
- message
- data

## 11.3 Reply 协议

Reply Composer 必须接收结构化结果输入，而不是随意拼接字符串。

初期可只依赖：

- reply_draft
- task_type
- task_stage
- facts

---

## 12. 模块与目录结构

目标目录结构如下：

```text
app/
  api/
  agents/
    main_agent/
    knowledge_agent/
    query_agent/
    booking_agent/
    planning_agent/
    shared/
  orchestration/
    graph/
    runtime/
  capabilities/
    llm/
    retrieval/
    planner/
    parsers/
  tools/
    gateway/
    registry/
    implementations/
  state/
    task/
    session/
    history/
    trace/
  reply/
  integrations/
  common/
```

### 目录原则

- `agents/` 只放 Agent 逻辑
- `orchestration/` 只放主链编排
- `capabilities/` 只放可复用能力
- `tools/` 只放工具系统
- `state/` 只放状态模型与状态管理
- `reply/` 只放输出装配

---

## 13. 渐进实施原则

## 13.1 不一次性做成完整终局

新项目必须避免一开始就全量建设：

- 全部状态模型
- 全部治理能力
- 全部多 Agent 协同
- 全部抽象层

否则会重演“文档完整、实现沉重、主链不稳”的问题。

## 13.2 推荐实施顺序

### 阶段 1：最小可运行骨架

必须先完成：

- API 入口
- Main Agent
- 4 个基础 SubAgent 占位
- TaskState
- AgentDecision
- AgentResult
- Reply Composer

### 阶段 2：最小真实闭环

优先打通：

- 一个真实 Knowledge 闭环
- 一个真实 Query 闭环
- 主 Agent 决策链
- 统一回复出口

### 阶段 3：事务与规划接入

再逐步接入：

- Booking 写操作链
- Planning 约束链
- 更多状态对象

## 13.3 阶段门禁

每个阶段完成都必须满足：

1. 有真实接口回归
2. 有明确输入输出验证
3. 有最小日志与追踪信息
4. 不允许只依赖 mock 声称完成

---

## 14. 一句话定义

`smart-assistant-agent` 最终应成为：

**一个以主 Agent 统筹任务、以领域 SubAgent 协同处理、以受控工具和统一状态支撑真实旅游服务闭环的可扩展智能体系统。**

