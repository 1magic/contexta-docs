# Spark 与执行引擎

本项目默认的变换引擎是 **SQLMesh + Trino**。Spark 仍然保留两条路径，但不再单独占一个数据层：

- **SQLMesh 的 Spark 网关**：给需要 Spark 执行的模型用（当前用于 P0 兼容性矩阵）；
- **平台提供的独立 Spark 作业运行器**（`data-platform/runtime/spark/`）：用于确实无法用 SQL 表达的批处理脚本。

## 执行归属

约束只有一条：**一张表只能有一个写入者**。

- `raw.*`、`bronze.doc_text`：由接入 / 解析作业写（PyIceberg），SQLMesh 只声明、只读（EXTERNAL）；
- `bronze` / `silver` / `gold`：由 SQLMesh 写，默认走 Trino 网关；少数模型可以显式声明 `gateway spark`。

以前单独存在的 `mig` 层已经拆除：迁移清洗脚本本质上是按原平台逻辑开发的新脚本，
直接作为 `bronze` / `silver` 的 SQLMesh 模型开发，不再另开 `mig` schema 或 Spark 作业目录。
因此也不存在 `mig.*` 表，不需要再区分「SQLMesh 写」和「Spark 写」两套数据层。

## SQLMesh Spark 网关

平台生成的 `config.py`（模板在 `data-platform/runtime/sqlmesh/config_template.py`）同时声明 `trino`（默认）与 `spark` 两个 gateway。
模型显式写 `gateway spark` / `dialect spark` 才走 Spark，其余仍走 Trino。
Spark 配置要点：

| 配置 | 作用 |
| --- | --- |
| `CONTEXTA_SPARK_MASTER` | `local[*]`（默认）或 `k8s://...` |
| `CONTEXTA_SPARK_JARS` | Iceberg runtime jar；宿主机与容器共用一份缓存 |
| `spark.sql.codegen.wholeStage=false` | Spark 3.5 在 GROUP BY 生成类加载阶段会 SIGSEGV，必须关 |
| `CONTEXTA_DERBY_HOME` | 内嵌 Derby 的可写目录（容器只读 mount 会让 Spark 挂起） |
| k8s 分支 | `CONTEXTA_SPARK_IMAGE`、service account、dynamicAllocation min/max/initial |

`CONTEXTA_SPARK_MASTER` 以 `k8s://` 开头时才启用 k8s 配置，缺少镜像会直接报错。

## 独立 Spark 作业与提交层

独立作业只关心「有一个 SparkSession、SQL、写表」，由平台注入 session：

```bash
python -m runtime.spark.job_runner \
  --repo ../data-model --job spark.<job> \
  --json-out /tmp/x.json
```

为什么编排层读 `--json-out` 而不是 stdout：Spark 会往 stdout 刷带 `\r` 的进度条，
从几百行里扒最后一行不可靠。

提交层 `runtime/spark/submit.py` 支持两种模式：

| `CONTEXTA_SPARK_SUBMIT_MODE` | 行为 |
| --- | --- |
| `local`（默认） | 起本地 JVM 运行作业模块 |
| `k8s` | `spark-submit --master k8s://... --deploy-mode client`，executor 弹性伸缩 |

k8s 先做 **client 模式**：driver 在调用方（Dagster 容器 / 本机），
`--json-out` 仍写本地，编排层不用改；executor 是 k8s pod，按 dynamicAllocation 伸缩。
代价是 driver 不独立成 pod；要 driver 隔离需 cluster 模式 / Spark Operator，
并改为把结果写 S3。

为什么不在编排进程里常驻一个 SparkSession：k8s 弹性调度要求任务能独立提交、
独立结束。独立作业既能本地跑，也能变成 `spark-submit` / SparkApplication。

> 注意：当前 `data-model/spark/` 下没有作业。迁移清洗逻辑已经直接写进 SQLMesh 模型；
> 只有确实需要独立 Spark 批处理时才使用这条运行器，并且输出表必须遵守「单写者」约束。

## SQLMesh 0.236 的 Spark/Iceberg 兼容补丁

SQLMesh 0.236 的 `SparkEngineAdapter._get_data_objects` 用
`SHOW TABLE EXTENDED` 查表；Iceberg v2 表上 Spark 拒绝该命令，异常被
`except Exception: return []` 吞掉 → 上层认为表不存在 → 走
`CREATE TABLE IF NOT EXISTS ... AS SELECT` → **plan 成功、0 行**。

补丁只替换 `_get_data_objects` 一个方法，入口：

- CLI：`data-platform/runtime/sqlmesh/sqlmesh_patched.py`
- CI bot：`data-platform/runtime/sqlmesh/sqlmesh_cicd_patched.py`
- 补丁本体：`data-platform/runtime/sqlmesh/sqlmesh_spark_compat.py`

不修改 `.venv`、不 fork SQLMesh。**自动失效**：`apply()` 先做特征检测，
上游改掉那段实现后返回 `False` 并打印 `compat patch skipped`。
这是临时兼容层，不是长期方案；升级 SQLMesh 时按
[SPARK_COMPAT.md](https://github.com/1magic/contexta-data-platform/blob/main/runtime/sqlmesh/SPARK_COMPAT.md)
的清单删除。

## 验收

- **P0 矩阵**（本地）：

  ```bash
  cd data-model
  .venv/bin/python data-platform/runtime/sqlmesh/p0/run_p0.py --master local
  ```

  先用未打补丁入口复现 `FULL` 0 行，再用补丁入口断言两张表都是 3 行。
- **对拍**：迁移切片的新输出与旧平台产出逐行比较 —— 这是迁移正确性的硬证据。
  跑绿只证明「写进去了」，证明不了「写得对」。
- k8s 列（`--master k8s`）要等集群可用后再验；当前只在本地 `local[*]` 验证过。

## 延伸阅读

- 迁移切片怎么做：[迁移一个切片](../guides/run-migration-slice.md)
- 变换层与 restate：[变换](transforms.md)
- 开发流程 ADR：[ADR 0013](https://github.com/1magic/contexta-data-platform/blob/main/docs/adr/0013-data-development-workflow.md)
