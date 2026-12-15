# 迁移

`migration/` 不属于任何一个代码仓，放在工作区根，作为迁移参照物；迁移完成后可整体归档。本页与子页由 `scripts/sync.py` 从工作区同步。

## 盘点表

| 盘点表 | 页面 |
| --- | --- |
| `dataops` | [查看](inventory/dataops.md) |
| `dataworks_nodes` | [查看](inventory/dataworks_nodes.md) |
| `db_tables` | [查看](inventory/db_tables.md) |

## 迁移策略

- 分解为独立切片，先端到端落地一片，其余旧产出作为冻结输入。
- 不维护按环境复制的脚本；同一套变换按连接 / 环境参数化，在各环境分别运行。
- 目标变换引擎是 Spark；Spark SQL 保持 Spark SQL，只换存储与编排（Delta→Iceberg、平台调度→Dagster）。

原文：[migration/README.md](overview.md)
