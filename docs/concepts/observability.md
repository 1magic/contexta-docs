# 可观测性

线上出了问题要能回答三件事：**这次请求经历了什么、当时检索到了什么、现在能不能复现**。
对应三层：埋点（span）、请求台账（表）、告警。

> 完整分层设计（Metrics / Logs / Traces / PG 账本 / 告警）与平台运维 / 数据作业运维边界见
> [ADR 0015](../decisions/adr/0015-observability-and-ops-boundary.md)；组件 UI 各自保留，不做合并。
> 告警按 `owner`（`platform` / `data-ops`）路由，runbook 位于 `data-platform/docs/runbooks/`。

## 埋点：三条路径三种形状

一条问答的 span 树：

```text
http.request
└─ rag.answer
   ├─ retrieve
   ├─ validate
   └─ generate
```

结构本身就是证据：

- **正常**：四段齐；
- **拒答**：只有 `retrieve` —— **没有 `generate`**，这是「没证据不调模型」的结构证据；
- **降级**（生成侧挂了）：四段齐，但 `generate` 上标 `llm.degraded=true`，
  且 status **不是 ERROR**（降级是设计好的第二条路；标 ERROR 会让告警天天响）。

标识符有两个：

- 业务 `trace_id` 是 16 位 hex（给人，挂在每一个 span 上，用于 `/replay`、`/feedback`）；
- OTel trace id 是 32 位（给系统）。

导出默认关闭（没有 collector 时开了也只是往不存在的端口发，且失败静默）：

```bash
CONTEXTA_OTEL_EXPORT=file|console|otlp
```

`/healthz` 的 `tracing` 是三态而不是开关：`off` / `on:discarded` / `on:file:<path>` ——
`on` 本身不是答案。

## 请求台账：事实与待办分开

| 表 | 性质 | 写入方 |
| --- | --- | --- |
| `ops.chat_log` | **事实**，append-only，一次问答一行 | 服务 / CLI / 评测 / DoD |
| `ops.bad_case` | **待办**，有 `status` 可流转 | 规则扫描 + 人工 |

不把差评写回 `chat_log`：那一行是「当时发生了什么」的事实，差评是「事后有人有意见」——
时间不同、主体不同；能被改写的台账，读出来的每个结论都要打折扣。

### 快照：复现靠它，不是靠再跑一遍

`ops.chat_log.retrieval` 存当次检索快照 `{top_k, mode, strategy, hits[]}`，
每个 hit 只有 `chunk_id / anchor_id / object_uri / chunk_no / score / rrf_score / sources`，
**不存正文**（台账大小该由请求数决定，不是语料量）。

- 同时留 `score`（单路相关度，有阈值含义）与 `rrf_score`（融合分，只用于排序）：
  只留一个，回放时看不出「顺序变了」是因为门槛抬了还是另一路排名变了。
- `make replay TID=...` 只跑到 `retrieve()` 不重答，变量减到只剩索引。
  四种 verdict 指向四种处置：检索没变 / 确定性坏了 / 批次换了 / 语料里真没有。
- `origin` 必填无默认（`api` / `verify` / `eval`）：混着算 P95 得到的是第四个数。
  `make purge-verify` 只清 `verify`，**`api` 一律拒清** —— 线上台账是证据，不是缓存。

### 坏例回捞

- `POST /feedback` 只记差评（带 `trace_id`）。
- `make badcases` 看未处理坏例；`make sweep` 按规则扫台账捞坏例（幂等，每天扫一遍
  不会长重复行）；`make ledger` 看 P95 / 覆盖率 / 单次成本。

## 告警

- 失败 run 产出一条带 failing step + 原因的告警，落 `.dagster/alerts/failures.jsonl`，
  可推 webhook（成功 run 一条不发）。
- 通道挂了不抛异常也不丢记录；地址要真生效必须在 compose 里透传给容器
  （容器读不到 `.env` 是踩过的坑）。
- `make alert-test` 真发一条自检：没配退 2 / 发失败退 1 / 成功退 0。
- `make daemon-status` 查 PG 里的心跳与 tick 判断调度活着没 —— 别看进程名。

## 指标与结构化日志（阶段 A 已落地）

- API 暴露 `GET /metrics`（Prometheus 文本格式）：HTTP 请求/延迟、RAG 请求/耗时/引用/最高分，
  以及从 PG/Nessie 缓存的业务 gauge（索引 ready 与数据配对、发布指针、模型部署、接入水位/失败、
  运行证据、契约违规、最近评测指标）；
- 结构化 JSON 日志：带 `trace_id`，敏感字段与问题原文脱敏（问题只记 `q_len` / `q_hash`）；
- `make verify-observability` 验证上述内容（已纳入 `QUICK`）；
- 采集栈（Prometheus / Grafana / Tempo / Loki / Alertmanager）与告警规则仍待阶段 B/C 落地。

## 验收

| 命令 | 验什么 |
| --- | --- |
| `make verify-trace` | 三段 span 结构 / 父子关系 / trace_id 全链路 / 降级 ≠ ERROR / 导出真落地 |
| `make verify-ledger` | 快照带得住 / 回放真在比 / 捞取幂等 / 指标分母说得清 / 接口层真在记 |
| `make verify-retry-alert` | 重试真发生 / 失败产告警 / 成功不产 / webhook 真发出 / 通道挂了不炸 |

## 延伸阅读

- 台账与坏例：[ADR 0007](https://github.com/1magic/contexta-data-platform/blob/main/docs/adr/0007-request-ledger.md)
- 发布与回滚：[发布与回滚](release-rollback.md)
- 评测口径：[评测与回归门](evaluation-gate.md)
