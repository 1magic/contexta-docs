# 参考

查事实的地方。生成 / 同步的页面文件头带「自动生成」与来源 commit，**不要手改**；
改源文件后跑 `make sync`。

| 页面 | 内容 | 方式 |
| --- | --- | --- |
| [API](api.md) | 全部 FastAPI 接口、参数与 Schema | 生成（OpenAPI） |
| [make 目标](make-targets.md) | 111 个 target 与一行说明 | 生成（Makefile `##`） |
| [环境变量](env-vars.md) | 两侧 `.env.example` 的变量与缺省 | 生成 |
| [表清单](table-catalog.md) | Iceberg 与 PG 两侧表清单（契约冻结） | 同步 |
| [契约](contracts.md) | `doc_asset` / `ticket_event` 的 JSON Schema 摘要 | 同步生成 |
| [术语表](glossary.md) | 文中反复出现的名词 | 手写 |

## 行的约定

- **生成**：从 Makefile / OpenAPI / `.env.example` 直接产出，不允许手改。
- **同步**：原文在代码仓，脚本搬运并改写成站内页 / GitHub 链接。
- **手写**：只在本站维护的索引、术语与解释。
