<!-- 自动生成，勿手改：由 scripts/ 从源文件同步 -->
> 来源：`contexta-data-platform/contracts/data/*.schema.json` @ `12b3ea9`。本页自动生成，请改源文件后重跑 `make sync`。

# 契约（JSON Schema）

接入作业用这些 schema 做门禁：没过契约的对象不会进 raw，失败字段路径写进 `gov.contract_violation`。契约改动 = 改契约，按 ADR / 表清单流程走。

## `doc_asset`

原始文档资产契约。生产者=接入作业(data-model)，消费者=解析/切片/索引。八件套：版本 + 唯一ID + 溯源族 + 业务本体 + 对象完整性 + PII + owner + 时间戳。

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `schema_version` | string | 是 | 契约版本。破坏性变更升 major，消费者要能据此拒绝。 |
| `asset_id` | string | 是 | 资产唯一ID。由 content 指纹派生，同一份文件重复接入必须得到同一个 id。 |
| `source_id` | string | 是 | 溯源：来自哪个数据源。必须能在 registry/*.yaml 里找到同名条目。 |
| `ingest_batch_id` | string | 是 | 溯源：哪一批接入的（UTC）。出问题时要能按批回滚。 |
| `object` | object | 是 | 对象完整性三元组 + 路径。落 raw 前必须逐项校验，对不上不许入库。 |
| &nbsp;&nbsp;`object.uri` | string | 是 | s3://<bucket>/<source_id>/<ingest_date>/<sha256> |
| &nbsp;&nbsp;`object.sha256` | string | 是 | pattern: `^[0-9a-f]{64}$` |
| &nbsp;&nbsp;`object.size_bytes` | integer | 是 | 200MB 上限：超过说明这个源接错了对象（比如接了整包 zip）。 |
| &nbsp;&nbsp;`object.content_type` | string | 是 |  |
| `title` | string | 否 |  |
| `lang` | string | 否 | 决定用哪套分词：zh/zh_en 走二元组，en 走词干。 |
| `pii` | string | 是 | 必填且不许有默认值——漏标就按 high 处理，宁可错杀。 |
| `owner` | string | 是 | 团队标识（不是个人），出问题找得到人。 |
| `ingested_at` | string | 是 | 接入时间（UTC，带 Z）。事件时间不要用这个，用 source_updated_at。 |
| `source_updated_at` | string | 否 | 源侧的最后修改时间。缺了也能入库，但增量对账会退化。 |

## `record_event`

结构化记录事件契约（append-only 事件流）。生产者=接入作业(data-model)，消费者=bronze/记录事实表/KPI。八件套照旧，但业务本体是「事件」不是「文件」：幂等键必须是业务键 event_id，不是文件内容指纹 —— 同一事件被上游重新导出一次，字节会变、事件没变。

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `schema_version` | string | 是 | 契约版本。破坏性变更升 major，消费者要能据此拒绝。 |
| `event_id` | string | 是 | 事件唯一ID。由 (record_id, event_type, occurred_at) 派生 —— 是**事件身份**，不是文件字节的指纹。上游重新导出同一批事件（换缩进、加字段）时字节变了，event_id 必须不变，否则幂等失效、事件被算两遍。 |
| `source_id` | string | 是 | 溯源：来自哪个数据源。必须能在 sources/*.yaml 里找到同名条目。 |
| `ingest_batch_id` | string | 是 | 溯源：哪一批接入的（UTC）。出问题时要能按批回滚。 |
| `record_id` | string | 是 | 业务键：记录号。事件流里同一记录会有多行（created / updated / closed），这是正常的。 |
| `event_type` | string | 是 | 事件类型。白名单而不是自由文本：下游按它分流（事实表只吃 upsert 类事件），多一个新枚举值就要显式改契约。 |
| `tenant_id` | string | 是 | 租户。跨租户串数是最贵的一类事故，所以必填、且有格式约束。 |
| `priority` | string | 否 | 优先级。可以缺（有些事件类型本来就不带），但一旦给了就必须是这四个之一。 |
| `payload` | object | 否 | 事件自带的半结构化附加信息。刻意不做成「随便塞」：字段要显式扩，否则下游拿不到稳定口径。 |
| &nbsp;&nbsp;`payload.status` | string | 否 |  |
| &nbsp;&nbsp;`payload.assignee` | string | 否 | 处理人标识。个人姓名属于 PII，这里只放工号/账号。 |
| &nbsp;&nbsp;`payload.note` | string | 否 |  |
| `occurred_at` | string | 是 | 事件发生时间（UTC，带 Z）。**事件表按它分区** —— 迟到事件必须落进它本来属于的那一天，这样按天对账才对得上。 |
| `ingested_at` | string | 是 | 接入时间（UTC，带 Z）。迟到数据的证据：occurred_at 与它相差很大 = 上游补录。 |
| `pii` | string | 是 | 必填且不许有默认值 —— 漏标就按 high 处理。记录正文经常带客户信息，所以这条在这张表上比在文档表上更容易踩。 |
| `owner` | string | 是 | 团队标识（不是个人），出问题找得到人。 |

