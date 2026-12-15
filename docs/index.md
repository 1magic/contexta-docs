# Contexta 文档

> 企业级 AI 数据平台：把文档与工单事件采进湖仓，切成可引用的证据，再通过混合检索回答问题。
> 本仓只维护**解释与组织**，运行代码在另外两个独立仓。

## 两个仓，一条边界

| 仓 | 独占写入 | 一句话 |
| --- | --- | --- |
| [`contexta-data-model`](https://github.com/1magic/contexta-data-model) | 模型包：`manifest.yaml`、`sqlmesh/models`、`schemas/`、`spark/` 作业、模型测试 | 数据开发交付的代码输入 |
| [`contexta-data-platform`](https://github.com/1magic/contexta-data-platform) | 接入、解析提取、目录/建表、运行时、编排、服务、发布与观测（写 Iceberg 与 PG） | 平台运行时与治理 |

跨仓只穿过两样东西：**catalog 里的表** 和 **Dagster asset key**。代码、配置、镜像都不算依赖。

## 双仓架构图

```mermaid
%%{init: {"themeVariables": {"fontSize": "16px"}, "flowchart": {"useMaxWidth": true, "htmlLabels": true, "nodeSpacing": 28, "rankSpacing": 38, "padding": 10}}}%%
flowchart TB
  SRC["外部源：对象存储 / 业务库"]
  USER["使用者 / 下游"]

  subgraph DM["data-model 仓 · 模型包（代码输入）"]
    direction TB
    MAN["manifest.yaml + schemas/"]
    MOD["sqlmesh/models<br/>bronze / silver / gold / mig"]
    JOB["spark/ 纯转换作业"]
    MT["tests/model 模型断言"]
  end

  subgraph DP["data-platform 仓 · 平台运行时与治理"]
    direction TB
    ING["接入 ingest"]
    PARS["解析提取 parse"]
    CAT["目录 catalog / 建表"]
    RT["运行时 runtime<br/>SQLMesh 合成 / Spark 提交"]
    ORCH["编排 orchestration<br/>Dagster"]
    ICE[("Iceberg 表<br/>raw / bronze / silver / gold")]
    PG[("PostgreSQL<br/>idx · ops · gov")]
    API["服务 serve<br/>API / 索引 / 发布 / 回滚"]
    EVAL["评测 evals + gate"]
  end

  SRC --> ING --> ICE
  PARS --> ICE
  CAT --> ICE
  MOD -->|"模型包（main / SHA）"| RT
  JOB --> RT
  RT -->|"plan / apply"| ICE
  ORCH --> ING
  ORCH --> RT
  ICE -->|"catalog 表"| API
  PG --> API
  API --> PG
  API --> USER
  EVAL --> API
  MT -->|"模型断言"| ICE
```

读图要点：

- **角色边界（ADR 0014）**：`data-model` 只交付模型包（声明 + 转换代码 + 模型测试）；`data-platform` 拥有接入、解析、目录、运行时、编排、发布与观测，并独占写 Iceberg / PG。
- **跨仓输入**：模型仓 `main`（部署时钉 SHA）作为代码输入进入平台；平台生成 `config.py` / `external_models.yaml` 并执行。
- **migration 不是仓**：它是工作区根的迁移参照物，迁完可整体归档。

## 数据流

```text
对象存储 ──► raw ──► bronze ──► parse ──► silver.doc_chunk ──► evidence_anchor
                                                   │
                          ┌────────────────────────┴────────────────────────┐
                          ▼                                                 ▼
                   idx.chunk_lexical                               idx.chunk_embedding
                          └────────────────► RRF 融合 ◄────────────────────┘
                                                  │
                                                  ▼
                                        /rag/answer（带引用，可回溯）
```

## 从这里开始

<div class="grid cards" markdown>

-   __快速开始__

    ---

    起本地栈，五分钟跑通第一条链路。

    [:octicons-arrow-right-24: 安装与教程](getting-started/index.md)

-   __概念__

    ---

    两仓边界、分层、接入、检索、发布与回滚。

    [:octicons-arrow-right-24: 概念地图](concepts/index.md)

-   __操作指南__

    ---

    加一个源、加一张表、换编码器、排障。

    [:octicons-arrow-right-24: 进入指南](guides/index.md)

-   __参考__

    ---

    API、make 目标、环境变量、表清单与契约。

    [:octicons-arrow-right-24: 进入参考](reference/index.md)

</div>

!!! note "文档状态"
    本仓已从两个代码仓的 README、USAGE 与 ADR 中完成拆解重组。
    参考页与 ADR / 设计笔记由 `make sync` 自动同步（页头带来源与 commit）；
    事实以对应源仓为准。
