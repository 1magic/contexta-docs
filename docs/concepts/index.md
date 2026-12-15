# 概念地图

这一节回答「为什么这样设计」。操作步骤在[操作指南](../guides/index.md)，
字段与命令在[参考](../reference/index.md)。

## 唯一一句分权原则

> **能被重算的放 PG，不能被重算的放 Iceberg。**

| | Iceberg（MinIO + Nessie） | PostgreSQL |
| --- | --- | --- |
| 放什么 | raw / bronze / silver / gold 的全部明细与聚合 | 检索索引、运行状态、发布指针、审计、治理策略 |
| 是不是真相 | 是 | 不是；索引可重建，状态可重放 |
| 谁写 | 仅 data-model | 仅 data-platform |

## 本章页面

| 页面 | 回答的问题 |
| --- | --- |
| [架构总览](architecture.md) | 两个仓怎么分工、跨仓靠什么耦合、有哪些运行组件 |
| [数据分层](data-layers.md) | raw / bronze / silver / gold 各存什么、谁加工、EXTERNAL 的代价 |
| [接入](ingestion.md) | 源注册表、四段式、水位提交、业务键幂等、锚点 |
| [变换](transforms.md) | SQLMesh 模型层、state 单写者、restate 与变更门禁 |
| [Spark 与执行引擎](spark-execution.md) | Spark 网关、独立作业、local/k8s 提交、兼容补丁 |
| [解析与证据](parsing-evidence.md) | 正文怎么进湖仓、切片、锚点为什么独立成表 |
| [检索](retrieval.md) | 词法 / 向量 / RRF、门槛与拒答 |
| [发布与回滚](release-rollback.md) | manifest 与指针、两个读者、三件套回滚、回收策略 |
| [评测与回归门](evaluation-gate.md) | 金标集、三态判分、dev / holdout、三种结局 |
| [可观测性](observability.md) | span、请求台账、回放、告警 |

## 怎么读

- 想理解**整体边界**：先看架构总览与数据分层。
- 想动手**改一版模型**：看变换，再走[模型开发教程](../getting-started/model-development.md)。
- 想排查**线上答错**：看可观测性 → 评测与回归门 → 发布与回滚。
- 每个取舍都有对应的 ADR 原文，见[决策记录](../decisions/index.md)。
