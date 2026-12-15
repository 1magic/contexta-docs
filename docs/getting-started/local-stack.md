# 本地栈

本地有两套可并存的栈：**默认栈**（生产语义）与**测试栈**。它们用同一份代码、
同一个 SQLMesh 项目、同一套模型，只换连接与数据卷。

## 默认栈

```bash
cd data-platform/infra
make up
make health
```

| 服务 | 容器 | 宿主端口 | 作用 |
| --- | --- | --- | --- |
| PostgreSQL | `ctx-postgres` | 5432 | 业务表、索引、SQLMesh state、Dagster run storage |
| MinIO | `ctx-minio` | 9000 / 9001 | Iceberg 数据文件与 landing 桶 |
| Nessie | `ctx-nessie` | 19120 | Iceberg 目录（branch / tag / commit） |
| Trino | `ctx-trino` | 8080 | 查询与写入网关 |
| Dagster daemon | `ctx-dagster-daemon` | — | 整点调度与 run 队列 |
| `pg-init` / `minio-init` | — | — | 一次性初始化，跑完退出 |

数据在命名卷里：`make down` 只停容器、**保留数据**；`make clean` 会
`down -v`，**数据全没**。

## 测试栈

```bash
cp data-platform/infra/.env.test.example data-platform/infra/.env.test
docker compose -f data-platform/infra/docker-compose.yml \
  --env-file data-platform/infra/.env.test -p contexta-test up -d
```

端口全部与默认栈错开：

| 端口 | 默认栈 | 测试栈 |
| --- | --- | --- |
| Postgres | 5432 | 5433 |
| MinIO API / Console | 9000 / 9001 | 9100 / 9101 |
| Nessie | 19120 | 19121 |
| Trino | 8080 | 8081 |
| 容器前缀 | `ctx-` | `ctx-test-` |
| 桶 | `contexta` / `contexta-landing` | `contexta-test` / `contexta-test-landing` |

两个设计点：

- **端口错开不是「为了同时跑才存在」**：它让「跑错栈」变成 `Connection refused`，
  而不是悄悄连上另一套并写进去。即使只起一套也别改成一样。
- **桶必须换**：两个 catalog 指向同一批 S3 路径会互相把对方的文件当孤儿删掉。

两套可以同时运行（同一个脚本要在两边各跑一遍时）。停测试栈：

```bash
docker compose -f data-platform/infra/docker-compose.yml \
  --env-file data-platform/infra/.env.test -p contexta-test down
```

> `.env.test.example` 里提到的 `make up STACK=test` / `make stack` 在当前 Makefile
> 中还没有对应实现（实测没有 `STACK` 变量与 `stack` 目标）；以上面的 compose
> 命令为准。`make health` 也只检查默认栈。

## 五个现成界面

没有自研前端；对外只有 JSON API。界面都是组件自带的：

| 界面 | 地址 | 怎么起 |
| --- | --- | --- |
| Swagger | <http://127.0.0.1:8000/docs> | `make api` |
| Dagster UI | <http://localhost:3000> | `make dagster` |
| Trino UI | <http://localhost:8080> | 随 `make up` 起 |
| MinIO Console | <http://localhost:9001> | 随 `make up` 起（`minioadmin` / `minioadmin`） |
| Nessie UI | <http://localhost:19120> | 随 `make up` 起 |

!!! warning "Dagster daemon 二选一"
    容器里的 `ctx-dagster-daemon` 与 `make dagster` 自带的前台 daemon 不能同时开，
    否则同一个整点会被 tick 两次。看 UI 前先 `make daemon-down`，看完再 `make daemon-up`。

## 日常命令

```bash
make ps                 # 容器状态
make health             # 四项连通性（默认栈）
make logs s=nessie      # 跟某个服务日志
make down               # 停容器，保留数据
make clean              # 停容器 + 删卷（⚠️ 数据全没）
```

API 是宿主机进程（`make api`，默认 127.0.0.1:8000），不是 compose 服务；
Dagster UI 也只在 `make dagster` 时占用 3000。
