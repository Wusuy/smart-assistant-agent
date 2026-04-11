# 起步期最小补充包

## 1. 文档目的

本文件定义项目在骨架阶段应补齐的最小治理与约定集合。

目标是：

- 保持主链唯一
- 固化模块边界
- 固化协议最小字段
- 约束状态真源
- 降低后续返工风险

本补充包只覆盖“约定与边界”，不要求立即实现复杂功能。

---

## 2. 范围与非范围

### 2.1 本次范围

- 主链与目录职责矩阵
- Agent 协议基线
- Chat API 契约基线
- 状态生命周期与 trace 约定
- 文档维护与变更触发规则

### 2.2 明确不做

- 复杂可观测平台
- 多 Agent 自由协商机制
- 大规模抽象层与插件系统
- 全量长期记忆

---

## 3. 交付清单

- `docs/project_governance/overall_management/boundary_matrix.md`
- `docs/project_governance/overall_management/agent_protocol_contract.md`
- `docs/project_governance/overall_management/chat_api_contract.md`
- `docs/project_governance/overall_management/state_trace_contract.md`

---

## 4. 起步阶段使用方式

1. 新增或修改任何主链模块前，先对照边界矩阵。
2. 新增 Agent 字段前，先更新协议文档，再改模型。
3. 新增状态字段前，先补生命周期说明。
4. 对外响应字段变化，必须先更新 API 契约文档。

---

## 5. 阶段完成判定（文档层）

满足以下条件视为补充包落地完成：

1. 主链和边界有明确书面约束。
2. Agent、API、State 三类契约均有最小版本。
3. 所有核心目录都有“可做/不可做”说明入口。
4. 后续开发可用这些文档直接做 PR 自检。
