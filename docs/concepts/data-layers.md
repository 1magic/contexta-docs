# 数据分层

分层按「谁加工过」分，不按「谁写入」分。跨层只读是消费上游产物；写别人的表才是越界。

## 四层各管什么

| 层 | 语义 | 写入者 | 典型模型 / 表 |
| --- | --- | --- | --- |
| **raw** | 接入的原始事实，append-only，同一对象可多行 | 接入作业（PyIceberg） | `raw.doc_asset`、`raw.record_event` |
| **bronze** | 只做两件事：收成「一实体一行」当前态、把类型固化；不做业务加工 | SQLMesh | `bronze.doc_asset`、`bronze.record_event` |
| **bronze.doc_text** | 对象字节解码后的归一化正文（一个内容版本一行） | 解析作业（Python） | 见[解析与证据](parsing-evidence.md) |
| **silver** | 业务口径、当前态投影、切片与锚点 | SQLMesh | `silver.record_current`、`silver.doc_object`、`silver.doc_chunk`、`silver.evidence_anchor` |
| **gold** | 面向看板的聚合指标 | SQLMesh | 表清单里大部分仍是待建 |

bronze 的「不做」是刻意的：改名、拼业务字段、算指标都留给 silver —— 那些改动频繁，
不该污染这一层。

## Iceberg vs PostgreSQL

| | Iceberg（MinIO + Nessie） | PostgreSQL |
| --- | --- | --- |
| 放什么 | raw / bronze / silver / gold 明细与聚合 | 检索索引、运行状态、发布指针、审计、治理策略 |
| 是不是真相 | **是** | 不是；索引可重建，状态可重放 |
| 谁写 | 仅 `data-model` | 仅 `data-platform` |
| 回滚 | 切 snapshot 或 Nessie branch / tag | 切 release_pointer + 重建索引 |

判据只有一句：**能被重算的放 PG，不能被重算的放 Iceberg。**
所以「加一张 PG 表」永远比「加一张 Iceberg 表」便宜 —— 也正因为便宜，
PG 侧最容易长出没人管的表，每加一张都要过表清单。

## 外部表（EXTERNAL）

`raw.*`、`bronze.doc_text` 由 Python 作业写，不由 SQLMesh 算。它们必须在
`manifest.inputs` 里声明、由平台从 catalog 生成 `external_models.yaml`，SQLMesh 才知道：

- 这张表真实存在，别去重建它；
- schema 变更能在 `plan` 阶段预览，血缘能连上。

代价要清醒：**SQLMesh 看不见 EXTERNAL 表的内容变化**，只看得见定义变化。
所以内容变了必须显式 restate —— 这就是 `make transform` / `make parse` 要分两步的原因
（先 `plan --auto-apply` 应用定义，再 `--restate-model` 强制重算）。

## 命名：namespace 已经表达层

ADR 0001 D1 定死：`raw.doc_asset`，不是 `raw.raw_doc_asset`；`silver.doc_chunk`，
不是 `silver.silver_document_chunk`。计划文档里的旧名与实际名的差异只在表清单 §四维护，
**只列有差异的**，否则又会变成第二份清单。

## 表清单是契约，不是进度笔记

[`docs/table-catalog.md`](https://github.com/1magic/contexta-data-platform/blob/main/catalog/table-catalog.md)
是签字文件：任何表的增删改名先改这里；改动它等于改契约，**按 ADR 流程走**。

计划里没有、但必须有的第 10 张表 `bronze.doc_text` 就是例子：原本没有任何一层存正文，
没有正文就没有切片、没有索引、没有答案；它落在 bronze 是因为「字节解成可读文本」
就是 bronze 的语义。

## 当前的诚实状态

表清单里并非所有规划表都已落地：gold 指标、治理策略表（`gov.pii_policy` / `gov.tenant_policy`）、
审计与 HITL（`ops.audit_event` / `ops.hitl_task`）、知识 section 仍在「待建」。
它们不阻塞现有链路，但上线前要按表清单逐项对齐。

## 延伸阅读

- 契约原文：[表清单](https://github.com/1magic/contexta-data-platform/blob/main/catalog/table-catalog.md)
- 命名与口径取舍：[ADR 0001](https://github.com/1magic/contexta-data-platform/blob/main/docs/adr/0001-table-catalog-and-naming.md)
- 证据锚点为什么独立成表：[ADR 0002](https://github.com/1magic/contexta-data-platform/blob/main/docs/adr/0002-evidence-anchor.md)
