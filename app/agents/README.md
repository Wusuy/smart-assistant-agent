# agents 目录说明

本目录放置主 Agent 与各领域 SubAgent 的业务处理逻辑。

## 可做

- 主 Agent 决策与调度建议
- SubAgent 领域处理与结构化结果生成

## 不可做

- 直接输出最终用户响应（必须经 `app/reply/`）
- 直接进行真实工具写操作（必须经 `app/tools/`）
- SubAgent 之间自由互调

