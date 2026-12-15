# 架构总览

Contexta 把文档与工单事件采进湖仓，切成可引用的证据，再通过混合检索回答问题。
它的核心结构是一条边界、两个仓、五个运行组件。

## 两个仓，一条边界

| 仓 | 独占写入 | 一句话 |
| --- | --- | --- |
| `contexta-data-model` | 模型包：manifest / `sqlmesh/models` / `schemas` / `spark` 作业 / 模型测试 | 数据开发交付的代码输入 |
| `contexta-data-platform` | 接入、解析提取、目录/建表、运行时、编排、服务、发布（写 Iceberg 与 PG） | 平台运行时与治理 |

跨仓只穿过两样东西：**catalog 里的表** 和 **Dagster asset key**。
代码、配置、镜像都不算依赖 —— 两个仓的代码互不 import，各用各的 `.env`。

> 这条边界回答「谁写数据，谁负责」。表清单里把「谁写」逐表写死，
> 就是为了让「这张表不对该找谁」不需要考古。

`data-platform/infra/Makefile` 会引用 `../data-model`，那是**编排**不是依赖：
只有它能同时看见两边，一条命令跑端到端。单独 checkout `data-platform` 时，
`up / migrate / probe / verify-pg` 全部正常。

## 运行组件

| 组件 | 角色 | 关键不变量 |
| --- | --- | --- |
| **PostgreSQL** | 服务态：`idx`（检索索引）、`ops`（发布 / 台账 / 运行证据）、`gov`（治理）、SQLMesh state、Dagster run storage | 可重建；角色按库 / 表分权 |
| **MinIO** | 对象存储：Iceberg 数据文件、landing 桶 | — |
| **Nessie** | Iceberg 目录：branch / tag / commit | 表的历史在 commit 里，不在 snapshot 里 |
| **Trino** | 查询引擎；SQLMesh 的默认写入网关 | 唯一能读写 Iceberg 表的引擎入口 |
| **Dagster** | 编排：asset 依赖、定时、重试、告警 | 每个源一条自己的链，可单独重跑 |
| **FastAPI** | 对外 JSON API（`serve/api.py`） | 拒答也是 HTTP 200；健康检查永远 200 |

## 数据流

```text
landing 桶 / 业务库
      │  ingest：fetch → gate → land → record
      ▼
  raw.<entity>            Iceberg，append-only，external
      │  SQLMesh（bronze）
      ▼
  bronze.<entity>         当前态 / 去重，FULL
      │  parse.run（正文）
      ▼
  bronze.doc_text         解析结果，external
      │  SQLMesh（silver）
      ▼
  silver.doc_chunk ──► silver.evidence_anchor
      │
      ├─► idx.chunk_lexical    （PG，pg_bigm）
      └─► idx.chunk_embedding  （PG，pgvector HNSW）
                    │
                    ▼
              RRF 融合 → /rag/answer（带可回溯引用）
```

## 两条贯穿全项目的判据

**能被重算的放 PG，不能被重算的放 Iceberg。**
数据对不对以 Iceberg 为准；PG 里的索引可从 Iceberg 重建，状态可重放。
推论：PG 表可以删库重建，Iceberg 表不行。

**谁写数据，谁负责（ADR 0014）。**
平台运行时写全部表：`raw` 由接入作业写，`bronze/silver/gold` 由 SQLMesh 写，`bronze.doc_text` 由解析提取写；
PG 只有 `data-platform` 能跑 DDL。模型仓只提交模型包声明与转换代码，平台合成运行时工程后执行。

## 延伸阅读

- 每一层的职责与表结构：[数据分层](data-layers.md)
- 两仓边界与命名契约：[表清单](https://github.com/1magic/contexta-data-platform/blob/main/catalog/table-catalog.md)、
  [ADR 0001](https://github.com/1magic/contexta-data-platform/blob/main/docs/adr/0001-table-catalog-and-naming.md)
- 本地怎么起这套组件：[安装](../getting-started/installation.md)
