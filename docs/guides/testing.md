# 测试与回归

一句话区分：**`test` 检查代码和契约是否自洽，不依赖运行环境；`verify` 检查系统
在真实服务栈上是否真的满足 DoD，并且会自造数据、跑反事实断言。**

## 对比

| 维度 | `make test` | `make verify` / `verify-*` |
| --- | --- | --- |
| 回答的问题 | 模块 / 契约在隔离下对不对 | 系统在真实依赖下是否成立 |
| 位置 | `data-model/tests/` | `data-platform/verify/data/`、`data-platform/verify/` |
| 依赖 | 无服务（pytest） | 栈已起（PG / MinIO / Nessie / Trino / API / Dagster） |
| 数据 | 固定 fixture | 自造数据（按 `source_id` / 时间戳隔离） |
| 典型内容 | 契约 1 正 N 反、凭据解析、连接器、Spark 兼容 | 四段式接入、幂等、锚点、跨引擎、回滚三件套 |
| 耗时 | 秒级 | quick 分钟级；全量含慢账，约 12 分钟 |
| CI | `model-ci.yml` 的 `static` job 跑 | PR CI **不跑**（需要整套栈） |
| 失败含义 | 单测 / 契约破坏 | DoD 条目没过，**或**连不上服务 |

`verify/plan_guard.py` 是第三种东西：本地与 CI 共用的**变更门禁**
（`--static` 查声明层漂移，`--plan` 拦 Breaking），不是常态回归。

## `make test`

```bash
cd data-platform/infra
make test
# 等价于 pytest data-platform/tests -q（模型静态契约另跑 pytest data-model/tests）
```

现有内容包括契约测试（`tests/contract/`）、凭据与连接器测试、Spark 提交与
SQLMesh 兼容测试。新增契约时保持 **1 正 N 反**，并且反例要断言「拦在哪个字段」——
只断言「失败了」的测试，在字段被改松后照样绿。

## `make verify` 两档

| 命令 | 范围 | 什么时候跑 |
| --- | --- | --- |
| `make verify-quick` | 服务层 18 项，分钟级 | 改完代码先敲 |
| `make verify` | 全量三十多项，含慢账 | 收工 / 夜间 |

两档不是「宽松版 / 严格版」：quick 少的项会在开始时报出名字，不假装全绿。
全量列表以 Makefile 的 `VERIFY_ALL` 为准。单项排查：

```bash
make verify-parse
make verify-index
make verify-rag
```

## 退出码

| 命令族 | 约定 |
| --- | --- |
| `make verify-*` | 0 全过 / 3 连不上湖仓或 PG / 4 有条目没过 |
| `ingest.run` | 0 正常 / 3 源不可达 / 4 注册表写错 / 5 写湖仓或 PG 失败 |
| `make gate` | 0 过 / 1 没过 / 2 配置坏 / 3 没法比 |
| `plan_guard.py` | 0 通过 / 2 用法或环境错 / 4 断言失败 / 5 plan 有错误标记 |

## 怎么新增一个 verify

1. 在 `data-platform/verify/data/`（或 `data-platform/verify/`）建 `mXX_<name>.py`；
2. 脚本开头用模块 docstring 写清「验什么、怎么自己造数据、退出码」；
3. **自造数据**：带时间戳 / 随机后缀，按测试 `source_id` 隔离，不依赖历史状态；
4. 断言要**可证伪**：不只验「成功路径」，还要构造反例（改坏一位、关掉门槛、
   人为炸掉某阶段），证明失败路径真的会失败；
5. 在 Makefile 加 `verify-<name>` 目标，并决定放进 `QUICK` 还是只进 `VERIFY_ALL`；
6. 跑一遍，确认退出码 0；再故意改坏一处，确认它会红。

好断言的标准：**它红了，能告诉你去改哪里**。一个永远为 true 的断言比没有更糟。

## 为什么 PR CI 不跑全量 verify

全量 verify 需要真实栈（PG / MinIO / Nessie / Trino），其中还有等 cron tick、
清空重建索引、灌 1 万条建 HNSW 这类慢账。PR 上的 `model-ci.yml` 只跑：

- `static`：`plan_guard --static` + `pytest` + dev restate 守卫；
- `sqlmesh-bot`：在测试栈上 lint / plan / Breaking 门。

完整回归由本地或夜间任务执行。
