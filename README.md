# smart-assistant-agent

本项目是下一代旅游助手 Agent 项目。

在开始继续开发前，应优先阅读以下文件：

- [统一执行规则](D:/work/software/project/smart-assistant-agent/project_ops/assistant_rules/00_mandatory_rules.md)
- [目标架构总纲](D:/work/software/project/smart-assistant-agent/docs/project_governance/overall_management/target_architecture_blueprint.md)
- [渐进迁移路线图](D:/work/software/project/smart-assistant-agent/docs/project_governance/phase_documents/migration_roadmap.md)
- [票务后端真实接口文档](D:/work/software/project/smart-assistant-agent/docs/integrations/ticketing/assistant_integration_api_spec.md)

本项目的重要约束包括：

- 所有核心业务文件必须在文件开头说明“本文件内容和作用”
- 注释统一使用中文
- 公开函数必须有中文注释
- 每次修改后必须同步更新工作日志
- 执行测试后必须同步更新测试记录
- Agent Prompt 必须按统一规则放置，不允许随意散落在代码中

## 本地配置说明

- 本地开发配置放在项目根目录 `.env`
- 示例模板请使用 `.env.example`，不要把真实密钥提交到仓库
- `TaskState` 最小持久化默认使用 Redis（`REDIS_URL` + `TASK_STATE_REDIS_KEY_PREFIX`）
- 最近历史消息默认使用 Redis 列表存储（`HISTORY_STATE_REDIS_KEY_PREFIX` + `ASSISTANT_HISTORY_MAX_MESSAGES`）

## 自用的一些命令
- 打包文件：```git archive HEAD -o /你想放的路径/文件名.zip```  "git archive HEAD -o my-project.zip"
- 启动项目：```uvicorn app.main:app --host 127.0.0.1 --port 8000 --access-log```
