# 2026-04-16 查询所有订单功能开发记录

## 任务目标
为Query Agent添加查询所有订单的功能，支持用户查看自己的订单列表。

## 修改文件
- `app/integrations/ticketing/client.py` - 添加查询所有订单的客户端方法
- `app/tools/schemas.py` - 添加查询所有订单的输入模型
- `app/tools/implementations/query_all_orders.py` - 新建查询所有订单的工具实现
- `app/tools/registry/__init__.py` - 注册新工具
- `app/capabilities/llm/prompts/query_agent_prompt.md` - 更新支持范围
- `app/agents/query_agent/specs.py` - 添加处理逻辑

## 核心变更说明

### 1. 票务客户端扩展
在 `TicketingClient` 中新增 `get_all_orders()` 方法：
- 调用 `/api/order/list` 接口获取用户所有订单
- 要求携带认证token
- 返回订单列表数据

### 2. 工具层实现
新建 `query_all_orders()` 工具函数：
- 验证用户认证状态
- 调用票务客户端获取订单列表
- 处理各种错误情况（认证失败、接口错误等）

### 3. Query Agent扩展
在 `specs.py` 中添加 `order_list_query_spec`：
- 参数构建：只需认证token
- 成功回复：预览前1-2个订单的详细信息
- 失败处理：根据错误类型设置不同的stage

### 4. Prompt更新
在 `query_agent_prompt.md` 中添加新的查询类型：
- 支持三个查询意图：`inventory_query`、`order_status_query`、`order_list_query`

## 命名规范调整

按照语义化命名原则，将所有相关命名从 `all_orders_query` 统一调整为 `order_list_query`：
- `_build_order_list_arguments`
- `_compose_order_list_reply`
- `_compose_order_list_success_result`
- `_compose_order_list_failure_result`
- `order_list_query_spec`
- `order_list_query` (query_kind)

## 功能特点

1. **认证要求**：用户必须登录才能查询订单列表
2. **智能回复**：
   - 无订单："您当前没有订单。"
   - 1个订单：显示该订单的详细信息
   - 2个订单：显示两个订单的详细信息
   - 多个订单：显示前2个订单的预览
3. **错误处理**：完善的错误处理机制
4. **用户友好**：清晰的提示信息和订单预览

## Stage优化

根据错误类型设置不同的task_stage：
- `AUTH_REQUIRED`、`ORDER_NO_REQUIRED`：使用 `clarifying` stage
- 其他错误：使用 `failed` stage

## 支持的用户查询
- "我的订单有哪些？"
- "查询我的所有订单"
- "显示我的订单列表"
- "我有多少个订单？"

## 测试验证
需要验证以下场景：
1. 未登录用户查询订单列表
2. 已登录用户无订单
3. 已登录用户有1个订单
4. 已登录用户有2个订单
5. 已登录用户有多个订单
6. 网络错误情况处理

## 业务价值
现在用户可以方便地查看自己的所有订单，提升用户体验，支持订单管理功能。订单预览功能让用户能快速了解最近的订单状态。

---

## 2026-04-16 后续优化：统一工具命名

### 任务目标
将工具注册和实现中的函数名从 `order_list_query` 统一改为 `query_all_orders`，保持命名一致性。

### 修改文件
- `app/tools/registry/__init__.py` - 工具注册表中的函数名和键名
- `app/tools/implementations/__init__.py` - 导入和导出列表
- `app/tools/implementations/query_all_orders.py` - 工具函数名

### 具体变更
1. **工具注册表** (`app/tools/registry/__init__.py`)：
   - 导入：`order_list_query` → `query_all_orders`
   - 注册键：`"order_list_query"` → `"query_all_orders"`

2. **实现模块导出** (`app/tools/implementations/__init__.py`)：
   - 导入：`from app.tools.implementations.query_all_orders import order_list_query` → `from app.tools.implementations.query_all_orders import query_all_orders`
   - 导出列表：`"order_list_query"` → `"query_all_orders"`

3. **工具实现** (`app/tools/implementations/query_all_orders.py`)：
   - 函数名：`def order_list_query()` → `def query_all_orders()`

### 变更原因
- 保持工具函数命名的一致性
- 与文件名 `query_all_orders.py` 保持一致
- 提高代码可读性和维护性

### 测试验证
运行 `tests/test_query_agent_service.py`，所有测试通过，验证了修改的正确性。

### 注意事项
- `order_list_query` 作为 `query_kind` 的值保持不变（用于Query Agent意图识别）
- `order_list_query_spec` 作为spec的变量名保持不变
- 只修改了工具层的函数名，不影响Query Agent的逻辑

---

## 2026-04-16 修复：订单列表查询响应契约错位问题

### 任务背景
当前 Query 闭环已基本打通，但最终回复异常：
- 明明 `/api/order/list` 已返回 HTTP 200
- 最终仍进入 failure 分支
- reply 出现不符合"订单列表查询"语义的异常文案

### 核心原因定位
1. 票务客户端 `_get()` 将业务码 `code` 与 200 比较，导致后端返回 `code=1` 时被误判为失败
2. 当前客户端错误消息提取优先取 `message`，但后端使用 `msg` 字段，存在协议不一致风险

### 修改文件
- `app/integrations/ticketing/client.py` - 修复响应码判断和错误消息字段兼容，添加调试日志
- `tests/test_ticketing_integration_client.py` - 补齐最小回归测试
- `tests/test_query_all_orders_tool.py` - 新增 query_all_orders 工具测试
- `tests/test_query_agent_service.py` - 补齐 Query 闭环回归测试

### 具体变更

#### 1. 票务客户端修复 (`app/integrations/ticketing/client.py`)

**添加日志模块**：
```python
import logging
logger = logging.getLogger(__name__)
```

**修复响应码判断**：
- 原逻辑：`if code != 200:`
- 新逻辑：`if code not in (1, 200):`
- 采用兼容方案，支持 `code=1`（当前后端协议）和 `code=200`（兼容性）

**修复错误消息字段兼容**：
- 原逻辑：`body.get("message")`
- 新逻辑：`body.get("msg") or body.get("message") or "票务接口调用失败"`
- 优先适配 `msg` 字段，其次兼容 `message` 字段

**添加调试日志**：
```python
logger.info(f"票务接口调用: path={path}, http_status={response.status_code}, body_code={code}")
```

#### 2. 票务客户端测试补齐 (`tests/test_ticketing_integration_client.py`)

新增测试用例：
- `test_code_1_treated_as_success` - 测试 code=1 时视为成功
- `test_code_200_still_success_for_compatibility` - 测试 code=200 时仍视为成功
- `test_business_error_code_raises_with_msg_field` - 测试业务失败码时正确提取 msg 字段
- `test_get_all_orders_success_with_empty_list` - 测试 get_all_orders 返回空列表
- `test_get_all_orders_requires_token` - 测试 get_all_orders 未登录异常
- `test_get_all_orders_with_orders_data` - 测试 get_all_orders 返回订单数据

#### 3. Query All Orders 工具测试 (`tests/test_query_all_orders_tool.py`)

新增测试文件，包含：
- `test_query_all_orders_tool_success_with_empty_orders` - 测试空订单列表成功场景
- `test_query_all_orders_tool_success_with_orders` - 测试有订单数据成功场景
- `test_query_all_orders_tool_auth_required` - 测试未登录异常场景
- `test_query_all_orders_tool_integration_error` - 测试集成错误处理
- `test_query_all_orders_tool_auth_error_from_integration` - 测试集成层 AUTH_REQUIRED 处理

#### 4. Query 闭环回归测试 (`tests/test_query_agent_service.py`)

新增测试用例：
- `test_service_order_list_query_with_empty_orders` - 测试订单为空时返回正确回复
- `test_service_order_list_query_with_orders` - 测试有订单时返回正确回复

### 测试验证

运行所有相关测试：
- `tests/test_ticketing_integration_client.py` - 12 passed
- `tests/test_query_all_orders_tool.py` - 5 passed
- `tests/test_query_agent_service.py` - 7 passed

所有测试通过，验证了修复的正确性。

### 验收标准

#### 验收1：真实接口手测通过
期望结果：
- HTTP 200
- reply 不再是 "Order not found or still processing"
- 当订单为空时，reply 应为"您当前没有订单。"
- 当订单非空时，reply 应为订单数 + 最近订单摘要
- task_stage 应为 completed，而不是 failed

#### 验收2：单测通过
- 新增测试全部通过
- 旧有 Query 相关测试不回归失败

#### 验收3：日志可读
- integration 层能看出 path / HTTP 状态 / body.code
- 不泄露 token

### 边界要求
- 未改动 QueryAgentService、QuerySpec 的整体设计
- 未新增复杂抽象层，保持最小修复
- 未修改工具注册结构和前端接口格式

### 后续建议
1. 与后端团队确认统一响应契约（code=1 vs code=200，msg vs message）
2. 如有条件，建议后端统一为 code=200 + message 字段
3. 考虑在接口文档中明确 `/api/order/my` 接口规范

---

## 2026-04-16 接口路径调整：/api/order/list → /api/order/my

### 修改背景
根据后端接口规范，查询当前用户订单列表的接口路径从 `/api/order/list` 调整为 `/api/order/my`。

### 修改文件
- `app/integrations/ticketing/client.py` - 修改 `get_all_orders()` 方法中的接口路径
- `tests/test_ticketing_integration_client.py` - 同步更新测试用例中的接口路径

### 具体变更

#### 1. 票务客户端 (`app/integrations/ticketing/client.py`)

**修改前：**
```python
body = self._get("/api/order/list", headers=headers)
```

**修改后：**
```python
body = self._get("/api/order/my", headers=headers)
```

#### 2. 测试文件 (`tests/test_ticketing_integration_client.py`)

- `test_get_all_orders_success_with_empty_list` - 更新接口路径为 `/api/order/my`
- `test_get_all_orders_with_orders_data` - 更新接口路径为 `/api/order/my`

### 测试验证

运行 `tests/test_ticketing_integration_client.py`，所有 12 个测试通过，验证了修改的正确性。

### 影响范围
- 仅修改了接口调用路径，不影响业务逻辑
- 测试用例已同步更新
- 其他相关代码无需修改