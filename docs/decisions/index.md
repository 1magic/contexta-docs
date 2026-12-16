# 决策记录（ADR）

ADR 原文在 [`contexta-data-platform/docs/adr`](https://github.com/1magic/contexta-data-platform/tree/main/docs/adr)，本页与子页由 `scripts/sync.py` 自动同步（见每页来源头）。

历史决策不改写；推翻或修订时新增一篇 ADR，并在旧文标 superseded。

| 编号 | 标题 | 状态 | 原文 |
| --- | --- | --- | --- |
| 0001 | [ADR 0001：表清单冻结与命名规范](adr/0001-table-catalog-and-naming.md) | 已采纳 | [本地](adr/0001-table-catalog-and-naming.md) |
| 0002 | [ADR 0002：证据锚点独立成表，locator 用 jsonb](adr/0002-evidence-anchor.md) | 已采纳 | [本地](adr/0002-evidence-anchor.md) |
| 0003 | [ADR 0003：词法索引的形态](adr/0003-lexical-index.md) | 已采纳 | [本地](adr/0003-lexical-index.md) |
| 0004 | [ADR 0004：幂等键独立成表](adr/0004-idempotency-key.md) | 已采纳 | [本地](adr/0004-idempotency-key.md) |
| 0005 | [ADR 0005：两路检索怎么合成一个排序](adr/0005-hybrid-retrieval.md) | 已采纳 | [本地](adr/0005-hybrid-retrieval.md) |
| 0006 | [ADR 0006：发布控制面的骨架](adr/0006-release-control.md) | 已采纳 | [本地](adr/0006-release-control.md) |
| 0007 | [ADR 0007：请求台账与坏例回捞](adr/0007-request-ledger.md) | 已采纳 | [本地](adr/0007-request-ledger.md) |
| 0008 | [ADR 0008：回归门的三种结局](adr/0008-regression-gate.md) | 已采纳 | [本地](adr/0008-regression-gate.md) |
| 0009 | [ADR 0009：退役而不是删除 —— 测试数据与生产语料的边界](adr/0009-retire-instead-of-delete.md) | 已采纳 | [本地](adr/0009-retire-instead-of-delete.md) |
| 0010 | [ADR 0010：回滚是两道门 —— 发布指针与索引批次必须同一次改](adr/0010-rollback-is-two-doors.md) | 已采纳 | [本地](adr/0010-rollback-is-two-doors.md) |
| 0011 | [ADR 0011：回滚的第三件是「移动引用」，回收的前提是「退得回去」](adr/0011-third-part-is-a-reference-move.md) | 已采纳 | [本地](adr/0011-third-part-is-a-reference-move.md) |
| 0012 | [ADR 0012：换成真语料之后，才有三件事值得按「缺陷」处理](adr/0012-real-corpus-exposes-the-rest.md) | 已采纳 | [本地](adr/0012-real-corpus-exposes-the-rest.md) |
| 0013 | [ADR 0013：数据开发流程以 SQLMesh 为模型层、人工门为发布边界](adr/0013-data-development-workflow.md) | 已采纳 | [本地](adr/0013-data-development-workflow.md) |
| 0014 | [ADR 0014：按角色重构双仓边界 —— 模型包与平台运行时](adr/0014-model-platform-boundary.md) | 已采纳 | [本地](adr/0014-model-platform-boundary.md) |
| 0015 | [ADR 0015：可观测性分层设计与平台/数据作业运维边界](adr/0015-observability-and-ops-boundary.md) | 已采纳 | [本地](adr/0015-observability-and-ops-boundary.md) |
| 0016 | [ADR 0016：MPP 查询服务](adr/0016-mpp-query-service.md) | 已采纳 | [本地](adr/0016-mpp-query-service.md) |

## 怎么读 ADR

每篇的结构固定：背景 → 决策（D1、D2…）→ 代价/判据。带编号的决策点是可引用的，概念页与指南在涉及取舍时直接链回对应 ADR，而不是复述。
