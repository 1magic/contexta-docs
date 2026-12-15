# Contexta 文档

> 企业级 AI 数据平台：把文档与工单事件采进湖仓，切成可引用的证据，再通过混合检索回答问题。
> 本仓只维护**解释与组织**，运行代码在另外两个独立仓。

## 两个仓，一条边界

| 仓 | 独占写入 | 一句话 |
| --- | --- | --- |
| [`contexta-data-model`](https://github.com/1magic/contexta-data-model) | Iceberg 全部表（raw / bronze / silver / gold） | 数据真相的生产者 |
| [`contexta-data-platform`](https://github.com/1magic/contexta-data-platform) | PG 全部表（idx / ops / gov）+ 对外 API | 服务态的生产者 |

跨仓只穿过两样东西：**catalog 里的表** 和 **Dagster asset key**。代码、配置、镜像都不算依赖。

## 双仓架构图

```mermaid
flowchart LR
  SRC["源：对象存储 / 业务库"]:::external

  subgraph WS["工作区 Contexta（根目录不是 git 仓）"]
    direction LR

    subgraph DM["data-model 仓 · 数据真相的生产者"]
      direction TB
      ING["接入作业<br/>fetch → gate → land → record"]
      SM["SQLMesh 模型<br/>bronze / silver / gold"]
      ICE[("Iceberg 表<br/>raw / bronze / silver / gold")]
      NES["Nessie<br/>branch / tag / commit"]
      OBJ[("MinIO<br/>数据文件 / landing 桶")]
    end

    subgraph DP["data-platform 仓 · 服务态的生产者"]
      direction TB
      DAG["Dagster<br/>调度 / 重试 / 告警"]
      IDX[("PG idx<br/>词法 + 向量索引")]
      OPS[("PG ops / gov<br/>发布 / 台账 / 治理")]
      API["FastAPI<br/>/rag/answer 等"]
    end

    MIG["migration/<br/>旧平台参照物（不属于任何仓）"]:::external
  end

  USER["使用者 / 下游系统"]:::external

  SRC --> ING
  ING --> ICE
  SM --> ICE
  ICE <--> NES
  ICE --- OBJ
  DAG -.->|asset key| ING
  DAG -.->|asset key| SM
  ICE -->|catalog 表（唯一跨仓耦合）| IDX
  IDX --> API
  API --> OPS
  API --> USER
  MIG -.->|迁移参照| SM

  classDef external fill:#f5f5f5,stroke:#999
```

读图要点：

- **写权边界**：`data-model` 独占写 Iceberg；`data-platform` 独占写 PG（`idx` / `ops` / `gov`）。
- **跨仓耦合只有两样**：catalog 里的表（`Iceberg → idx`）与 Dagster asset key（调度两侧作业）。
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
