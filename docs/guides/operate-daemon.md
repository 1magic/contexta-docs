# 运行常驻服务（daemon）

编排层常驻服务跑在容器里（`restart: unless-stopped`），负责整点调度与 run 队列。
**判断它活着看心跳，不看进程名。**

## 日常命令

```bash
make daemon-up        # 起容器常驻服务（restart: unless-stopped）
make daemon-down      # 停；手动 stop 之后不会被自动拉回来（刻意的）
make daemon-restart   # 改完 definitions / 配置后用（代码是挂载的，不用重建镜像）
make daemon-status    # 查 PG 里的心跳与 tick
make daemon-logs      # 跟日志
make schedule-off     # 关掉定时（状态改 STOPPED，重启也不会跑）
make schedule-on      # 重新打开定时
```

为什么不能 `ps | grep dagster`：`dagster dev` 自带一个 daemon，手工起的另一个
长得一模一样；两个还会**同一个整点 tick 两次**。所以：

!!! warning "daemon 二选一"
    容器里的 `dagster-daemon` 与 `make dagster` 起的前台 daemon 不能同时开。
    想看 UI：先 `make daemon-down`，看完 `make daemon-up`。

`make dagster-daemon` 是前台排障用的，同样别和容器那个同时开。

## 容器不读 `.env`

这是本项目反复踩的坑（坑 87 / 89 / 92）：宿主机 `make` 会读 `infra/.env`，
但容器里没有。凡是容器内的 run 要用的变量，都必须在
`docker-compose.yml` 的 `dagster-daemon.environment` 里**显式透传**，包括但不限于：

| 变量 | 说明 |
| --- | --- |
| `DAGSTER_PG_HOST` | 容器里必须是 `host.docker.internal` |
| `TRINO_HOST` / `CONTEXTA_TRINO_HOST` | 两个仓各读一个，容器里两个都要配 |
| `CONTEXTA_EMBEDDING_MODEL` | 漏了会让容器里的 mock 批次顶掉真模型批次 |
| `CONTEXTA_ALERT_WEBHOOK` / `_FORMAT` | 漏了「配了但发不出去」 |
| `CONTEXTA_SPARK_*` | Spark 作业提交（local / k8s）相关 |

改完 compose 后 `make daemon-up`（必要时 `--build`）。

## 手动触发与排障

手动跑一次完整链路（宿主机，较慢）：

```bash
make orchestrate SRC=seed_verify
```

容器里 launch job 要用 `-f`、不能用 `-m`（`workspace.yaml` 用的是 `python_file`，
location 名是 `definitions`）：

```bash
docker exec -w /ctx/data-platform ctx-dagster-daemon \
  dagster job launch -f /ctx/data-platform/orchestration/definitions.py -j ingest_all
```

用 `-m` 会「入队成功」但 daemon 报 `DagsterCodeLocationNotFoundError` ——
入队成功和跑得起来是两件事。

## 失败与告警

- 三类 asset 都挂了重试：最多 3 次机会、30s 封顶；失败 run 产生一条带 failing step
  与原因的告警（落 `.dagster/alerts/failures.jsonl`，可推 webhook），成功 run 不发。
- 通道挂了不抛异常也不丢记录。
- 自检：`make alert-test` —— **没配退 2 / 发失败退 1 / 成功退 0**，三个退出码分开。

告警配置：

```bash
CONTEXTA_ALERT_WEBHOOK=
CONTEXTA_ALERT_FORMAT=
```

## 验收

`make verify-daemon`（容器在跑 / 打死自动回来 / 人为停不擅自起来 / 心跳进 PG）、
`make verify-schedule`、`make verify-retry-alert`、`make verify-run-storage`
（run storage 在 PG `dagster` 库，本地 SQLite 已退休）。
