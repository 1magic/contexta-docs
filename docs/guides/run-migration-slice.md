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

## 3. 落文件：Spark 作业 + mig 表 + SQLMesh

本项目的迁移目标引擎是 **Spark**（Spark SQL 保持 Spark SQL，只换存储与编排：
Delta→Iceberg、平台调度→Dagster）。

| 工件 | 位置 | 说明 |
| --- | --- | --- |
| 表定义 | `data-platform/lakehouse/mig_tables.py` | Spark 清洗作业的出口；列与分区**逐项照抄** raw，便于对拍 |
| Spark 作业 | `data-model/spark/clean_<name>.py` | 纯 `run(sess, dry_run=False)`，只关心 SQL 与写表；session 由平台注入 |
| 提交层 | `data-platform/runtime/spark/`（`session.py` / `submit.py` / `job_runner.py`） | 本地 / k8s 两种提交方式，`CONTEXTA_SPARK_SUBMIT_MODE` 切换 |
| 外部表声明 | `manifest.inputs` → 平台生成 `external_models.yaml` | 声明 mig 表为 EXTERNAL，让 SQLMesh 接上下游 DAG |
| SQLMesh 模型 | `sqlmesh/models/mig/<name>.sql` | `gateway spark`、`dialect spark`、`kind FULL` |

为什么 mig 要单独一个 schema、不写进 bronze：bronze/silver 归 SQLMesh（Trino）管，
Spark 作业写进 bronze 就变成「同一张表两个写入者」。名字上把写入者分开，
谁写哪张表不用查文档。

## 4. 本地跑

```bash
cd data-platform/infra
make spark-setup                     # 下 Iceberg jar + hosts 覆盖（一次，幂等）
cd ..
set -a; . infra/.env; set +a         # Spark 作业需要 catalog/S3 变量
../.venv/bin/python -m runtime.spark.job_runner \
  --repo ../data-model --job spark.clean_doc_asset     # 换成你的作业模块名
```

也可以交给 Dagster 编排触发（asset 会调 `runtime.spark.submit`），或 k8s 模式：
`CONTEXTA_SPARK_SUBMIT_MODE=k8s` + `CONTEXTA_SPARK_IMAGE`。

## 5. 验收：对拍是唯一硬证据

```bash
# Trino 里对比新旧输出（按行 / 按列，不只比 count(*)）
```

判据：新旧输出逐行一致。作业跑绿只证明「写进去了」，证明不了「写得对」。
把这组对比写进 `data-platform/verify/data/` 的脚本并在 Makefile 加目标，纳入回归。

## 6. 注意

- **同一套脚本按环境参数化**：不维护按环境复制的副本；靠连接 / 环境变量区分，
  各环境可并行运行（测试栈端口错开，见 `infra/.env.test.example`）。
- **不要给 mig 表加 SQLMesh 的 kind**（两个引擎写同一张表是红线）。
- **待建与边界**：CDN/CDC 通道、以及 `notes/ROADMAP` 里标注的其余 mig 作业
  不在本期范围；按切片逐个落地。
