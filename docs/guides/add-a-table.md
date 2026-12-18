# 加一张表

完整教学案例见[数据模型开发：从 0 到 1](../getting-started/model-development.md)。
本页是它的任务清单版，适合照着勾。

## 0. 先判定落点与命名

- **可重算 → PG，不可重算 → Iceberg**（判据见[数据分层](../concepts/data-layers.md)）。
- 命名按 [ADR 0001](https://github.com/1magic/contexta-data-platform/blob/main/docs/adr/0001-table-catalog-and-naming.md)：
  namespace 已表达层，表名不重复前缀（`gold.support_kpi`，不是 `gold.gold_support_kpi`）。
- 改表名 / 粒度 / 新增表：**先改表清单或新增 ADR**。

## 1. 改契约：表清单

编辑 `data-platform/catalog/table-catalog.md`：补实际表名、列、写入者、状态。
表清单是签字文件，改动等于改契约。

## 2. 新表需要补的三处

如果这张表之前不存在（不是纯下游模型）：

1. **建表定义**：`lakehouse/raw_tables.py`（或 `parsed_tables.py` / `mirror_tables.py`）；
2. **外部表声明**：新外部表加进 `manifest.inputs`（平台从 catalog 生成声明，`plan_guard --static` 会校验）；
3. **契约与测试**：`data-platform/contracts/data/<name>.schema.json` + `data-platform/tests/` 的 1 正 N 反。

## 3. 写模型

`data-model/sqlmesh/models/<layer>/<name>.sql`：

```sql
MODEL (
  name gold.support_kpi,
  kind FULL,
  description '一句话说清这张表回答什么。',
  columns (
    metric_date DATE,
    source_id VARCHAR,
    tenant_id VARCHAR,
    created_count BIGINT
  )
);

SELECT ...
FROM iceberg.silver.record_current
```

约定：

- `MODEL name` = 目录 + 文件名（`models/gold/support_kpi.sql` → `gold.support_kpi`）；
- 引用表用三段式 `iceberg.<schema>.<table>`；
- `FULL` vs `INCREMENTAL_BY_UNIQUE_KEY` 的选择见[变换](../concepts/transforms.md)；
- 不要在模型自己的表里存水位 —— restate 是全表重建，水位会失效；
- 当前态投影必须把 `source_id`、`tenant_id` 放进键，避免跨源 / 跨租户合并。

## 4. 本地验证

```bash
cd data-platform
python -m cli model check --repo ../data-model
python -m cli model compose --repo ../data-model --out .dagster/sqlmesh-project
cd infra
make plan              # 只出计划：看直接 / 间接修改是否符合预期
make transform         # 应用定义变更 + 重算 bronze（下游一并构建）
make test              # 平台侧契约测试（不连服务）
pytest ../data-model/tests -q   # 模型仓契约测试
python ../verify/plan_guard.py --static
```

口径验收按 ADR 0014 拆分：模型行为断言放模型仓 `data-model/tests/model/`（由 `ctx model test` 调用）；
平台侧 fixture / DoD 放 `data-platform/verify/data/`，在 Makefile 加 `verify-*` 目标，至少覆盖
对账 / 幂等 / 边界 / 维度；然后跑 `make verify-quick`。

## 5. 提交与 CI

- 一个变更一个提交；模型仓带模型 / schema / manifest / 模型测试，平台仓带表清单 / 平台测试；
- 模型仓 PR 调用平台 `model-check.yml`：`static`（`ctx model check` + `plan_guard --static` + pytest）与
  `plan`（测试栈上 lint + plan + Breaking 门）；
- 有 Breaking 变更要加 `allow-breaking` label 并写明理由。

## 6. 发布

按 ADR 0014 用 `ctx deploy` 发布模型包：

```bash
cd data-platform
python -m cli deploy test --repo ../data-model --model-ref main
python -m cli deploy prod --repo ../data-model --model-ref main --approved
```

详见[模型开发教程](../getting-started/model-development.md)的「发布方式」一节。

## 验收清单

- [ ] 表清单已更新（必要时新增 ADR）
- [ ] `make plan` 的 Directly / Indirectly Modified 符合预期
- [ ] `ctx model check`、`make test`、`pytest data-model/tests`、`plan_guard --static` 通过
- [ ] 合成工程 `sqlmesh lint` 与 `plan_guard --plan` 通过
- [ ] 有口径验收且通过
- [ ] PR 的 `model-check` `static` + `plan` 绿
- [ ] 发布后表可查、回归绿、`ops.model_deployment` 有记录
