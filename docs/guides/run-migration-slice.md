# 迁移一个切片

旧平台（DataOps / DataWorks）的脚本不是整体搬过来，而是**一片一片迁**：
先端到端落地一片，旧平台其余产出作为冻结输入。相关材料在
[`migration/`](../migration/index.md)。

## 1. 先填盘点表

| 盘点 | 页面 |
| --- | --- |
| 业务库表 | [inventory/db_tables.md](../migration/inventory/db_tables.md) |
| DataOps 脚本 | [inventory/dataops.md](../migration/inventory/dataops.md) |
| DataWorks 节点 | [inventory/dataworks_nodes.md](../migration/inventory/dataworks_nodes.md) |

原来的 SQL 原样放在 `migration/sources/`（**不要顺手改写**），迁好的版本写到
`data-model/sqlmesh/models/`，保留原稿做对照。真实连接串只放
`data-platform/infra/.env`（用 `CONTEXTA_CRED_*` 命名），不进 `migration/`。

## 2. 选一个纵向切片

判据不是「哪段 SQL 最简单」，而是**哪条链路能独立验收**：

- 有明确的输入表与输出表；
- 输出能与旧平台产出对拍（`migration/baseline/`）；
- 不依赖还没迁的上游。

## 3. 落文件：直接写成 SQLMesh 模型

迁移作业的本质是按原平台逻辑开发新的脚本，**不需要单独建 `mig` 层**。
迁好的 SQL 直接放进 `data-model/sqlmesh/models/{bronze,silver,gold}/<name>.sql`，
由 SQLMesh 统一调度、校验与发布。

| 工件 | 位置 | 说明 |
| --- | --- | --- |
| 表定义 | `data-platform/lakehouse/raw_tables.py` / `parsed_tables.py` / `mirror_tables.py` | 只有新增 raw / EXTERNAL 表时才需要 |
| SQLMesh 模型 | `data-model/sqlmesh/models/<layer>/<name>.sql` | `kind` 按语义选 `FULL` / `INCREMENTAL_BY_UNIQUE_KEY` |
| 外部表声明 | `manifest.inputs` → 平台生成 `external_models.yaml` | 只读的 raw / EXTERNAL 表 |
| 契约与测试 | `contracts/data/*.schema.json`、`tests/contract/`、`data-model/tests/model/` | 新增契约或模型时补 |

如果某个旧脚本确实必须用 Spark 才能跑，走 SQLMesh 的 Spark gateway 或
`runtime/spark/job_runner.py`；输出表仍然遵守单写者约束，不要再新开一个独立数据层。

## 4. 本地跑

```bash
cd data-platform
python -m cli model check --repo ../data-model
cd infra
make plan          # 先看 plan，确认直接 / 间接修改
make transform     # apply 模型变更并重算
```

需要单独验证某条链路时，再跑对应的 `make verify-*`。

## 5. 验收：对拍是唯一硬证据

```bash
# Trino 里对比新旧输出（按行 / 按列，不只比 count(*)）
```

判据：新旧输出逐行一致。作业跑绿只证明「写进去了」，证明不了「写得对」。
把这组对比写进 `data-platform/verify/data/` 的脚本并在 Makefile 加目标，纳入回归。

## 6. 注意

- **同一套脚本按环境参数化**：不维护按环境复制的副本；靠连接 / 环境变量区分，
  各环境可并行运行（测试栈端口错开，见 `infra/.env.test.example`）。
- **不要再新增 `mig` 层**：不要再建 `lakehouse/mig_tables.py` 或 `sqlmesh/models/mig/`；
  迁移清洗逻辑直接放进 `bronze` / `silver` 的 SQLMesh 模型。
- **待建与边界**：CDN/CDC 通道、以及 `notes/ROADMAP` 里标注的其余迁移作业
  不在本期范围；按切片逐个落地。
