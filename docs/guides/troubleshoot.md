# 排障

先看症状对应的那一行，再执行「先看」列的命令。

## 对照表

| 症状 | 先看 | 常见原因 |
| --- | --- | --- |
| `make health` 有红 | 对应那一项的输出 | 容器没起 / 端口被占 |
| `make plan` / 命令找不到路径 | `make where` | 两个仓没有并排 checkout / `.venv` 没建 |
| `make up` 失败 | `docker compose ... logs <svc>` | 镜像没拉全 / 本地构建镜像未 build |
| 采集「落 0 行」 | ingest 输出 | **正常**，幂等生效 |
| 改了 SQL 没生效 | `make plan` | EXTERNAL 表要显式 restate（两步 plan） |
| 检索总是空 | `make index-stats` | 没有 `ready` 批次 / 换了编码器 |
| 答案总是「没有相关资料」 | `make corpus-check` | 语料被 `serving` 闸挡光 / 索引空 |
| 定时任务失败但手动能跑 | `make daemon-status` | 配置没透传进容器（坑 87/89/92） |
| 容器里 Trino 连不上 | `docker exec ... env \| grep TRINO` | `TRINO_HOST` 与 `CONTEXTA_TRINO_HOST` 两套名字缺一 |
| `make release` 被拒 | 它说的理由 | 组件缺 / 评测证据不过 / 红线缺项 / 跨仓不一致 |
| `make checklist` 阻断 | 该项「结论」行 | 指针与实跑不一致 |
| 索引重建后结果不一致 | `EMBEDDING_SWITCH.md` | 编码器不确定（batch padding） |
| 定时整点跑两遍 | 是否同时开了 `make dagster` | 两个 daemon 同时开 |
| `make dagster` 与 daemon 冲突 | `make daemon-status` | 二选一：先 `make daemon-down` |
| `ctx deploy prod` 被拒 | 命令输出 | 缺 `--approved` / 同 SHA 没有成功 `test` 记录（紧急才用 `--override-reason`） |
| `ctx dev ingest/parse` 被拒 | 命令输出 | 共享湖仓 raw 只读；改用本地栈 profile（不设 `CONTEXTA_SHARED_LAKEHOUSE=1`） |

## 退出码约定

不同命令的退出码含义不同，别只看「非 0」：

| 命令族 | 约定 |
| --- | --- |
| `make verify-*` | 0 全过 / 3 连不上湖仓或 PG / 4 DoD 有条目没过 |
| `ingest.run` | 0 正常（含无新对象）/ 3 源不可达 / 4 注册表写错 / 5 写湖仓或 PG 失败 |
| `make gate` | 0 过 / 1 没过 / 2 配置坏 / 3 没法比（`insufficient_evidence`） |
| `make alert-test` | 0 发出去了 / 1 发失败 / 2 没配 |
| `plan_guard.py` | 0 通过 / 2 用法或环境错 / 4 断言失败 / 5 plan 有错误标记 |

## 三个常用定位剧本

### 来了一批新文档

```bash
make seed-corpus                      # 或把文件丢进 s3://contexta-landing/<源>/ 再 make ingest
make ingest SRC=seed_s3_apac
make parse
make index
make index-stats                      # 确认新批次 ready
make corpus-check                     # 看新文档贡献了多少块
```

### 确认系统没退化

```bash
make verify-quick                     # 分钟级
make verify                           # 全量 VERIFY_ALL（含慢账/全量调度/1 万条向量）
```

`make` 遇错即停；跑到最后一项就说明前面都过。单项排查用 `make verify-<名字>`。

### 线上答错了

```bash
make badcases                         # 有没有人报
make replay TID=<trace_id>            # 复现当次检索
make eval CMP=1                       # 三路对比，看是检索还是生成问题
make gate                             # 跟基线比，是退化还是本来就这样
```

判据：`refused=true` 是**数据问题**（没检索到），`degraded=true` 是**生成侧挂了**，
`unknown_citation_numbers` 非空是**模型编引用**。三种处置完全不同。

## 报障时带上

`make health` 输出、失败命令的完整输出（含退出码）、相关 `make index-stats` /
`make daemon-status` 输出；不要贴 `.env` 里的真实凭据。
