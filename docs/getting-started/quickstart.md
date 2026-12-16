# 五分钟上手

假设已按[安装](installation.md)完成 `make env / up / migrate`。
这一页只做两件事：确认它活着，知道界面在哪。

## 1. 确认活着

```bash
make health
```

预期输出（容器运行时间会不同）：

```text
[1/4] 容器状态
NAME                 STATUS
ctx-dagster-daemon   Up About a minute
ctx-minio            Up 3 days (healthy)
ctx-nessie           Up 3 days (healthy)
ctx-postgres         Up 3 days (healthy)
ctx-trino            Up 3 days (healthy)

[2/4] Nessie /api/v1/config      OK
[3/4] MinIO 桶                   contexta/  contexta-landing/
[4/4] Trino SELECT 1             1
```

四项有一项红就先修它，别往下走。

## 2. 五个现成界面

没有自研前端；对外只有 JSON API。下面五个界面都是组件自带的：

| 界面 | 地址 | 怎么起 | 能干什么 |
| --- | --- | --- | --- |
| Swagger | <http://127.0.0.1:8000/docs> | `make api` | 手点调接口、看请求 / 响应 |
| Dagster UI | <http://localhost:3000> | `make dagster` | asset 依赖图、run 历史 |
| Trino UI | <http://localhost:8080> | 随 `make up` 起 | 跑 SQL、看查询计划 |
| MinIO Console | <http://localhost:9001> | 随 `make up` 起 | 浏览桶与对象（`minioadmin` / `minioadmin`） |
| Nessie UI | <http://localhost:19120> | 随 `make up` 起 | 浏览 branch / tag / commit |

!!! warning "Dagster daemon 二选一"
    容器里的 `dagster-daemon` 和 `make dagster` 起的前台 daemon 不能同时开，
    否则同一个整点会被 tick 两次。
    只想看 UI 而不停容器 daemon：`make -C data-platform/infra dagster-ui STACK=test`（只起 webserver，不启第二个 daemon）。想看 UI：先 `make daemon-down`，看完 `make daemon-up`。

## 3. 三条最短路径

| 我想…… | 命令 |
| --- | --- |
| 看检索效果 | `make api` → 打开 `/docs` → 调 `/rag/answer` |
| 灌一批文档走完全链路 | `make seed-corpus` → `make ingest SRC=seed_s3_apac` → `make parse` → `make index` |
| 确认系统没退化 | `make verify-quick`（日常）、`make verify`（全量） |

第二条的逐步解释在[第一条链路](first-pipeline.md)。

## 下一步

- 走完整条链路：[第一条链路](first-pipeline.md)
- 为什么这样分层：[概念地图](../concepts/index.md)
- 全部 make 目标：[参考](../reference/index.md)
