# 安装

目标：一台干净的开发机 → 本地栈起来、Python 环境就绪、PG 表建好。

## 前置

| 依赖 | 说明 |
| --- | --- |
| Docker + Docker Compose | 起 PG、MinIO、Nessie、Trino 和常驻 `dagster-daemon` |
| Python 3.12 | 在工作区根建 `.venv`，两个仓共用 |
| `make`、`git` | 命令入口与版本管理 |
| 网络 | 首次构建镜像、下载 Python 依赖 |

## 1. 准备 `.env`

```bash
cd /path/to/Contexta
cp data-platform/infra/.env.example data-platform/infra/.env
```

- `.env` 不进版本库；`.env.example` 里只有开发默认值。
- 缺文件时 `make up` 会自动复制一份，但先复制更直观。

## 2. 建 Python 环境

```bash
cd data-platform/infra
make env
```

`make env` 做三件事：在工作区根建 `.venv`、升级 pip、安装 `infra/requirements-dev.txt`。
两个仓共用这一个解释器。

路径推导不对时先跑：

```bash
make where
```

它打印 `INFRA` / `PLATFORM` / `CTX` / `DATA_MODEL` / `PY`，并标出哪些不存在。

## 3. 起栈

```bash
make up
```

四个地基容器 + 一个常驻服务：

| 容器 | 作用 | 端口 |
| --- | --- | --- |
| `ctx-postgres` | PostgreSQL：业务表、检索索引、SQLMesh state、Dagster run storage | 5432 |
| `ctx-minio` | 对象存储：Iceberg 数据文件与 landing 桶 | 9000 / 9001 |
| `ctx-nessie` | Iceberg 目录：branch / tag / commit | 19120 |
| `ctx-trino` | SQL 查询引擎 | 8080 |
| `ctx-dagster-daemon` | 常驻调度：整点触发接入与变换 | — |

`ctx-pg-init`、`ctx-minio-init` 是一次性初始化容器，跑完即退出。

Trino 首次起来要 30–60 秒。

## 4. 建 PG 表

```bash
make migrate
```

只有 `data-platform` 能跑 DDL。迁移幂等，重复执行安全。

## 5. 验收

```bash
make health
```

四项：容器状态、Nessie config、MinIO 桶、Trino `SELECT 1`。
有一项红就先修它，后面的命令都依赖这四样。

## 端口

| 端口 | 服务 | 界面 |
| --- | --- | --- |
| 5432 | Postgres | — |
| 9000 / 9001 | MinIO API / Console | <http://localhost:9001> |
| 19120 | Nessie | <http://localhost:19120> |
| 8080 | Trino | <http://localhost:8080> |
| 8000 | Contexta API（`make api`） | <http://127.0.0.1:8000/docs> |
| 3000 | Dagster UI（`make dagster`） | <http://localhost:3000> |

## 常见问题

| 症状 | 先看 | 常见原因 |
| --- | --- | --- |
| `make health` 有红 | 对应那一项的输出 | 容器没起 / 端口被占 |
| 找不到 data-model | `make where` | 两个仓没有并排 checkout |
| Trino 起不来 | `docker compose logs trino` | 内存不足 / 镜像没拉全 |
| 定时任务和手动 UI 互相踩 | `make daemon-status` | 两个 daemon 同时开，同一整点 tick 两次 |

命令都在 `data-platform/infra/` 下执行；也可以在任意目录用
`make -C data-platform/infra <目标>`。
