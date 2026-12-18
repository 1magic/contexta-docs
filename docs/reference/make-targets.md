<!-- 自动生成，勿手改：由 scripts/ 从源文件同步 -->
> 来源：`contexta-data-platform/infra/Makefile` @ `12b3ea9`。本页自动生成，请改源文件后重跑 `make sync`。

# make 目标

共 138 个带说明的目标。命令都在 `data-platform/infra/` 下执行，或在任意目录用 `make -C data-platform/infra <目标>`。

| 目标 | 说明 |
| --- | --- |
| `help` | 打印可用命令 |
| `where` | 打印推导出来的路径（路径类问题先看这个） |
| `env` | 建 .venv 并装两侧依赖（.venv 在工作区根，两个仓共用） |
| `stack` | 看当前栈会把命令发到哪个地址（STACK=prod\|test 切换） |
| `up` | 起四个地基容器 + 常驻 daemon（首次会构建镜像）；STACK=test 起测试栈 |
| `ps` | 看容器状态 |
| `health` | 四项连通性检查 |
| `obs-up-core` | 起核心观测栈（Prometheus + Grafana；轻量本地） |
| `obs-up` | 起完整观测栈（核心 + Alertmanager + Tempo/Collector + Loki/Promtail） |
| `obs-down` | 停完整观测栈 |
| `obs-down-core` | 停核心观测栈（Prometheus + Grafana） |
| `obs-check` | 校验观测栈配置（compose + promtool + 单测） |
| `probe` | P0 探针：CREATE SCHEMA / TABLE / VIEW / 读回 |
| `spark-setup` | Spark 作业的一次性准备：下 Iceberg jar + 写宿主机 hosts 覆盖（幂等） |
| `verify-spark` | DoD：Spark 运行时五段（java/pyspark、jar、catalog、真读表、真写表）WHERE=container 走容器 |
| `test` | 跑契约测试（1 正 N 反） |
| `migrate` | PG 侧迁移（只有 data-platform 能跑 DDL） |
| `migrate-status` | 看迁移状态，不执行 |
| `migrate-digest` | 打迁移文件的模板哈希（checksum 口径：渲染前；不连库） |
| `raw` | 建 raw 表（平台，幂等） |
| `raw-list` | 打出 raw 表定义（纯静态，不连任何东西） |
| `verify-pg` | DoD：结构在 + 迁移幂等 + 权限边界 |
| `verify-raw` | DoD：raw 层结构对/写得进/锚点是(ref,hash)/Trino 读得到 |
| `seed` | 造 20 份假文档进 landing 桶（2 份故意坏的） |
| `seed-corpus` | 上传 seeds/corpus/ 的真实运维文档（make seed-corpus [ONLY=09]） |
| `ingest` | 跑一次接入：make ingest SRC=seed_s3_apac [BATCH=batch_...] [FULL=1] |
| `sources` | 列出注册表里的源（纯 YAML，不连任何东西） |
| `verify-ingest` | DoD：接入作业六条（门禁/幂等/锚点/提交式推进/失败可见/跨引擎） |
| `env-check` | 校验栈/环境/地址组合（k8s 模式禁止 localhost） |
| `compose-sqlmesh` | 把模型包合成到运行时 SQLMesh 工程（ADR 0014） |
| `plan` | SQLMesh 只出计划不落库：看它打算做什么 |
| `plan-dev` | 在 dev 环境试跑（不落 prod 视图、不 apply）：改完 SQL 先看这个 |
| `transform` | 重算 bronze（FULL 模型 + 外部表变了必须显式触发）；会连带重算下游 |
| `audit` | 跑 SQLMesh audits（prod；GitHub bot 不跑 audits） |
| `verify-audit` | DoD：关键模型 audits（同 make audit） |
| `deploy` | 生产发布：plan → schedule-off → transform → schedule-on → verify；DRY=1 只打印 |
| `verify-bronze` | DoD：薄切下游（平台结构/去重/不重刷 + 模型口径） |
| `verify-silver` | DoD：silver 当前态（平台结构/upsert/重建 + 模型口径） |
| `verify-flex` | DoD：flex 当前态（silver）vs raw 镜像最新态（双向 EXCEPT + 判别力自检） |
| `verify-record-activity` | DoD：silver.record_activity 与 bronze/silver.record_current 一致 |
| `verify-shell` | DoD：视图不得指向空壳；未引用空壳数应为 0 |
| `mig-flex` | flex 业务线：增量镜像 → SQLMesh Spark gateway 当前态 |
| `parse` | 解析正文并重切：字节 → bronze.doc_text → silver.doc_chunk |
| `verify-parse` | DoD：解析与切片（平台解析/端到端 + 模型切片断言） |
| `verify-anchor` | DoD：证据锚点（双向覆盖 / resolved 有判别力 / locator 结构受控 / 跨实现取证） |
| `index` | 建两路索引：silver.doc_chunk → idx.chunk_lexical + idx.chunk_embedding（语料没变就空转） |
| `index-force` | 强制重建索引（改了抽取/规范化逻辑 / 换了编码器之后用） |
| `index-stats` | 看索引批次账：哪批 ready、从哪版数据建的、多少块、用的哪个编码器 |
| `index-keep` | 看有没有残留的索引备份表（m17 崩在清空和放回之间时会有） |
| `index-restore` | 把 idx.keep_* 备份放回真表并清理（只有 m17 没走完时才需要） |
| `verify-index` | DoD：词法索引（opclass 对 / 中文查得到 / 代码查得准 / 可重建 / 与数据配对） |
| `api` | 起 API 服务（默认 127.0.0.1:8000；PORT=xxxx 换端口） |
| `verify-rag` | DoD：RAG 骨架（五字段非空 / 引用可回溯 / 无锚点拒答 / 降级≠拒答 / 幂等只生效一次 / G1 链通） |
| `verify-vector` | DoD：向量索引（维度/HNSW 参数 / 两路对齐 / 跨进程确定性 / 换模型=新批次 / 1 万条基线） |
| `verify-hybrid` | DoD：RRF 融合（不凭空造 / 两路都中优先 / 噪声门槛 / 顺序无关 / 门槛依据） |
| `verify-rebuild` | DoD：索引可重建（真清空 idx.* 再重灌，检索结果必须逐条一致 —— B14） |
| `verify-release` | DoD：发布控制面（缺评测证据拒发 / 假证据也拒 / 跨仓配对 / 改指针不重启即生效） |
| `verify-eval` | DoD：评测 runner（三态判分 / 未标注不进分母 / 引用对得上 / 拒答能区分 / 落库可引用） |
| `verify-ledger` | DoD：请求台账 + 坏例回捞（快照带得住 / 回放真在比 / 捞取幂等 / 指标分母说得清） |
| `verify-gate` | DoD：回归门（坏配置 ≠ 门禁没过 / 没法比是第三种状态 / 阴跌要拦 / 阈值真在起作用） |
| `verify-trace` | DoD：埋点（三段 span 结构 / 父子关系 / trace_id 全链路 / 降级≠ERROR / 无 SDK 退化） |
| `verify-labelkit` | DoD：标注辅助（fill 是文本手术不吞注释 / 拒写不存在锚点 / 同文副本整组） |
| `verify-retire` | DoD：退役清单（退役真的不进索引 / 可撤销 / 只扫测试源 / 理由必填） |
| `verify-observability` | DoD：可观测性基础（/metrics / 业务 gauge / 日志脱敏 / 告警路由） |
| `verify-fixture` | DoD：夹具层（回放缺了要响 / record 复用不覆盖 / 键跟着输入变 / 后缀只在报告口径） |
| `verify-rollback` | DoD：还原（两个读者一起动 / 三件套 / 单门改会被抓到 / 拒绝不留半成品） |
| `verify-release-state` | DoD：发布态自洽（自称的版本真的存在 / 链条闭合 / 悬空会被抓到 / 复原不多做） |
| `verify-checklist` | DoD：上线清单两层分离（判定层是纯函数 / 每个分支都构造得出来 / 取数失败≠通过） |
| `verify-recycle` | DoD：索引批次回收（plan 只读 / 删干净 / 账留痕 / 没有可回目标时整批不删） |
| `verify-refgc` | DoD：引用回收（分类是纯函数 / keep 按源分组 / 证据挡住 / 真删只删计划里的） |
| `verify-split` | DoD：dev/holdout 切分与融合调优（切分声明式 / holdout 不许调参 / 门槛作用域 / 单路能拒答） |
| `verify-judge` | DoD：生成侧判定机制（默认关不变 / 灰区判据 / 无能力不冒充 / 预算 / fail-open / 不带引用拒答） |
| `verify-query` | DoD：MPP 查询服务（提交 SQL / 异步结果 / 目录接口 / DDL 拒绝） |
| `tune` | 调融合参数：make tune [GRID=quick\|full] |
| `eval-split` | 按切分跑评测：make eval-split SPLIT=dev [MODE=hybrid] |
| `svc-rollback` | 服务回滚：ROLLBACK=check\|list\|history\|to <id>\|align-data\|restore\|writers（窗口体检：谁可能在写） |
| `data-files` | 数据文件校验：逐个 HEAD manifest 声明的 parquet（JSON=1 看全结构） |
| `recycle` | 回收索引批次：make recycle RECYCLE=plan\|apply [KEEP=1] [BEFORE=2026-12-07T07:00] |
| `refgc` | 引用回收：make refgc REFGC=plan\|apply\|audit [KEEP=20] [BEFORE=...] [TIER=safe\|aged] |
| `tablegc` | 空壳物理表清理：默认只读；APPLY=1 才删 |
| `alert-test` | 告警通道自检：真发一条假告警。没配=退 2，发失败=退 1，发出去了=退 0 |
| `gate` | 跑回归门：make gate [MODE=hybrid] [K=n 覆盖] [BASELINE=eval_xxx] [JSON=1] [RECORD=1] |
| `ledger` | 看三个新指标：make ledger [ORIGIN=api] [WINDOW=7 days] |
| `badcases` | 看还没处理的坏例（按严重度倒序） |
| `replay` | 回放一次检索：make replay TID=<trace_id> |
| `sweep` | 按规则扫一遍台账捞坏例：make sweep [ORIGIN=api] |
| `purge-verify` | 清掉 verify 来源的台账（api 拒清） |
| `refresh-index` | 回归开头重建索引（不写退役记录：探针隔离已由 serving 闸负责） |
| `prune-verify` | 探针批次只留最新 3 批（不会碰 serving: true 的源） |
| `eval` | 跑一遍评测：make eval [GOLDEN=path] [MODE=hybrid] [K=n 覆盖] [PUB=1] [RECORD=1] [REAL=1] |
| `label` | 列出未标注 case 的候选锚点（不改文件）：make label [CASE=e-001] [K=5] |
| `label-check` | 标注体检：锚点在不在当前批次 / 同文副本填全没 |
| `label-pick` | 写入标注：make label-pick CASE=e-001 ANCHORS=anc_xxx[,anc_yyy] |
| `corpus-check` | 语料体检：谁贡献了多少块 / 同文最多几份 / 退役挡了多少 |
| `retire` | 预览要退役的同文副本：make retire [KEEP=1]；加 APPLY=1 才写库 |
| `retire-list` | 看退役清单 |
| `retire-undo` | 撤销退役：make retire-undo ASSET=doc_xxx（下次 make index 生效） |
| `retire-gc` | 清空转的退役记录（作用在 serving:false 源上的）；加 APPLY=1 才删 |
| `release` | 生成 manifest（六组件齐 + 评测证据 + 红线，任一不过就拒绝并说明理由） |
| `release-current` | 看服务此刻认为自己在跑哪一版 |
| `release-switch` | 切换/回滚到某一版：make release-switch REL=rel_xxx BY=你的名字 |
| `checklist` | 上线检查清单：每项都带判据与证据，三态 ok / warn / blocked |
| `dagster-home` | 准备 DAGSTER_HOME：把 dagster.yaml / workspace.yaml 软链进去（幂等，不覆盖本地运行态） |
| `dagster` | 起 Dagster UI：看 asset 图 / run 历史（默认 http://localhost:3000） |
| `dagster-ui` | 起 Dagster UI（仅 webserver；与常驻容器 daemon 搭配，不重复启 daemon） |
| `dagster-daemon` | 起 dagster-daemon：跑 schedule 与 run 队列（不开 UI，另开一个终端） |
| `daemon-status` | 调度活着没：查 PG 里的心跳与 tick，不看进程名 |
| `daemon-up` | 起编排层常驻服务（容器，restart: unless-stopped；改了依赖要 --build） |
| `daemon-down` | 停掉常驻服务（手动 stop 之后不会被自动拉回来，这是刻意的） |
| `daemon-restart` | 重启常驻服务（改完 definitions / 配置后用；代码是挂载的，不用重建镜像） |
| `daemon-logs` | 跟常驻服务的日志 |
| `schedule-off` | 关掉定时（状态改成 STOPPED，daemon 重新起来也不会跑） |
| `schedule-on` | 重新打开定时 |
| `orchestrate` | 跑一次编排链（raw → bronze → silver）：make orchestrate [SRC=seed_verify] [FULL=1] |
| `orchestrate-flex` | 跑一次 flex 业务线（镜像 → Spark 当前态） |
| `verify-orchestration` | DoD：依赖真 / 落库即触发 / 失败不下传 / 空转被拦住 / 传播不重算 |
| `verify-multi` | DoD：多源（共存不覆盖/水位隔离/缺省按源/跨源同内容不互吃/下游不改 SQL） |
| `verify-record` | DoD：加一张表（结构/门禁/业务键幂等/bronze 对齐/旧表不动） |
| `verify-record-silver` | DoD：记录事实表（平台生命周期 fixture + 模型当前态口径） |
| `verify-state` | DoD：state 介质（在 PG 的独立库/跨进程记得住/双向权限边界/不混库） |
| `verify-run-storage` | DoD：run storage 在 PG / CLI 的 run 进库 / 本地 SQLite 已退休 / 四向权限 |
| `verify-schedule` | DoD：定时真会跑（定义/配置不退化/心跳进 PG/tick 产生 run/asset 集合对/不改坏数据） |
| `verify-isolation` | DoD：回归不改变生产状态（数据版本退得回去 / ready 翻得回去 / 收尾一致） |
| `verify-retry-alert` | DoD：失败之后会怎样（重试真发生/失败产告警/成功不产/webhook 真发出/通道挂了不炸） |
| `verify-daemon` | DoD：常驻真常驻（容器在跑/kill 后自己回来/心跳进 PG/容器没退回 SQLite） |
| `race-probe` | 取证（不是 DoD）：多个 plan 同时跑会怎样；跑在 state 克隆库上，不碰真库 |
| `verify` | 四十项 DoD 都跑（含 SLOW=1 / EVAL=1 两笔慢账）；跑完把生产状态退回去 |
| `verify-quick` | 日常回归：服务层十几项（跳过 dagster 四兄弟 / 全量重建 / 1 万条基准） |
| `runtime-image` | 构建 contexta-runtime 运行时镜像：make runtime-image [TAG=latest] |
| `runtime-image-push` | 推送 contexta-runtime 到 GHCR：make runtime-image-push TAG=latest |
| `tag` | 给 main 打 tag（回滚前 / 发版 / 想回看某点）：make tag NAME=release_2026_12_03 |
| `refs` | 列出所有 branch / tag |
| `refs-log` | 看 commit log：make refs-log 或 make refs-log N=20 |
| `rollback` | ⚠️ 分支级回退（该分支全表生效）：make rollback HASH=<hash> YES=1 |
| `refs-delete` | 删引用：make refs-delete KIND=tag NAME=old_tag |
| `logs` | 跟一个服务的日志：make logs s=nessie |
| `down` | 停容器（保留数据卷） |
| `clean` | 停容器 + 删数据卷（⚠️ 数据全没） |
