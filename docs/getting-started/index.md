# 快速开始

按顺序走三步，每一步都有可验收的输出。

| 步骤 | 页面 | 你会得到 |
| --- | --- | --- |
| 1 | [安装](installation.md) | Docker 栈 + Python 环境 + PG 迁移完成 |
| 2 | [五分钟上手](quickstart.md) | `make health` 全绿，知道五个现成界面在哪 |
| 3 | [第一条链路](first-pipeline.md) | 文档 → 接入 → 解析 → 索引 → 带引用的回答 |

栈的细节（端口、数据卷、测试栈与默认栈并存）见[本地栈](local-stack.md)。

走通之后，用完整案例学怎么亲手新增一张表：
[数据模型开发：从 0 到 1](model-development.md)（需求 → 开发 → 测试 → 提交 → CI → 发布）。

前置：Docker / Compose、Python 3.12、`make`、`git`、能拉取镜像的网络。

整个工作区用一份 Makefile 编排，命令都在 `data-platform/infra/` 下执行，
或在任意目录用 `make -C data-platform/infra <目标>`。

!!! warning "daemon 二选一"
    容器里的 `dagster-daemon` 与 `make dagster` 起的前台 daemon 不能同时开，
    否则同一个整点会被 tick 两次。

## 还没准备好环境？

先看[安装](installation.md)。路径推导不对时，`make where` 会告诉你缺哪一项。
