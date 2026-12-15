# 贡献

## 文档怎么组织

本站采用 [Diátaxis](https://diataxis.fr/) 四象限：

| 类型 | 回答 | 放在 |
| --- | --- | --- |
| 教程 | 第一次怎么走通 | `getting-started/` |
| 解释 | 为什么这样设计 | `concepts/` |
| 指南 | 某个任务怎么做 | `guides/` |
| 参考 | 字段、命令、接口是什么 | `reference/` |

一篇文档只回答一个象限的问题；需要跨象限时用链接。

## 内容所有权

- 表清单、契约、ADR：改在 `contexta-data-platform`（ADR 0014 起）。
- Makefile、`.env`、USAGE：改在 `contexta-data-platform`。
- 迁移盘点：改在工作区 `migration/`。
- 本站只改解释与组织；权威文件通过同步 / 生成进入，不手抄。

## 新增一个页面

1. 在对应目录建 `.md`，写清标题与单一职责；
2. 在 `mkdocs.yml` 的 `nav:` 里加一行；章节首页用 `index.md` 作为分组入口；
3. 需要跨页引用时用相对链接（`../concepts/xxx.md`）；
4. 跑 `make build`（`--strict`，警告即失败）；
5. 生成 / 同步页（`reference/`、`decisions/adr/`、`design-notes/`、`migration/`）
   **不要手改**，改源文件后跑 `make sync`。

## 本地开发

```bash
make serve      # http://127.0.0.1:8000（可用 .venv/bin/mkdocs serve -a 127.0.0.1:8100 换端口）
make build      # 严格构建到 site/
make sync       # 从 ../Contexta 同步权威文件并重新生成参考页
```

`make sync` 默认读取同级工作区 `../Contexta`；可用环境变量
`CONTEXTA_WORKSPACE` / `DATA_MODEL` / `DATA_PLATFORM` / `MIGRATION` 覆盖。
生成 OpenAPI 需要能 import `serve.api` 的 Python，默认用
`../Contexta/.venv/bin/python`，可用 `CONTEXTA_PYTHON` 覆盖。

`make build` 使用 `--strict`，警告即失败；提交前必须通过。

## 提交约定

- 一个提交只做一件事：新增页面、重组导航、修链接分开。
- 生成页不要手改；改生成脚本。
- 同步脚本改动后，同时提交重新生成的页面。
