# 第一条链路

目标：把文档灌进湖仓，走到「带引用的回答」。不含起栈，约 10–15 分钟。

!!! note "示例数字"
    下面的输出是 2026-12-08 本机实测。块数、批次号、行数会随语料变化；
    判断看字段含义，不要在数字上逐一对账。

## 0. 前提

已按[安装](installation.md)完成 `make env / up / migrate`，且 `make health` 四项全绿。

## 1. 放一批文档

真实运维手册（15 篇，源文件在 `data-platform/seeds/corpus/`）：

```bash
make seed-corpus
```

只传一篇：`make seed-corpus ONLY=09`。

也可以造 20 份假文档（其中 2 份故意坏，给门禁用）：

```bash
make seed SRC=seed_s3_apac
```

!!! warning "测试源不进检索"
    `seed_verify` 是 `serving: false` 的测试源，灌多少轮都不会进生产索引。
    试错、跑 DoD 用它；要得到能回答的语料，用上面的 `seed-corpus`。

## 2. 接入

```bash
make ingest SRC=seed_s3_apac
```

四段式，输出就是这四行：

```text
① fetch   ...
② gate    过 ...，拒 ...
③ land    落 ...，重复跳过 ...
④ record  水位推到 ...
```

- 「落 0 行、跳过 N 行」通常是**幂等生效**，不是失败。
- 水位是提交式推进：`land` 成功才推，中途挂了下次重扫，不会漏数据。
- 坏数据在 `gate` 被拒，不会进 raw。

验收：`make verify-ingest`。

## 3. 变换

raw 落盘不会自动触发 bronze，需要显式跑：

```bash
make plan        # 只看计划；改任何 .sql 之前先跑
make transform   # 应用模型定义 + 强制 restate bronze
```

为什么必须显式 restate：raw 是 EXTERNAL 表，SQLMesh 看不见它的**内容**变化，
只看得见定义变化；不 restate 会停在旧快照上。

## 4. 解析与切块

```bash
make parse
```

先 `parse.run`（按内容指纹幂等），再 restate `silver.doc_chunk`。输出示例：

```text
解析完成：写入 0 行，跳过 913 行
```

「跳过 N」应对得上 `bronze.doc_text` 的总行数；写入 0 表示这批都解析过了。

## 5. 建索引

```bash
make index
make index-stats
```

两路一起建：`idx.chunk_lexical`（词法）和 `idx.chunk_embedding`（向量），
同一个批次、同一个事务。`index-stats` 看三列：

| 列 | 含义 |
| --- | --- |
| `ready` | 服务正在用的批次 |
| `349/349` | 向量数 / 块数；对不上就是半成品 |
| `data=` | 这批索引从哪版数据建的 |

语料没变时 `make index` 秒级空转。

## 6. 问一个带引用的问题

```bash
make api        # 127.0.0.1:8000
```

打开 <http://127.0.0.1:8000/docs>，或者：

```bash
curl -s -X POST http://127.0.0.1:8000/rag/answer \
  -H 'Content-Type: application/json' \
  -d '{"q":"证书轮换的步骤是什么","top_k":3}' | python3 -m json.tool
```

预期形态：

```text
answer: 依据 3 条材料回答「证书轮换的步骤是什么」：...
refused: False
release_id: irx_...
trace_id: ...
query_strategy: hybrid:term
provider: mock
evidence_ids: [...]
```

`provider: mock` 是默认生成器：摆原文 + 编号，不编结论。
拒答也是 HTTP 200，`refused: true`，`refusal_reason` 说明原因（如 `no_hits`）。

## 7. 确认没退化

```bash
make verify-quick   # 日常，分钟级
make verify         # 全量 VERIFY_ALL（含慢账/全量调度/1 万条向量）
```

## 下一步

- 为什么这样分层：[概念地图](../concepts/index.md)
- 加一个新源：[操作指南](../guides/index.md)
- 全部命令：[参考](../reference/index.md)
