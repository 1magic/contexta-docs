# contexta-docs

Contexta 的文档站，基于 MkDocs Material 构建，发布到 GitHub Pages。

它只维护**解释与组织**：安装、教程、概念、指南、参考索引。
代码与权威数据仍在两个独立仓：

- [`1magic/contexta-data-model`](https://github.com/1magic/contexta-data-model)
- [`1magic/contexta-data-platform`](https://github.com/1magic/contexta-data-platform)

## 本地运行

```bash
make serve     # http://127.0.0.1:8000
make build     # 严格构建到 site/
make sync      # 从 ../Contexta 同步权威文件、重新生成参考页
```

首次运行会创建 `.venv` 并安装依赖。

## 目录

```text
docs/
├─ index.md              概览
├─ getting-started/      安装、上手、第一条链路、模型开发 0→1
├─ concepts/             为什么（架构 / 分层 / 接入 / 变换 / 检索 / 发布 / 评测 / 观测）
├─ guides/               任务（加源 / 加表 / 换编码器 / 迁移 / daemon / 排障）
├─ reference/            查（API / make 目标 / 环境变量 / 表清单 / 契约 / 术语）
├─ decisions/            ADR 索引 + 同步的 ADR 全文
├─ migration/            旧平台迁移（概览 + 盘点表）
├─ design-notes/         原 README / USAGE / EMBEDDING_SWITCH 归档
└─ contributing/         文档约定
```

## 内容所有权

| 内容 | 权威来源 | 进入方式 |
| --- | --- | --- |
| 表清单、契约、ADR | `contexta-data-platform` | `make sync` |
| Makefile、`.env`、USAGE | `contexta-data-platform` | `make sync` |
| 迁移盘点 | 工作区 `migration/` | `make sync` |
| API | `serve/api.py` OpenAPI | `make sync` |
| 安装 / 教程 / 概念 / 指南 / 术语 | 本仓 | 手写 |

生成 / 同步页的文件头带来源与 commit，不要手改。

## 脚本

- `scripts/sync.py`：同步表清单、契约摘要、ADR、设计笔记、迁移、环境变量（相对链接改写为 GitHub 地址）。
- `scripts/gen_make_targets.py`：从 `data-platform/infra/Makefile` 的 `##` 注释生成 111 个目标。
- `scripts/gen_openapi.py`：从 FastAPI 应用导出接口与 Schema。
