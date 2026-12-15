<!-- 自动生成，勿手改：由 scripts/ 从源文件同步 -->
> 来源：`migration/README.md` @ `workspace`。本页自动生成，请改源文件后重跑 `make sync`。

# 迁移输入（不属于任何一个仓）

放在工作区根 `Contexta/`，因为：

- 它不是 `data-model` 的声明，也不是 `data-platform` 的运行时；
- 两个仓都是独立 git 仓，旧平台脚本不该进它们的版本库；
- 这里的文件是**迁移参照物**，迁移完成后可以整体归档或删除。

## 放什么

```
migration/
├─ sources/business_db/    业务库表结构（CREATE TABLE）、行数、脱敏样例、字段说明
├─ sources/dataops/       自建平台的 SQL 脚本（原样，不要改）
├─ sources/dataworks/      DataWorks 节点 SQL + 依赖 + 调度 + 参数
├─ inventory/              盘点表（按下面的模板填）
├─ baseline/               旧平台产出基线（对拍用）
└─ connection.example.env  连接串模板（只有占位，不含真值）
```

## 凭据：不要写进这个目录

真实连接串放 **`data-platform/infra/.env`**，用 `credential_ref` 的命名：

```bash
CONTEXTA_CRED_BIZ_TEST_DSN=postgresql://reader:...@host:5432/db
# 或
CONTEXTA_CRED_BIZ_TEST_DSN=mysql://reader:...@host:3306/db
```

只临时跑一次的话，直接 `export` 到当前 shell 也行。这个目录里的
`connection.example.env` 只保留字段名，不填真值。

## 命名约定

| 资产 | 命名 |
|---|---|
| 业务库表结构 | `<schema>.<table>.schema.sql` |
| 业务库样例（脱敏） | `<schema>.<table>.sample.csv` |
| 自建平台脚本 | `<脚本名>.sql`（原样） |
| DataWorks 节点 | `<节点名>.sql` + `<节点名>.deps.json` + `<节点名>.params.md` |
| 基线 | `baseline/<domain>/<table>.<batch>.exports` |

## 先填三张盘点表

- `inventory/db_tables.md`
- `inventory/dataops.md`
- `inventory/dataworks_nodes.md`

填完这三张，我就能选定 P1 的纵向切片并开始落文件。
