# 变换

变换层由 SQLMesh 承载：模型是 `.sql` 文件，statement 决定怎么落表，
SQLMesh 自己维护版本与执行状态。

## 项目结构

模型仓是标准 SQLMesh 目录 `data-model/sqlmesh/`；运行用的 **Python 配置**（`config.py`）由平台合成，不在模型仓保存：

| 位置 | 作用 |
| --- | --- |
| `manifest.yaml` / `schemas/*.yaml` | 模型包契约（MPC v1）与输出声明；`ctx model check` 校验 |
| 平台运行时（`data-platform/runtime/sqlmesh`） | 合成 `config.py`（网关/state）与 `external_models.yaml`（从 catalog + manifest.inputs） |
| `sqlmesh/models/{bronze,silver,gold,mig}/*.sql` | 模型；**文件路径决定模型名** |
| `data-platform/contracts/data/*.schema.json` | 接入契约（与表清单配套） |

为什么用 Python 而不是 `config.yaml`：Spark gateway 的 `spark.jars` 需要从缓存路径 /
环境变量计算；YAML 无法展开 env，也不方便同时维护 trino / spark 两套连接。

## 模型的两种 kind（本项目用到的）

| kind | 语义 | 适用 | 例子 |
| --- | --- | --- | --- |
| `FULL` | 每次重算全量 | 结果集小、要求任何时刻重算一致 | `bronze.doc_asset`、`silver.doc_chunk` |
| `INCREMENTAL_BY_UNIQUE_KEY` | 按唯一键 upsert | 一实体一行当前态投影 | `silver.ticket_current` |

`INCREMENTAL_BY_UNIQUE_KEY` 的 restate 也是全表重建 —— 所以任何「已处理到哪儿」的
水位都不能存在模型自己的表里（重建时失效）；本项目这类模型都**读全量、写 upsert**，
用「全量」换幂等。什么时候才加窗口：等上游涨到「全量扫一次要几分钟」时，那是容量问题。

## EXTERNAL 表与 restate

`raw.*` 与 `bronze.doc_text` 是 EXTERNAL：SQLMesh 声明它、连血缘，但绝不重建它。
问题在于 **SQLMesh 看不见外部表的内容变化**，所以：

1. 改了 `.sql` 定义：`plan prod --auto-apply` 才会应用；
2. 外部表内容变了：必须显式 `--restate-model` 强制重算。

这两个动作**必须分两步**：带 `--restate-model` 的 plan **不做模型 diff**，
所以如果直接 restate，改过的 SQL 会静默沿用旧 snapshot，看起来跑了其实没生效。
这就是 `make transform` 依次跑两次 plan 的原因。

## 当前态投影的两个典型模型

- **`bronze.doc_asset`**：把 append-only 的 raw 收成「每个 `(source_id, asset_id)` 一行」，
  按 `ingested_at` 取最新（不是 `source_updated_at`：源侧时间会迟到、乱序，接入时间单调）。
  分区键必须带 `source_id` —— `asset_id` 是内容指纹，两个源放同一份文件会得到同一个
  `asset_id`，只按 asset_id 去重会跨源互相顶掉。
- **`silver.ticket_current`**：同一工单多事件收成当前态，由 `occurred_at` 最大的事件决定；
  主键是 `(source_id, tenant_id, ticket_id)` —— 跨租户、跨源都不合并。

## state 与单写者

SQLMesh 的 state（模型指纹、快照、已执行区间、audits 历史）在 **PG 的 `sqlmesh` 库**，
由专用角色独占：

- 把 `.state/` 移走也能认出最新版本（跨进程记得住）；
- 业务角色连不上 state 库，state 角色碰不到业务表；
- state 丢了等于失去增量水位，重跑会全量重算（能自愈但慢），所以它要进备份范围。

约束：**prod state 只允许单写者**。dev 与 prod 同一栈：未改动的版本与 prod 复用物理表，
SQLMesh 会拒绝 dev 对该版本 restate；改动后的 dev 版本生成独立物理表（P0 已通过）。
`ctx deploy` 有部署文件锁；ADR 0013 要求的 SQLMesh plan/run 前 Postgres advisory lock 仍待实现。

## 变更门禁

`sqlmesh plan` 对「有变更」也返回 0，所以命令跑通 ≠ 可以合。配套有三个检查：

| 检查 | 作用 |
| --- | --- |
| `plan_guard.py --static` | 不连服务，查声明层漂移（外部表列 ↔ 建表脚本、模型名 ↔ 路径、表引用可解析） |
| `sqlmesh lint` | 需要测试栈，在平台合成的运行时工程里跑（它会实例化网关） |
| `plan_guard.py --plan` | 校验 plan 输出；`(Breaking)` 默认拦，`--allow-breaking` 放行 |

本地与 CI 共用 `data-platform/verify/plan_guard.py`。完整开发流程见
[数据模型开发：从 0 到 1](../getting-started/model-development.md)。

## 延伸阅读

- 开发流程 ADR：[ADR 0013](https://github.com/1magic/contexta-data-platform/blob/main/docs/adr/0013-data-development-workflow.md)
- 外部表声明生成：[`runtime/sqlmesh/external_models.py`](https://github.com/1magic/contexta-data-platform/blob/main/runtime/sqlmesh/external_models.py)
- 分层语义：[数据分层](data-layers.md)
