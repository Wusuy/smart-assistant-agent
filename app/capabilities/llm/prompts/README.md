# Prompt 目录说明

本目录用于统一存放本项目的 Agent Prompt 文件。

本目录的作用是：

- 集中管理主 Agent 和各 SubAgent 的 Prompt
- 避免大段 Prompt 文本散落在业务代码中
- 方便后续 AI 助手统一维护和调整 Prompt

使用原则如下：

- Prompt 内容优先写在本目录文件中
- 业务代码只负责加载 Prompt 和组装上下文
- 每个 Prompt 文件都必须在开头说明用途、所属 Agent 和适用任务
