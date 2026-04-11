# 景区票务系统接口说明（供智能助手调用）
> 面向 Python 智能助手后端联动，按“可封装 tool schema”的粒度整理。
>

---

## 接口名称：查询景区开放时间（复用景区列表）
+ 是否已实现：已实现（通过景区列表接口返回 `openTime/closeTime`）
+ 请求方式：GET
+ 接口路径：`/api/scenic/list`
+ 接口功能说明：返回可用景区列表，包含开放/闭园时间字段，可直接用于行程规划时间窗判断。
+ 请求头要求：
    - `Content-Type: application/json`（可选）
    - 无需 `Authorization`
+ 请求参数（字段名、类型、是否必填、含义、示例）：
    - 无
+ 返回参数（字段名、类型、含义、示例）：
    - `code`（int）：业务码，成功通常 `200`
    - `message`（string）：通常 `success`
    - `data`（array）
        * `id`（long）：景区ID，示例 `1`
        * `scenicName`（string）：景区名，示例 `West Lake Scenic Area`
        * `address`（string）：地址
        * `openTime`（string）：开放时间，示例 `08:00`
        * `closeTime`（string）：闭园时间，示例 `18:00`
+ 成功返回示例 JSON：

```json
{
  "code": 200,
  "message": "success",
  "data": [
    {
      "id": 1,
      "scenicName": "West Lake Scenic Area",
      "address": "Hangzhou, Zhejiang",
      "openTime": "08:00",
      "closeTime": "18:00"
    }
  ]
}
```

+ 失败返回示例 JSON：

```json
{
  "code": 500,
  "message": "Internal server error",
  "data": null
}
```

+ 错误码说明：
    - `200` 成功
    - `500` 未捕获异常
+ 是否需要登录态/JWT：否
+ 是否有权限控制：无
+ 是否幂等：是（读操作）
+ 适合智能助手直接调用还是只适合后端内部使用：适合智能助手直接调用
+ 调用时需要注意的业务约束：
    - 仅返回 `status=1` 的景区（可用景区）
    - 当前是列表接口，没有单景区详情接口（可后续预留）

---

## 接口名称：查询门票库存/余票
+ 是否已实现：已实现（两种口径）
+ 请求方式：GET
+ 接口路径：
    1. Redis余票：`/api/stock/{ticketId}`（更接近抢票链路实时余量）
    2. 门票详情：`/api/ticket/{id}`（包含 `availableStock`，偏业务展示）
+ 接口功能说明：查询指定票种余票。智能助手建议优先用 Redis 口径做“可抢判断”。
+ 请求头要求：无需 `Authorization`
+ 请求参数（字段名、类型、是否必填、含义、示例）：
    - 路径参数 `ticketId` / `id`（long，必填）：门票ID，示例 `1`
+ 返回参数（字段名、类型、含义、示例）：
    - `/api/stock/{ticketId}`：
        * `data.ticketId`（long）
        * `data.stock`（long）：Redis库存
    - `/api/ticket/{id}`：
        * `data.id`、`data.scenicId`、`data.ticketName`、`data.ticketType`、`data.price`
        * `data.availableStock`（int）
        * `data.limitPerUser`、`data.saleStartTime`、`data.saleEndTime`、`data.visitDate`
+ 成功返回示例 JSON：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "ticketId": 1,
    "stock": 99
  }
}
```

+ 失败返回示例 JSON：

```json
{
  "code": 404,
  "message": "Stock not preloaded",
  "data": null
}
```

+ 错误码说明：
    - `200` 成功
    - `404` 票不存在或库存未预热（不同接口消息不同）
    - `500` 系统异常
+ 是否需要登录态/JWT：否
+ 是否有权限控制：无
+ 是否幂等：是（读操作）
+ 适合智能助手直接调用还是只适合后端内部使用：适合智能助手直接调用
+ 调用时需要注意的业务约束：
    - `/api/stock/{ticketId}` 依赖预热（`/api/stock/preload/all`）
    - 如需展示“可售时间窗/限购”应同时查询 `/api/ticket/{id}`

---

## 接口名称：查询订单状态
+ 是否已实现：已实现
+ 请求方式：GET
+ 接口路径：`/api/order/{orderNo}`
+ 接口功能说明：查询当前登录用户的订单详情与状态（含异步处理中场景提示）。
+ 请求头要求：
    - `Authorization: Bearer <JWT>`（必需）
+ 请求参数（字段名、类型、是否必填、含义、示例）：
    - 路径参数 `orderNo`（string，必填）：订单号，示例 `ORD202604021234560001`
+ 返回参数（字段名、类型、含义、示例）：
    - `data.orderNo`（string）
    - `data.ticketId`（long）
    - `data.quantity`（int）
    - `data.totalAmount`（number）
    - `data.status`（string）：如 `PENDING_PAYMENT/PAID/CLOSED/USED`
    - `data.payTime`（string|null）
    - `data.verifyTime`（string|null）
    - `data.createTime`（string）
+ 成功返回示例 JSON：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "orderNo": "ORD202604021234560001",
    "ticketId": 1,
    "quantity": 1,
    "totalAmount": 80.00,
    "status": "PENDING_PAYMENT",
    "payTime": null,
    "verifyTime": null,
    "createTime": "2026-04-02T12:34:56"
  }
}
```

+ 失败返回示例 JSON：

```json
{
  "code": 404,
  "message": "Order not found or still processing",
  "data": null
}
```

+ 错误码说明：
    - `401` 未登录/Token无效
    - `403` 非本人订单
    - `404` 订单不存在或异步尚未落库
    - `400` 业务校验失败
+ 是否需要登录态/JWT：是
+ 是否有权限控制：有（只能查本人订单）
+ 是否幂等：是（读操作）
+ 适合智能助手直接调用还是只适合后端内部使用：适合智能助手直接调用
+ 调用时需要注意的业务约束：
    - 下单后可能短时间查不到（异步建单延迟），建议助手侧做重试轮询（如 1-2 秒间隔，最多 N 次）

---

## 接口名称：创建预约订单
+ 是否已实现：已实现（异步受理语义）
+ 请求方式：POST
+ 接口路径：`/api/order/create`
+ 接口功能说明：先做 Redis+Lua 资格校验与预扣库存，成功后发送 Kafka，接口快速返回“处理中”。
+ 请求头要求：
    - `Authorization: Bearer <JWT>`（必需）
    - `Content-Type: application/json`
+ 请求参数（字段名、类型、是否必填、含义、示例）：
    - `ticketId`（long，必填）：门票ID，示例 `1`
    - `quantity`（int，必填）：购买数量，`>=1`，示例 `1`
+ 返回参数（字段名、类型、含义、示例）：
    - `data.orderNo`（string）
    - `data.ticketId`（long）
    - `data.quantity`（int）
    - `data.totalAmount`（number）
    - `data.status`（string）：当前返回 `PROCESSING`
    - `data.message`（string）：如 `Order accepted and processing`
    - `data.createTime`（string）
+ 成功返回示例 JSON：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "orderNo": "ORD202604021245009999",
    "ticketId": 1,
    "quantity": 1,
    "totalAmount": 80.00,
    "status": "PROCESSING",
    "message": "Order accepted and processing",
    "createTime": "2026-04-02T12:45:00"
  }
}
```

+ 失败返回示例 JSON：

```json
{
  "code": 400,
  "message": "Insufficient stock",
  "data": null
}
```

+ 错误码说明：
    - `401` 未登录/Token无效
    - `400` 常见业务错误：
        * `quantity must be greater than 0`
        * `Ticket not found`
        * `Ticket is not available`
        * `Ticket sale has not started`
        * `Ticket sale is closed`
        * `Purchase limit exceeded`
        * `Duplicate order not allowed`
        * `Insufficient stock`
        * `Stock not preloaded`
        * `Kafka send failed` / `Order request failed`
+ 是否需要登录态/JWT：是
+ 是否有权限控制：有（基于登录用户）
+ 是否幂等：严格意义非幂等（业务创建）
+ 适合智能助手直接调用还是只适合后端内部使用：适合智能助手直接调用（最核心）
+ 调用时需要注意的业务约束：
    - 返回 `PROCESSING` 不代表已落库完成
    - 必须结合 `GET /api/order/{orderNo}` 轮询确认最终状态
    - Redis库存需预热，否则会报 `Stock not preloaded`

---

## 接口名称：锁定门票（资格锁定）
+ 是否已实现：未实现/建议预留（独立显式接口）
+ 请求方式：建议 `POST`
+ 接口路径：建议预留 `/api/order/lock`（当前无此对外接口）
+ 接口功能说明：当前系统“锁票”能力已内嵌在 `/api/order/create` 的 Redis+Lua 预扣流程中，不单独暴露。
+ 请求头要求：建议需要 JWT
+ 请求参数（字段名、类型、是否必填、含义、示例）：
    - `ticketId`（long，必填）
    - `quantity`（int，必填）
    - `requestId`（string，可选，建议幂等）
+ 返回参数（字段名、类型、含义、示例）：
    - `lockId` / `requestId` / `expireAt` / `status`
+ 成功返回示例 JSON：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "requestId": "lock_xxx",
    "status": "LOCKED"
  }
}
```

+ 失败返回示例 JSON：

```json
{
  "code": 400,
  "message": "Insufficient stock",
  "data": null
}
```

+ 错误码说明：参考下单预扣错误语义
+ 是否需要登录态/JWT：建议是
+ 是否有权限控制：建议有
+ 是否幂等：建议按 `requestId` 设计幂等
+ 适合智能助手直接调用还是只适合后端内部使用：
    - 当前：只适合后端内部（隐式在 create）
    - 未来：可对智能助手开放
+ 调用时需要注意的业务约束：
    - 若不拆独立接口，智能助手应直接调用 `createOrder`，不要再额外做“锁票”。

---

## 接口名称：查询景点或景区基础信息
+ 是否已实现：
    - 景区基础信息：已实现（`/api/scenic/list`）
    - 景点级明细（POI单体详情）：未实现/建议预留
+ 请求方式：GET
+ 接口路径：
    - 已实现：`/api/scenic/list`
    - 建议预留：`/api/scenic/{id}`
+ 接口功能说明：当前可获取景区级基础字段（名称、地址、开闭园时间）。
+ 请求头要求：无需 `Authorization`
+ 请求参数（字段名、类型、是否必填、含义、示例）：
    - `/api/scenic/list` 无参数
+ 返回参数（字段名、类型、含义、示例）：
    - `id/scenicName/address/openTime/closeTime`
+ 成功返回示例 JSON：

```json
{
  "code": 200,
  "message": "success",
  "data": [
    {
      "id": 2,
      "scenicName": "Yellow Mountain Scenic Area",
      "address": "Huangshan, Anhui",
      "openTime": "07:30",
      "closeTime": "17:30"
    }
  ]
}
```

+ 失败返回示例 JSON：

```json
{
  "code": 500,
  "message": "Internal server error",
  "data": null
}
```

+ 错误码说明：`200/500` 为主
+ 是否需要登录态/JWT：否
+ 是否有权限控制：无
+ 是否幂等：是
+ 适合智能助手直接调用还是只适合后端内部使用：适合智能助手直接调用
+ 调用时需要注意的业务约束：
    - 仅返回可用景区（`status=1`）
    - 没有单景区详情接口时，助手侧需先拉全量后按 `id` 过滤

---

## 额外补充信息
### 1) 当前系统统一返回结构
统一为：`code` / `message` / `data`。

+ 成功通常：`code=200`, `message="success"`, `data=...`
+ 失败通常：`code=业务错误码`, `message=错误描述`, `data=null`

> 不是 `success` 布尔字段风格。
>

### 2) 查询库存时最小查询粒度
当前最小粒度是：**按 ticketId（票种ID）**。

+ 不是按时段。
+ 日期信息在门票详情有 `visitDate`，但库存查询接口本身不带时段切片。

### 3) 创建预约订单时最少必填参数
+ `ticketId`（long）
+ `quantity`（int, >=1）

### 4) 查询订单状态建议主键
建议使用：`orderNo`（业务主键，对外稳定，接口已按此设计）。

### 5) 哪些接口是“真实业务真值”
以下必须实时走接口，不应由知识库静态回答：

1. 余票/库存（`/api/stock/{ticketId}` 或 `/api/ticket/{id}`）
2. 订单最终状态（`/api/order/{orderNo}`）
3. 下单受理结果与失败原因（`/api/order/create`）
4. 可售时间窗口（`/api/ticket/{id}` 的 `saleStartTime/saleEndTime`）
5. 景区可用清单（`/api/scenic/list`，受状态过滤）

### 6) 若支持 function calling，优先接入接口
建议优先级：

1. `create_order` -> `POST /api/order/create`
2. `get_order_status` -> `GET /api/order/{orderNo}`
3. `get_ticket_stock` -> `GET /api/stock/{ticketId}`
4. `get_ticket_detail` -> `GET /api/ticket/{id}`
5. `list_scenic` -> `GET /api/scenic/list`
6. `list_ticket_by_scenic` -> `GET /api/ticket/list?scenicId=...`

