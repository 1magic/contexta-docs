# 术语表

| 术语 | 含义 |
| --- | --- |
| **asset / `asset_id`** | 一份文档的某个内容版本；`asset_id` 是内容指纹（`doc_` + sha256 前缀） |
| **record / `record_id`** | 结构化记录事件契约使用的业务键（`REC-` 前缀）；事件身份由 `(record_id, event_type, occurred_at)` 派生 |
| **`record_current` / `record_activity`** | `silver.record_current` 是每个记录当前态；`silver.record_activity` 是事件明细 LEFT JOIN 当前态 |
| **chunk** | 切片单位；`silver.doc_chunk` 里一行，带 `chunk_id` 与字符区间 |
| **证据锚点** | `silver.evidence_anchor` 一行：把 chunk 定位回原文（`locator` 存 jsonb） |
| **raw / bronze / silver / gold** | 数据分层：接入原始事实 / 当前态固化 / 业务口径 / 聚合指标 |
| **EXTERNAL 表** | 不由 SQLMesh 算、只声明并只读的表（`raw.*`、`bronze.doc_text`）；内容变化要显式 restate |
| **restate** | 强制 SQLMesh 重算某个模型 |
| **Nessie ref / commit** | Iceberg 目录的 branch / tag / commit；锚点是 `(ref, hash)` 二元组 |
| **水位（cursor）** | 接入进度；提交式推进 —— 先落盘成功再推 |
| **gate** | 接入第二阶段：拿契约 JSON Schema 校验并记录违规 |
| **serving** | 源级开关（必填）：`false` 的源不进生产检索（测试 / 试做） |
| **index release / `irx_…`** | 一次索引批次，由数据指纹 + 编码器名算出；同一输入永远同号 |
| **ready** | 索引批次状态；全库唯一，服务只查这一批 |
| **RRF** | Reciprocal Rank Fusion，只用排名融合两路检索结果（k=60） |
| **门槛（cutoff）** | 进融合前每路的相关度门槛（向量 0.20 / 词法 1.0） |
| **release / `rel_…`** | 一次发布：manifest（不可变）+ 指针（可覆盖） |
| **manifest** | `ops.release_manifest`：组件版本、数据快照、评测报告、红线 |
| **release pointer** | `ops.release_pointer`：每个 env 指向哪个 manifest，每请求现查 |
| **三件套回滚** | 发布指针 + 索引批次 + 数据版本（Nessie main）一起退 |
| **refgc** | 引用回收：删 tag 不删数据，保护有证据指向的引用 |
| **retire（退役）** | 把 `serving: false` 源的副本从索引收起，不删 raw / silver 行 |
| **DoD** | Definition of Done；`make verify-*` 每条对应一组可证伪的断言 |
| **金标集** | 带人工标注锚点的评测题集（`data-platform/evals/`） |
| **dev / holdout** | 金标集切分：dev 调参，holdout 只出结论（只跑一次） |
| **回归门（gate）** | 以上一版为基线判断退化；结论三态 + 退出码 0/1/2/3 |
| **请求台账** | `ops.chat_log`（事实，append-only）与 `ops.bad_case`（待办） |
| **replay** | 用 `trace_id` 复现当次检索（只跑到 retrieve，不重答） |
| **span / trace_id** | 链路埋点；业务 `trace_id` 16 位 hex，OTel trace id 32 位 |
