# 测试与回归

一句话区分：**`test` 检查代码和契约是否自洽，不依赖运行环境；`verify` 检查系统
在真实服务栈上是否真的满足 DoD，并且会自造数据、跑反事实断言。**

## 对比

| 维度 | `make test` | `make verify` / `verify-*` |
| --- | --- | --- |
| 回答的问题 | 模块 / 契约在隔离下对不对 | 系统在真实依赖下是否成立 |
| 位置 | `data-platform/tests/`、`data-model/tests/`（模型行为在 `tests/model/`） | `data-platform/verify/data/`、`data-platform/verify/` |
| 依赖 | 无服务（pytest） | 栈已起（PG / MinIO / Nessie / Trino / API / Dagster） |
| 数据 | 固定 fixture | 自造数据（按 `source_id` / 时间戳隔离） |
| 典型内容 | 契约 1 正 N 反、凭据解析、连接器、Spark 兼容、manifest 校验 | 四段式接入、幂等、锚点、跨引擎、回滚三件套 |
| 耗时 | 秒级 | quick 分钟级；全量含慢账，约十几分钟 |
| CI | 模型仓 PR 调用平台 `model-check.yml` 的 `static` job | PR CI **不跑**（需要整套栈） |
| 失败含义 | 单测 / 契约破坏 | DoD 条目没过，**或**连不上服务 |

`verify/plan_guard.py` 是第三种东西：本地与 CI 共用的**变更门禁**
（`--static` 查声明层漂移，`--plan` 拦 Breaking），不是常态回归。

## `make test`

```bash
cd data-platform/infra
make test                         # pytest data-platform/tests -q
pytest ../data-model/tests -q     # 模型仓契约测试（如 test_manifest.py）
```

平台侧内容包括契约测试、凭据与连接器测试、Spark 提交与 SQLMesh 兼容测试；
模型仓行为测试脚本在 `data-model/tests/model/`，通过 `ctx model test --repo ../data-model`
（或平台 Makefile 的 verify 目标）注入连接环境执行。新增契约时保持 **1 正 N 反**，
并且反例要断言「拦在哪个字段」——只断言「失败了」的测试，在字段被改松后照样绿。

## `make verify` 两档

| 命令 | 范围 | 什么时候跑 |
| --- | --- | --- |
| `make verify-quick` | 服务层快检（Makefile `QUICK` 列表，当前 20 项），分钟级 | 改完代码先敲 |
| `make verify` | 全量 `VERIFY_ALL`，含慢账 / 全量调度 / 1 万条向量 | 收工 / 夜间 |

两档不是「宽松版 / 严格版」：quick 少的项会在开始时报出名字，不假装全绿。
跑测试栈时加 `STACK=test`（例如 `make -C data-platform/infra verify-quick STACK=test`）。
全量列表以 Makefile 的 `VERIFY_ALL` 为准。单项排查：

```bash
make verify-parse
make verify-index
make verify-rag
```

!!! note "mock 编码器与显式 SKIP"
    测试栈默认 `CONTEXTA_EMBEDDING_MODEL=`（mock-hash-v1，无真实语义能力）。`verify-vector` /
    `verify-hybrid` / `verify-gate` / `verify-split` / `verify-judge` 中按真嵌入（bge-m3、门槛 0.58）
    标定的条目会显式打印 `SKIP` 或跳过并在结尾列「未跑」，不会假装通过；跑 `SLOW=1` / `EVAL=1`
    或配置真嵌入后再做严格复核。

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

全量 verify 需要真实栈（PG / MinIO / Nessie / Trino / Dagster），其中还有等 cron tick、
清空重建索引、灌 1 万条建 HNSW 这类慢账。PR 上的工作流只跑：

- 模型仓 `ci.yml` 调用平台可复用 `model-check.yml`：`static`（`ctx model check` + `plan_guard --static`
  + 平台/模型 pytest）与 PR 上的 `plan`（临时测试栈 lint / plan / Breaking 门）；
- 平台仓 PR / main push 的 `model-main-check.yml`：反向检查模型仓 `main` 的接口漂移；
- `sandbox-p0.yml`（手动）：临时测试栈上的共享湖仓沙箱隔离 P0。

完整回归由本地或夜间任务执行。
