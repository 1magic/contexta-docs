# 数据模型开发：从 0 到 1

用一个完整案例走一遍：**需求分析 → 模型开发 → 测试 → 提交 → CI/CD → 发布生效**。

!!! note "这是一个教学案例"
    案例目标取自表清单里待建的第 6 张表（客服工单日指标）。
    下面新增的 `gold.support_kpi` **尚未提交到仓库**；照做会新增一张表，
    必须先走表清单（契约）流程。示例 SQL 用于讲解形态与判据，不是可直接复制的最终口径。

## 0. 需求分析

### 0.1 先把需求写成可验收的问题

| 问题 | 本案例的回答 |
| --- | --- |
| 谁用、用来做什么 | 客服主管看每天各租户 / 各来源的工单量走势 |
| 粒度（一行是什么） | 一个 `metric_date × source_id × tenant_id` |
| 指标 | `created_count` 新建数、`closed_count` 已关闭数、`open_count` 未关闭数 |
| 数据来源 | `silver.ticket_current`（已是一工单一行当前态，已处理迟到与重开） |
| 放在哪一层 | `gold`（聚合指标，可重算 → 放 Iceberg） |
| 命名 | `gold.support_kpi`（ADR 0001 D1：namespace 已表达层，表名不重复前缀） |
| 是否新增源 / 契约 | 否。只新增一个下游模型 |
| 验收标准 | 与手工 SQL 对账一致；重算幂等；空表不报错；不跨租户 / 跨源合并 |

### 0.2 先问口径，再写 SQL

需求分析阶段最容易返工的不是性能，是口径没说清。至少确认：

- **日期时区**：`metric_date` 按 UTC 还是本地时区？本示例按 `CAST(created_at AS DATE)`
  演示，生产口径必须先定死时区，否则同一份数据在不同会话里会归到不同日期。
- **空值怎么算**：`created_at IS NULL` 的工单不计入任何日期（显式 `WHERE`，不要静默落到某一天）。
- **open 的语义**：`silver.ticket_current.closed_at` 只在终态才非空；
  「已关闭」直接数 `closed_at IS NOT NULL`，不要再看事件类型。
- **主键维度**：`tenant_id` 与 `source_id` 必须进分组键 —— 跨租户串数、跨源合并都是事故。

### 0.3 改契约：表清单先签字

在写模型之前改 [`catalog/table-catalog.md`](https://github.com/1magic/contexta-data-platform/blob/main/catalog/table-catalog.md)：

1. 把第 6 行状态从「待建」改成「进行中」，补实际表名与列；
2. 如果改了表名、粒度或命名规则，**新增一篇 ADR**，不要改写旧 ADR；
3. 没改表清单的模型不该进主干 —— 表清单是契约，不是进度笔记。

## 1. 模型开发

### 1.1 项目结构

SQLMesh 项目在 `data-model/sqlmesh/`，用 Python 配置（`config.py`）而不是 YAML：

| 路径 | 作用 |
| --- | --- |
| `manifest.yaml` | 模型包契约（MPC v1）：输入 / 输出 / 引擎 / 测试声明 |
| `schemas/*.yaml` | 输出表列 / 主键 / 材料化声明（平台校验后建表） |

> `config.py` 与 `external_models.yaml` 由平台运行时生成（`data-platform/runtime/sqlmesh`），模型仓不保存。
| `sqlmesh/models/{bronze,silver,gold,mig}/` | 模型 SQL；**文件路径决定模型名** |
| `sqlmesh/models/.../*.sql` | `MODEL (...)` 声明 + 查询语句 |

硬性约定（`plan_guard --static` 会检查）：

- `MODEL (name ...)` 必须等于「目录 + 文件名」，例如 `models/gold/support_kpi.sql` → `gold.support_kpi`；
- SQL 里引用表用三段式 `iceberg.<schema>.<table>`；
- 引用的表必须解析到项目内模型或 `manifest.inputs` 里的外部表（平台从 catalog 生成声明），拼错表名会被拦。

### 1.2 写模型

新建 `data-model/sqlmesh/models/gold/support_kpi.sql`：

```sql
MODEL (
  name gold.support_kpi,
  kind FULL,
  description '客服工单日指标：按创建日期、来源、租户汇总新建 / 已关闭 / 未关闭工单数。',
  columns (
    metric_date DATE,
    source_id VARCHAR,
    tenant_id VARCHAR,
    created_count BIGINT,
    closed_count BIGINT,
    open_count BIGINT
  )
);

-- 口径：
--   metric_date 取 created_at 的日期（时区口径见需求分析）；
--   created_at 为 NULL 的工单不计；
--   已关闭 = closed_at 非空（silver.ticket_current 只在终态填这一列）。
-- 为什么用 FULL：这是当前态的聚合视图，全量重算几秒钟，
-- 换「任何时刻重算结果一致」比省那几秒更值（同 silver.doc_chunk 的取舍）。

SELECT
  CAST(created_at AS DATE)                        AS metric_date,
  source_id,
  tenant_id,
  COUNT(*)                                        AS created_count,
  COUNT(*) FILTER (WHERE closed_at IS NOT NULL)   AS closed_count,
  COUNT(*) FILTER (WHERE closed_at IS NULL)       AS open_count
FROM iceberg.silver.ticket_current
WHERE created_at IS NOT NULL
GROUP BY 1, 2, 3
```

关于 `kind` 的选择：

| kind | 适用 | 本项目的例子 |
| --- | --- | --- |
| `FULL` | 结果集小、要求任何时刻重算一致 | `silver.doc_chunk`、本案例 |
| `INCREMENTAL_BY_UNIQUE_KEY` | 需要 upsert 的当前态投影 | `silver.ticket_current` |

不要为了「看起来高级」选增量：`INCREMENTAL_BY_UNIQUE_KEY` 的 restate 也是全表重建，
把水位存在模型自己表里会在重建时失效。

如果新增的是**之前不存在的表**，还差三处（少一处就会「表存在但 0 行」且不报错）：

1. `lakehouse/{raw,parsed,mig}_tables.py` 建表定义；
2. 新外部表加进 `manifest.inputs`（平台从 catalog 生成声明，`plan_guard --static` 校验可解析）；
3. `contracts/data/<name>.schema.json` + `tests/contract/` 的 1 正 N 反契约测试。

### 1.3 先看计划，不要直接落库

```bash
cd data-platform/infra
make plan
```

`make plan` 等价于 `sqlmesh plan prod --no-prompts --skip-backfill`：只输出计划，不写数据。
**改任何 `.sql` 之前先跑它**，它会告诉你打算建 / 改哪些模型、影响哪些下游。

本地把模型落库：

```bash
make transform
```

它会跑两步：先 `plan prod --auto-apply` 应用模型定义变更，再强制 restate bronze
（新 gold 作为下游会被一并构建）。
如果只想应用模型定义、不重算 bronze，发布时用一次 `plan prod --auto-apply`（见第 5 节）。

## 2. 测试

按「越便宜越先跑」的顺序：

### 2.1 契约测试

```bash
cd data-platform/infra
make test
```

`make test` 等价于 `pytest data-platform/tests -q`（模型静态契约另跑 `pytest data-model/tests -q`），不连任何服务。新增契约时在
`data-platform/tests/contract/` 里保持 **1 正 N 反**，并且反例要断言「拦在哪个字段」——
只断言「失败了」的测试，字段被改松后照样绿。

### 2.2 声明层静态守卫

```bash
# 在工作区根执行
python data-platform/verify/plan_guard.py --static
```

不连服务，检查四件事：

1. `manifest.inputs` ↔ 平台 catalog 表定义；
2. `source → contract → raw 表 → contracts/data/*.schema.json` 引用一致；
3. `MODEL name` ↔ 文件路径；
4. SQL 里的 `iceberg.<schema>.<table>` 都能解析。

### 2.3 lint 与 plan 结果校验

栈起来之后：

```bash
cd data-model/sqlmesh
set -a; . ../../data-platform/infra/.env; set +a
export SQLMESH__GATEWAYS__TRINO__STATE_CONNECTION__PASSWORD="$SQLMESH_DB_PASSWORD"
../../.venv/bin/sqlmesh lint
```

`sqlmesh plan` 对「有变更」也返回 0，所以「命令跑通」不等于「可以合」。
本地可以保存 plan 输出再做校验：

```bash
cd data-model/sqlmesh
../../.venv/bin/sqlmesh plan prod --no-prompts --skip-backfill \
  > /tmp/sqlmesh-plan.txt 2>&1 || true
python ../../data-platform/verify/plan_guard.py --plan /tmp/sqlmesh-plan.txt
```

常用开关：

| 开关 | 用途 |
| --- | --- |
| `--expect-empty` | 要求计划必须为空（改完不该有变更时用） |
| `--allow-model NAME` | 只允许白名单里的模型被直接修改 |
| `--allow-breaking` | 放行 Breaking 变更（要写明理由） |

### 2.4 模型口径验收

给新模型写一条 verify 脚本（放在 `data-platform/verify/data/`，在 Makefile 加一个 `verify-*` 目标），
把它纳入回归。断言至少覆盖：

- **口径**：与手工对账 SQL 的结果逐行一致（不只看总数）；
- **幂等**：restate 前后结果一致；
- **边界**：空输入 / `created_at` 为 NULL 不报错、不产生幽灵行；
- **维度**：同号工单在不同租户 / 源下不被合并。

日常回归：

```bash
make verify-quick   # 服务层十几项，分钟级
make verify         # 全量 34 项（含慢账）
```

## 3. 提交

分支开发，一个变更只做一件事（表清单、模型、测试、verify 分开提交更容易回滚）。

需要进入提交的文件清单：

```text
data-model/sqlmesh/models/gold/support_kpi.sql     # 模型
data-platform/catalog/table-catalog.md                # 契约（先改）
data-model/tests/model/support_kpi.py                  # 新增口径验收
data-model/tests/... + data-platform/contracts/      # 仅新增契约/测试时
data-platform/infra/Makefile                          # 仅新增 verify 目标时
```

不要提交：`.env`、`.venv/`、`logs/`、`.state/`、`metastore_db/` 等本地运行态。

```bash
cd data-model
git status
git diff
git add sqlmesh/models/gold/support_kpi.sql docs/table-catalog.md verify/mXX_support_kpi.py
git commit -m "feat(model): 新增 gold.support_kpi 客服工单日指标"
```

提交信息本仓没有强制工具，常见写法是 `<type>: <中文摘要>`（`ci:` / `fix:` / `feat:`）或
直接一句讲清「改了什么、为什么」。把**口径与取舍**写进 commit message 或模型注释，
比只写「新增模型」有用得多。

## 4. CI/CD：PR 上会发生什么

PR 由 `data-model/.github/workflows/ci.yml`（调用平台 `model-check.yml`） 触发，两个 job：

### 4.1 `static`：便宜的声明层门禁（不连服务）

按顺序跑：

1. `python data-platform/verify/plan_guard.py --static`
2. `python -m pytest data-model/tests -q`
3. dev 禁止 restate 的守卫：检查 `make plan-dev` 不会向 SQLMesh 传 `--restate-model`
   （dev 与 prod 共享物理表；当前 Makefile 尚无 `plan-dev`，新增时该守卫会生效）

这一步先红的问题，不用等测试栈起来就能修。

### 4.2 `sqlmesh-bot`：真实测试栈上的 plan

1. 起错端口的测试栈（PG 5433 / Trino 8081 / Nessie 19121 / MinIO 9100）；
2. `lakehouse.* ensure` 建好 raw / parsed / mig 表（外部表必须真实存在，plan 才能解析）；
3. `sqlmesh lint`；
4. 官方 `sqlmesh github run-all`：在 **PR merge ref** 上生成计划、发 PR 注释；
5. **Plan guard（Breaking 阻断）**：重新跑只读 `plan prod`，交给 `plan_guard.py --plan`；
   计划里出现 `(Breaking)` 会直接失败。

放行 Breaking 的方式：给 PR 打 `allow-breaking` 标签，并在 PR 描述里写明原因。

!!! note "CI 不做什么"
    这个 workflow **不自动部署、不自动合并**。合并由人决定；
    合并后也不会自动写 prod（运行时变更由人工 prod plan 生效，见下一节）。

### 4.3 怎么读 PR 里的 plan

| 输出 | 含义 | 该看什么 |
| --- | --- | --- |
| `Directly Modified` | 你改的模型 | 名字对不对、列变化是不是预期 |
| `Indirectly Modified` | 下游被带动的模型 | 有没有意外影响别的表 |
| `(Breaking)` | 删列 / 改 gateway、dialect、start 等 | 必须确认并走 label，不能默认放行 |

## 5. 发布生效

### 5.1 当前的生产发布方式

按 ADR 0013（D3 / D5）：**发布单位是一次 prod plan，由人在部署机执行**。
生产凭据不进 CI；CI 只跑临时测试栈。合并后的步骤：

```bash
# 1) 还是先看计划
cd data-platform/infra
make plan

# 2) 人工执行一次 prod plan（加载 infra/.env）
cd ../../data-model/sqlmesh
set -a; . ../../data-platform/infra/.env; set +a
export SQLMESH__GATEWAYS__TRINO__STATE_CONNECTION__PASSWORD="$SQLMESH_DB_PASSWORD"
../../.venv/bin/sqlmesh plan prod --auto-apply --no-prompts

# 3) 确认结果
#    在 Trino UI / CLI 查 iceberg.gold.support_kpi
#    跑该模型的 verify 与 make verify-quick
```

也可以使用现成包装 `make transform`（它会应用模型定义变更并强制重算 bronze，
新 gold 作为下游一并构建）；只改 gold 且不想重算 bronze 时，用上面的直接命令。

!!! note "目标态尚未落库"
    ADR 0013 提到的 `data-platform/infra/WORKFLOW.md`、`CICD.md`、
    `make env-check`、`make deploy`，以及 P3 的 k8s Job + state 写锁，
    **截至本文尚未在仓库中实现**。当前以本节的人工流程为准；
    新增这些入口时，本页会同步更新。

### 5.2 验证生效

| 检查 | 位置 / 命令 |
| --- | --- |
| 表里有数据且口径对 | Trino：`SELECT * FROM iceberg.gold.support_kpi LIMIT 10` |
| 模型已注册、下游血缘对 | Dagster UI / `make dagster` |
| 回归没退化 | `make verify-quick`（或该模型的 verify） |
| state 正常 | PG `sqlmesh` 库由 SQLMesh 托管，**不要手改、不要写迁移**，只做备份 |

### 5.3 回滚分三层（别用错）

ADR 0013 D5 明确指出三层不是一回事：

| 层 | 做法 | 注意 |
| --- | --- | --- |
| **state** | `pg_dump -n state` 快照，恢复后重跑 plan 对齐 | P3 目标态 |
| **数据 ref** | Nessie tag / branch | 默认**不 reset 分支**：raw mirror 也在同一分支写 |
| **服务发布** | `make svc-rollback` / `release-switch` | 管的是 RAG manifest / 索引批次，不是模型本身 |

模型本身的回滚：撤销模型变更（revert PR）后重新执行一次 prod plan，
或用 SQLMesh 计划把表恢复。发布成功后按 ADR 0013 建议在 Nessie 打审计 tag
（`make tag NAME=prod-<ts>`，在 `data-platform/infra` 下执行）。

## 6. 一页检查清单

| 阶段 | 命令 / 动作 | 通过判据 |
| --- | --- | --- |
| 需求 | 写清粒度、口径、来源、验收 | 口径可被 SQL 断言的 |
| 契约 | 改 `table-catalog.md`（必要时新增 ADR） | 表清单与实际一致 |
| 开发 | 新建 `models/<layer>/<name>.sql` | `name` = 路径；三段式引用 |
| 预览 | `make plan` | 直接 / 间接修改列表符合预期 |
| 测试 | `make test`、`plan_guard --static`、`sqlmesh lint`、`plan_guard --plan` | 全绿；Breaking 有理由 |
| 口径 | 新 verify 脚本 + `make verify-quick` | 对账 / 幂等 / 边界 / 维度 |
| 提交 | 一个变更一个提交，不含 `.env` / `.state` | `git status` 干净 |
| CI | PR 上 `static` + `sqlmesh-bot` 全绿 | 无未解释的 Breaking |
| 发布 | 人工执行 `plan prod --auto-apply` | 表可查、回归绿 |
| 审计 | 需要时打 `prod-<ts>` tag | 能回看这一次发布 |

## 7. 常见坑

- **改了 SQL 不生效**：`raw` / `bronze.doc_text` 是 EXTERNAL 表，SQLMesh 看不见内容变化，
  必须显式 restate；带 `--restate-model` 的 plan 又不做模型 diff，所以先 `plan --auto-apply`
  再 restate（这就是 `make transform` 两步的原因）。
- **在 dev 上 restate**：dev 与 prod 共享物理表，restate 会改到 prod 的数据。
- **表清单没改就写模型**：契约漂移，之后每次数表都要考古。
- **只看 `plan` 退出码**：SQLMesh 对「有变更」也返回 0，必须看输出 / 用 `plan_guard --plan`。
- **把模型水位写进自己的表再 restate**：重建时失效（`silver.doc_object` 那次丢 34 行是前车之鉴）。
- **跨源 / 跨租户合并**：`source_id`、`tenant_id` 不进键就会静默串数。
