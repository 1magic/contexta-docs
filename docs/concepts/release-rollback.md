# 发布与回滚

发布控制面回答「此刻线上是哪一版」；回滚回答「怎么退回到一个签过字的版本」。
两者的共同前提是：**版本不是一个数，而是一组必须互相对得上的东西**。

## 两张表：manifest 不可变，指针可覆盖

| 表 | 写模式 | 含义 |
| --- | --- | --- |
| `ops.release_manifest` | append-only（不可变） | 一次发布一行：组件版本、数据快照、评测报告、红线 |
| `ops.release_pointer` | upsert（每 env 一行） | 此刻用哪一版 |

- **回滚不改 manifest，改指针** —— 每次「发出去过什么」都留着，包括被回滚掉的。
  合成一张表要 UPDATE 历史记录，审计意义就没了。
- 指针 **每请求现查、不加缓存**：一次 PG 主键查询是亚毫秒级的事，
  而「以为回滚了其实没有」是事故级的事。
- `components` 记录六件组件（含索引批次），`data_snapshot` 取 Nessie main 此刻的 commit；
  跨仓配对在这一层校验 —— 两个仓各自绿了不代表「数据版 + 索引版」是配对的。
- `redlines` 在发布的同一刻写死（三项都必须是**正数**）。`error_rate: 0` 这种
  看起来严格、永远不触发的红线比没定义更糟。

详见 [ADR 0006](https://github.com/1magic/contexta-data-platform/blob/main/docs/adr/0006-release-control.md)。

## 什么时候拒绝发布

`make release` 的判据是硬性的：**组件齐全 + 有评测证据 + 红线达标**。
「缺评测证据就拒发」现在是生效的约束（这份项目曾长期没有金标集，所以它确实拒过）。
拒绝理由分开给，因为对应不同处置：空报告 / 没过 / 红线缺项 / 跨仓不一致……

相关命令：

| 命令 | 作用 |
| --- | --- |
| `make release` | 发一次版；不达标直接拒 |
| `make release-current` | 现在指针指向哪个 manifest |
| `make release-switch REL=...` | 只改指针（不动历史）；真要回滚请用 `svc-rollback` |
| `make checklist` | 上线清单：五项各带判据 + 证据 + 结论，三态 `ok / warn / blocked` |

`checklist` 故意不进 `make verify`：它现在必然有阻断项，一个天天红的 DoD
只会教育所有人「红是正常的」。`warn` 也表示「现在判断不了」，不是「差不多通过」。

## 回滚：单位是 release，不是索引批次

`rollback_to()` 的入参是 `release_id`。回到一个没有 manifest 的索引批次，
等于回到一个没人签过字的版本（可能评测没过、可能数据版本对不上）。
拿不到凭证的目标会列出来但标 `blocked_by`，而不是从清单里消失。

### 两个读者，一次事务

服务跑的是哪一版，被两个独立的东西各自回答：

```text
ops.release_pointer → ops.release_manifest.components.index_release   服务自称的版本
idx.index_release WHERE state='ready'                                 检索实际用的版本
```

只改一个的后果是**两边都不报错**：指针说 A 版，检索用 B 版。
所以回滚必须在一个事务里同时写 `idx` 和 `ops` —— 见
[ADR 0010](https://github.com/1magic/contexta-data-platform/blob/main/docs/adr/0010-rollback-is-two-doors.md)。

### 三件套：指针 / 索引批次 / 数据版本

| 件 | 操作 | 关键点 |
| --- | --- | --- |
| 发布指针 | `ops.release_pointer` | 与索引批次同事务 |
| 索引批次 | `idx.index_release.state` | `ready` 全库唯一 |
| 数据版本 | Nessie main 的 commit | 表的历史在 Nessie commit 里，不在 Iceberg snapshot 里 |

顺序「先 PG 后 Nessie」不是随便定的：索引旧 + 数据新 = 旧锚点还在、引用点得开；
索引新 + 数据旧 = 新锚点不在 → 引用全剔 → 拒答。

回滚前自动打 `pre_rollback_*` tag 作为回程票（**hash 不能当 ref 用**，引用名得字母开头）。
命令：

```bash
make svc-rollback
make svc-rollback ROLLBACK=list
make svc-rollback ROLLBACK="to rel_xxx"
make svc-rollback ROLLBACK="restore"          # 指针悬空时续接
make svc-rollback ROLLBACK="align-data"       # 数据被写入者推走时对齐
make rollback HASH=xxx YES=1                  # ⚠️ 分支级回退，所有表一起回
```

## 回收与退役：不删历史，只收回可寻址性

- **索引批次回收**（`make recycle`）：保护当前 `ready`、指针批次、最近 KEEP 个；
  只有「能从 manifest 的 `data_snapshot` 重建」时才是回收而不是销毁。
- **引用回收**（`make refgc`）：删 tag 不删数据（commit 还在历史 DAG 里），
  删的是**可寻址性**。保护集五类：`main` / `release_*` / 被 `run_evidence` 指着 /
  每个源最近 20 个 / 名字不认识的。保留期是要人做的决定，不是一条参数顺手做掉的。
- **退役而不是删除**（`make retire`）：只扫 `serving: false` 的源；raw/silver 一行不动，
  只是索引不收它们 —— 「当时接进来了什么」这份账还在。

## 验收

| 命令 | 验什么 |
| --- | --- |
| `make verify-release` | 缺评测证据拒发 / 假证据也拒 / 跨仓配对 / 改指针不重启即生效 |
| `make verify-rollback` | 两个读者一起动 / 三件套 / 四条拒绝不留半成品 / 检索真的换了批次 |
| `make verify-recycle` | plan 只读 / 删干净 / 账留痕 / 没有可回目标时整批不删 |
| `make verify-refgc` | 分类是纯函数 / keep 按源分组 / 证据挡住 / 真删只删计划里的 |
