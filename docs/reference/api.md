<!-- 自动生成，勿手改：由 scripts/ 从源文件同步 -->
> 来源：`contexta-data-platform/serve/api.py（OpenAPI）` @ `12b3ea9`。本页自动生成，请改源文件后重跑 `make sync`。

# API（Contexta API）

P1 骨架：检索 → 引用校验 → 生成。mock provider 默认开启。

本地起服务后可用 Swagger 交互：`make api` → <http://127.0.0.1:8000/docs>。

## `POST /copilot/chat`

**Copilot Chat**

最小会话：单轮。

`conversation_id` 由客户端给（没给就按幂等键生成一个稳定的），**不落库** ——
P1 没有会话表，也不该有：多轮上下文要的是消息序列 + 截断策略 + 引用累积，
那是一个独立的设计，塞进幂等表只会让两边都变形。

副作用 = 幂等表里那一行。同一 key 连发两次，落到表里的只有一行，
且第二次返回的响应里 `executed_at` 与第一次**逐字节相同** —— 那就是「没重跑」的证据。

请求体：`ChatRequest`（字段见本页末尾的 Schema）。

响应：

- `200` — Successful Response
- `422` — Validation Error

## `POST /feedback`

**Feedback**

对一个 trace 表态。**只处理差评** —— 好评不产生待办。

这不是偷懒。待办表的语义是「有人要动手」。一条好评要谁动手？没有人。
把它也写进去的后果是待办列表里混进一堆不需要动作的行，
而人看列表的习惯是「扫一眼、发现都是噪音、以后不看了」——
那比没有待办表更坏。

差评的 severity 直接给 3（最高）：规则捞的坏例有几百条，
人报的可能只有一条，而**人报的那条一定是最疼的**。

请求体：`FeedbackRequest`（字段见本页末尾的 Schema）。

响应：

- `200` — Successful Response
- `422` — Validation Error

## `GET /healthz`

**Healthz**

**不返回 500**。一个健康检查在依赖挂掉时返回 500，会让编排器以为容器死了，
然后重启一个本来好好的进程 —— 而真正的问题是它依赖的东西。

所以这里永远 200，把「哪一项不健康」写在 body 里。

响应：

- `200` — Successful Response

## `GET /metrics`

**Metrics Endpoint**

Prometheus 文本暴露：进程内指标 + 从 PG/Nessie 缓存的业务 gauge（ADR 0015）。

响应：

- `200` — Successful Response

## `GET /ops/summary`

**Ops Summary**

C8 要的三个新指标：延迟 P95 / 覆盖率 / 单次成本。

| 参数 | 位置 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- | --- |
| `origin` | query | 否 | string |  |
| `window` | query | 否 | string |  |

响应：

- `200` — Successful Response
- `422` — Validation Error

## `POST /queries`

**Submit Query**

提交一个只读 SQL 查询，返回 202 + Location。

| 参数 | 位置 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- | --- |
| `x-request-id` | header | 否 | string / null |  |

请求体：`QuerySubmit`（字段见本页末尾的 Schema）。

响应：

- `202` — Successful Response
- `422` — Validation Error

## `GET /queries/catalog/tables`

**List Tables**

列出 Iceberg catalog 中的表。

| 参数 | 位置 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- | --- |
| `schema` | query | 否 | string / null |  |

响应：

- `200` — Successful Response
- `422` — Validation Error

## `GET /queries/catalog/tables/{schema}/{table}`

**Get Table**

返回表字段和最多 10 条样例。

| 参数 | 位置 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- | --- |
| `schema` | path | 是 | string |  |
| `table` | path | 是 | string |  |

响应：

- `200` — Successful Response
- `422` — Validation Error

## `GET /queries/{query_id}`

**Get Query**

| 参数 | 位置 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- | --- |
| `query_id` | path | 是 | string |  |

响应：

- `200` — Successful Response
- `422` — Validation Error

## `DELETE /queries/{query_id}`

**Cancel Query**

取消查询。当前仅做标记，不真正中断 Trino 执行。

| 参数 | 位置 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- | --- |
| `query_id` | path | 是 | string |  |

响应：

- `200` — Successful Response
- `422` — Validation Error

## `GET /queries/{query_id}/results`

**Get Results**

| 参数 | 位置 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- | --- |
| `query_id` | path | 是 | string |  |

响应：

- `200` — Successful Response
- `422` — Validation Error

## `POST /rag/answer`

**Rag Answer**

五字段回答。拒答也是 200 —— 它不是错误，是一个**有理由的结果**。

用 4xx 表达拒答的后果：客户端要么把「没找到资料」当成 bug 报给用户，
要么在 catch 里把它和服务故障混在一起重试，而重试对拒答毫无用处。

| 参数 | 位置 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- | --- |
| `x-request-id` | header | 否 | string / null |  |

请求体：`AnswerRequest`（字段见本页末尾的 Schema）。

响应：

- `200` — Successful Response
- `422` — Validation Error

## `POST /rag/search`

**Rag Search**

返回候选。**带 resolved 提示但不做校验** —— 见 citations.py 的「承诺越重，校验越严」。

| 参数 | 位置 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- | --- |
| `x-request-id` | header | 否 | string / null |  |

请求体：`SearchRequest`（字段见本页末尾的 Schema）。

响应：

- `200` — Successful Response
- `422` — Validation Error

## `GET /release/current`

**Release Current**

看服务此刻认为自己在跑哪一版。

这个端点是「改指针即生效」的可观测面：回滚之后**调它一次**就能确认，
而不是去看进程启动时间或者翻日志。

响应：

- `200` — Successful Response

## `GET /replay/{trace_id}`

**Replay**

用 trace_id 复现当次检索。四种结论见 badcase.replay 的 docstring。

| 参数 | 位置 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- | --- |
| `trace_id` | path | 是 | string |  |

响应：

- `200` — Successful Response
- `422` — Validation Error

## `POST /tool/call`

**Tool Call**

只读工具调用。**带幂等键** —— 现在它只读，但接口形状要能撑住以后写的那一天。

先按读接口设计、以后再加 key 是行不通的：那意味着所有客户端都要改调用方式，
而改的原因（「现在有副作用了」）恰恰是最不该被忽略的那一次。

请求体：`ToolCallRequest`（字段见本页末尾的 Schema）。

响应：

- `200` — Successful Response
- `422` — Validation Error

## `GET /tools`

**List Tools**

响应：

- `200` — Successful Response

## Schema

### `AnswerRequest`

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `q` | string | 是 |  |
| `top_k` | integer | 否 |  |
| `retrieval_mode` | string / null | 否 |  |
| `provider` | string / null | 否 |  |

### `ChatRequest`

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `message` | string | 是 |  |
| `conversation_id` | string / null | 否 |  |
| `top_k` | integer | 否 |  |
| `retrieval_mode` | string / null | 否 |  |
| `idempotency_key` | string | 是 |  |

### `FeedbackRequest`

对一个已经答过的请求表态。

`trace_id` 必填 —— 这是整个回捞机制的入口。没有它，「这条答得不对」就只能变成
一句口头抱怨：既定位不到当次检索，也没法在改完之后验证「是不是真的好了」。

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `trace_id` | string | 是 |  |
| `helpful` | boolean | 是 |  |
| `note` | string | 否 |  |

### `HTTPValidationError`

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `detail` | array<ValidationError> | 否 |  |

### `QueryInfo`

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `query_id` | string | 是 |  |
| `status` | string | 是 |  |
| `sql` | string | 是 |  |
| `created_at` | string / null | 否 |  |
| `updated_at` | string / null | 否 |  |
| `started_at` | string / null | 否 |  |
| `finished_at` | string / null | 否 |  |
| `row_count` | integer / null | 否 |  |
| `result_size_bytes` | integer / null | 否 |  |
| `result_key` | string / null | 否 |  |
| `error_message` | string / null | 否 |  |
| `trace_id` | string / null | 否 |  |
| `user_id` | string / null | 否 |  |
| `timeout_seconds` | integer | 否 |  |
| `max_rows` | integer | 否 |  |

### `QueryResultResponse`

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `columns` | array<string> | 是 |  |
| `rows` | array<object> | 是 |  |
| `row_count` | integer | 是 |  |

### `QuerySubmit`

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `sql` | string | 是 |  |
| `timeout` | integer | 否 |  |
| `max_rows` | integer | 否 |  |

### `SearchRequest`

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `q` | string | 是 |  |
| `top_k` | integer | 否 |  |
| `retrieval_mode` | string / null | 否 |  |

### `ToolCallRequest`

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `tool` | string | 是 |  |
| `params` | object | 否 |  |
| `idempotency_key` | string | 是 |  |

### `ValidationError`

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `loc` | array<string / integer> | 是 |  |
| `msg` | string | 是 |  |
| `type` | string | 是 |  |
| `input` | — | 否 |  |
| `ctx` | object | 否 |  |

