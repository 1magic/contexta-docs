# 接入

接入任务回答：源上有什么新数据、它合不合契约、要不要落盘、落到哪一版。
它由四段串成一次运行：**fetch → gate → land → record**。

## 源注册表

一个源 = `data-platform/sources/<source_id>.yaml`（`ingest.registry` 只读顶层 `*.yaml`）：

```yaml
source_id: biz_events          # 必须等于文件名
contract: record_event@1.0.0   # name@version
serving: true                  # 必填，没有默认值
connector:
  type: s3                     # 或 postgres / mysql
  bucket: contexta-landing
  prefix: seed_s3_apac/
defaults:
  pii: low
  owner: support-platform@contexta
```

几条硬规则：

- **`serving` 必填且无缺省值**：漏写就静默进生产检索是曾经真实发生过的事故类型。
  `serving: false` 的源灌多少轮都不会进索引（测试、试错、DoD 用它）。
- **`owner` 必须在源侧逐个声明**：没有归属的资产，出事没人认领。
- **凭据只写引用名**：YAML 里不出现任何密码 / token。真值来自环境变量
  `CONTEXTA_CRED_<REF>_*`（整条 DSN、逐字段或整块 JSON 均可）。
  注册表会拒绝任何直接写在 YAML 里的 `password / secret / token / access_key`。
- **业务库连接器只做批式拉取，不做 CDC**：`%(since)s` 由连接器按 `ops.ingest_state`
  的水位传入；`fields.id` 是幂等键，`fields.updated_at` 是游标列（源侧修改时间，不是业务时间）。

## 四段式

| 阶段 | 做什么 | 失败时 |
| --- | --- | --- |
| **fetch** | S3 列对象 / 业务库按水位查询 | 退出码 3：源不可达 |
| **gate** | 翻译成契约报文、JSON Schema 校验；坏数据写 `gov.contract_violation`（含失败字段路径） | 坏数据被拒，不进 raw |
| **land** | append 写 raw（PyIceberg），批前 + 批内两次幂等 | 退出码 5：写湖仓失败 |
| **record** | 写 `ops.run_evidence`，推进 `ops.ingest_state` 水位 | — |

两条纪律，顺序错了就是灾难：

1. **先落盘、后推水位。** 反过来（先推水位再落盘）的后果是进程一被杀，
   这批数据永远不会再来，而系统坚信自己跑过了 —— 不报错，只静默少数据。
2. **每次运行都有证据。** 四个阶段各写一条 `ops.run_evidence`：开始 `started`，
   结束改 `succeeded / skipped / failed`。半路 kill 留下的 `started` 就是线索。

## 门禁（gate）里两个容易做错的细节

- **`owner` / `pii` 不许给隐式缺省**：`pii` 允许源级策略，但必须显式写在 YAML 的
  `defaults` 里 —— 写出来才是决策，藏在代码里的 `or "low"` 只是运气。
- **`content_type` 取 S3 的 Content-Type 头（事实），不取源侧元数据里的声明（说法）**。
  事实和说法不一致时，事实优先。

## 幂等：业务键，不是文件指纹

- 文件 / 事件的身份由**业务键**派生（`event_id` 由 gate 按业务键重算，不采信库里的列）。
- 同一批数据跑两遍：第二遍「落 0 行、跳过 N 行」是**幂等生效**，不是失败。
- 判据是「同一批数据跑两遍，行数不变」；raw 里不应出现同 `(source_id, sha256)` 的两行。
- 幂等键落表 `ops.idempotency_key`（唯一约束问题，不是日志问题）——
  见 [ADR 0004](https://github.com/1magic/contexta-data-platform/blob/main/docs/adr/0004-idempotency-key.md)。

## 锚点：按哪一版读回来

land 提交后，`ops.run_evidence` 记录 `(nessie_ref, commit_hash)` 二元组。
以后要「按那一批重读」，靠的是这个锚点 —— Nessie 的 hash 不能直接当 ref 用，
所以锚定的是「引用名 + 提交」，重读时先切到该提交。

## 失败可见

- 连续失败在 `ops.ingest_state.consecutive_failures` 逐次递增，恢复成功后归零。
- 运行日志与退出码分层：0 正常（含「没有新对象」）、3 源不可达、4 注册表写错、
  5 写湖仓 / PG 失败。

验收见 `make verify-ingest`：门禁真的拒了坏数据 / 幂等 / 锚点是 `(ref, hash)` /
提交式推进 / 失败可见 / 跨引擎可读。

## 延伸阅读

- 源 YAML 写法：[`sources/README.md`](https://github.com/1magic/contexta-data-platform/blob/main/sources/README.md)
- 一次接入的实操：[第一条链路](../getting-started/first-pipeline.md)
- 测试源与生产语料的边界：[ADR 0009](https://github.com/1magic/contexta-data-platform/blob/main/docs/adr/0009-retire-instead-of-delete.md)
