# 加一个源

新增一个数据源 = 加一个 YAML（必要时补契约与 raw 表）。参考
[源注册表说明](https://github.com/1magic/contexta-data-platform/blob/main/sources/README.md)。

## 1. 写源 YAML

`data-platform/sources/<source_id>.yaml`，文件名必须等于 `source_id`。

对象存储（S3）：

```yaml
source_id: helpcenter_apac
contract: doc_asset@1.0.0
serving: true
connector:
  type: s3
  bucket: contexta-landing
  prefix: helpcenter_apac/
defaults:
  pii: low
  owner: support-platform@contexta
```

业务库（Postgres / MySQL）：

```yaml
source_id: biz_events
contract: record_event@1.0.0
serving: false
connector:
  type: postgres
  credential_ref: biz_pg
  query: |
    select event_id, record_id, event_type, tenant_id, priority,
           payload, occurred_at, updated_at
      from support.events
     where updated_at > %(since)s
     order by updated_at
  fields:
    id: event_id
    updated_at: updated_at
body_column: ""
content_type: application/json
defaults:
  pii: medium
  owner: support-platform@contexta
```

要点：

- **`serving` 必填、没有默认值**。测试 / 试做用 `false`，否则数据会直接进生产检索。
- **`owner` 必须显式声明**；`pii` 可写源级 `defaults`，但写出来才是决策。
- **YAML 里不放任何密码**：用 `credential_ref`，真值是环境变量
  `CONTEXTA_CRED_<REF>_*`（如 `biz_pg` → `CONTEXTA_CRED_BIZ_PG_DSN` 或
  `CONTEXTA_CRED_BIZ_PG_HOST/PORT/...`）。注册表会拒绝明文敏感键。
- 业务库只做批式拉取，`%(since)s` 由连接器按水位传入；`fields.id` 用业务键，
  `fields.updated_at` 用源侧修改时间（不是业务时间）。

## 2. 凭据

```bash
export CONTEXTA_CRED_BIZ_PG_DSN='postgresql://reader:secret@db:5432/support'
# 或逐字段
export CONTEXTA_CRED_BIZ_PG_HOST=db
export CONTEXTA_CRED_BIZ_PG_USERNAME=reader
export CONTEXTA_CRED_BIZ_PG_PASSWORD=secret
```

S3 默认走湖仓的 `S3_ENDPOINT / S3_ACCESS_KEY / S3_SECRET_KEY`；要接另一个账号时
加 `credential_ref`。

## 3. 新契约 / 新表（只在需要时）

先看是否复用已有契约（`doc_asset` / `record_event`）。若要新增：

1. `data-platform/contracts/data/<name>.schema.json`（JSON Schema 2020-12）；
2. `data-platform/tests/contract/` 加 **1 正 N 反** 测试（反例断言「拦在哪个字段」）；
3. `lakehouse/raw_tables.py` 定义 raw 表；
4. 新外部表加进 `manifest.inputs`（平台从 catalog 生成声明，`plan_guard --static` 校验）；
5. 必要时给解析 / 变换补模型 —— 见[加一张表](add-a-table.md)。

## 4. 本地跑通

```bash
cd data-platform/infra
make sources                      # 确认注册表读到了
make seed SRC=helpcenter_apac     # 或把文件放进 s3://contexta-landing/<prefix>/
make ingest SRC=helpcenter_apac
make parse                        # 只有文档类源需要
make index
make verify-ingest
make verify-multi                 # 多源共存 / 水位隔离 / 缺省按源生效
```

`make ingest` 的四段输出（fetch / gate / land / record）与「落 0 行是幂等」的含义见
[接入](../concepts/ingestion.md)与[第一条链路](../getting-started/first-pipeline.md)。

## 5. 验收判据

- [ ] `make sources` 能看到新源，`serving` 符合预期；
- [ ] 坏数据被 gate 拒掉并写 `gov.contract_violation`；
- [ ] 同一批重跑行数不变；
- [ ] 水位只在 land 成功后推进；
- [ ] `serving: true` 的源才进 `make index` 的候选语料。

## 常见坑

- 漏写 `serving`：注册表拒绝（这是故意的）。
- 业务库把 `upadted_at` 写成错误游标列：会重复拉或漏拉。
- 凭据写进 YAML：注册表拒绝；用 `credential_ref` + 环境变量。
- 测试源设成 `serving: true`：测试数据会混进线上答案且不报错。
