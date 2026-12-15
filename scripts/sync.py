"""把权威文件从 data-model / data-platform / migration 同步进本仓。

只做「搬运 + 改写链接 + 加来源头」，不修改正文语义。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _util import (  # noqa: E402
    DATA_MODEL,
    DATA_PLATFORM,
    DOCS,
    MIGRATION,
    escape_cell,
    git_head,
    provenance,
    rewrite_links,
    write,
)

DM_COMMIT = git_head(DATA_MODEL)
DP_COMMIT = git_head(DATA_PLATFORM)


def _copy_markdown(src: Path, dst: Path, display: str, commit: str) -> None:
    text = src.read_text(encoding="utf-8")
    write(dst, provenance(display, commit) + rewrite_links(text, src))


def sync_table_catalog() -> None:
    _copy_markdown(
        DATA_PLATFORM / "catalog" / "table-catalog.md",
        DOCS / "reference" / "table-catalog.md",
        "contexta-data-platform/catalog/table-catalog.md",
        DP_COMMIT,
    )


def _schema_rows(name: str, prop: dict, required: bool, depth: int = 0) -> list[tuple[str, str, str, str]]:
    ptype = prop.get("type", "—")
    if isinstance(ptype, list):
        ptype = " / ".join(ptype)
    desc = prop.get("description", "")
    if prop.get("pattern") and not desc:
        desc = f"pattern: `{prop['pattern']}`"
    label = ("  " * depth + name) if depth == 0 else f"`{name}`"
    rows = [(f"`{name}`" if depth == 0 else f"&nbsp;&nbsp;`{name}`", ptype, "是" if required else "否", desc)]
    sub = prop.get("properties")
    if isinstance(sub, dict):
        sub_req = set(prop.get("required", []))
        for k, v in sub.items():
            rows.extend(_schema_rows(f"{name}.{k}", v, k in sub_req, depth + 1))
    return rows


def sync_contracts() -> None:
    contract_dir = DATA_PLATFORM / "contracts" / "data"
    files = sorted(contract_dir.glob("*.schema.json"))
    out = [provenance("contexta-data-platform/contracts/data/*.schema.json", DP_COMMIT)]
    out.append("# 契约（JSON Schema）\n\n")
    out.append(
        "接入作业用这些 schema 做门禁：没过契约的对象不会进 raw，"
        "失败字段路径写进 `gov.contract_violation`。契约改动 = 改契约，按 ADR / 表清单流程走。\n\n"
    )
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        title = data.get("title") or path.name.replace(".schema.json", "")
        version = (data.get("$id") or "").split("/")[-1]
        out.append(f"## `{title}`\n\n")
        if data.get("description"):
            out.append(f"{data['description']}\n\n")
        required = set(data.get("required", []))
        props = data.get("properties", {})
        out.append("| 字段 | 类型 | 必填 | 说明 |\n| --- | --- | --- | --- |\n")
        for key, prop in props.items():
            for name, ptype, req, desc in _schema_rows(key, prop, key in required):
                out.append(f"| {name} | {escape_cell(ptype)} | {req} | {escape_cell(desc)} |\n")
        out.append("\n")
    write(DOCS / "reference" / "contracts.md", "".join(out))


def _adr_title_status(path: Path) -> tuple[str, str]:
    text = path.read_text(encoding="utf-8")
    title = path.stem
    for line in text.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
            break
    status = "已采纳"
    m = re.search(r"状态\*{0,2}\s*[:：]\s*([^\n（(]+)", text)
    if m:
        status = m.group(1).strip().strip("*").strip()
    return title, status


def sync_adrs() -> None:
    adr_dir = DATA_PLATFORM / "docs" / "adr"
    rows = []
    for path in sorted(adr_dir.glob("*.md")):
        dst = DOCS / "decisions" / "adr" / path.name
        _copy_markdown(path, dst, f"contexta-data-platform/docs/adr/{path.name}", DP_COMMIT)
        number = path.name.split("-", 1)[0]
        title, status = _adr_title_status(path)
        rows.append((number, title, status, f"adr/{path.name}"))

    out = [
        "# 决策记录（ADR）\n\n",
        "ADR 原文在 [`contexta-data-platform/docs/adr`](https://github.com/1magic/contexta-data-platform/tree/main/docs/adr)，",
        "本页与子页由 `scripts/sync.py` 自动同步（见每页来源头）。\n\n",
        "历史决策不改写；推翻或修订时新增一篇 ADR，并在旧文标 superseded。\n\n",
        "| 编号 | 标题 | 状态 | 原文 |\n| --- | --- | --- | --- |\n",
    ]
    for number, title, status, link in rows:
        out.append(f"| {number} | [{escape_cell(title)}]({link}) | {status} | [本地]({link}) |\n")
    out.append(
        "\n## 怎么读 ADR\n\n"
        "每篇的结构固定：背景 → 决策（D1、D2…）→ 代价/判据。带编号的决策点是可引用的，"
        "概念页与指南在涉及取舍时直接链回对应 ADR，而不是复述。\n"
    )
    write(DOCS / "decisions" / "index.md", "".join(out))


def sync_design_notes() -> None:
    mapping = [
        (DATA_PLATFORM / "infra" / "README.md", "workspace-manual.md",
         "contexta-data-platform/infra/README.md", DP_COMMIT),
        (DATA_PLATFORM / "infra" / "USAGE.md", "usage.md",
         "contexta-data-platform/infra/USAGE.md", DP_COMMIT),
        (DATA_PLATFORM / "infra" / "EMBEDDING_SWITCH.md", "embedding-switch.md",
         "contexta-data-platform/infra/EMBEDDING_SWITCH.md", DP_COMMIT),
    ]
    rows = []
    for src, name, display, commit in mapping:
        if not src.exists():
            continue
        _copy_markdown(src, DOCS / "design-notes" / name, display, commit)
        rows.append((display, name))

    out = [
        "# 设计笔记（归档）\n\n",
        "这里保留原文档的完整正文，作为「为什么」与踩坑史的第一手记录。",
        "原文不删除、不手改；归档时在文件头加来源与 commit。\n\n",
        "| 原文 | 站内页 | 说明 |\n| --- | --- | --- |\n",
    ]
    notes = {
        "workspace-manual.md": "工作区手册：坑、取舍、设计理由（长文）",
        "usage.md": "使用手册：入口、参数、预期输出",
        "embedding-switch.md": "换编码器会一起失效的量",
    }
    for display, name in rows:
        out.append(f"| `{display}` | [{name}]({name}) | {notes.get(name, '')} |\n")
    out.append(
        "\n## 为什么单独保留\n\n"
        "概念页是**提炼后的结论**，会随认知更新；设计笔记是**当时的证据**，不应被重写。"
        "两者冲突时，以当前代码与回归结果为准，并回写概念页。\n"
    )
    write(DOCS / "design-notes" / "index.md", "".join(out))


def sync_migration() -> None:
    readme = MIGRATION / "README.md"
    if readme.exists():
        _copy_markdown(readme, DOCS / "migration" / "overview.md", "migration/README.md", "workspace")
    rows = []
    inv_dir = MIGRATION / "inventory"
    if inv_dir.is_dir():
        for path in sorted(inv_dir.glob("*.md")):
            dst = DOCS / "migration" / "inventory" / path.name
            _copy_markdown(path, dst, f"migration/inventory/{path.name}", "workspace")
            rows.append((path.stem, f"inventory/{path.name}"))

    out = [
        "# 迁移\n\n",
        "`migration/` 不属于任何一个代码仓，放在工作区根，作为迁移参照物；迁移完成后可整体归档。"
        "本页与子页由 `scripts/sync.py` 从工作区同步。\n\n",
        "## 盘点表\n\n",
    ]
    if rows:
        out.append("| 盘点表 | 页面 |\n| --- | --- |\n")
        for stem, link in rows:
            out.append(f"| `{stem}` | [查看]({link}) |\n")
    else:
        out.append("尚未发现 `migration/inventory/*.md`。\n")
    out.append(
        "\n## 迁移策略\n\n"
        "- 分解为独立切片，先端到端落地一片，其余旧产出作为冻结输入。\n"
        "- 不维护按环境复制的脚本；同一套变换按连接 / 环境参数化，在各环境分别运行。\n"
        "- 目标变换引擎是 Spark；Spark SQL 保持 Spark SQL，只换存储与编排"
        "（Delta→Iceberg、平台调度→Dagster）。\n"
    )
    if readme.exists():
        out.append("\n原文：[migration/README.md](overview.md)\n")
    write(DOCS / "migration" / "index.md", "".join(out))


def _parse_env(path: Path) -> list[tuple[str, str, str]]:
    rows = []
    comments: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        if line.strip().startswith("#"):
            c = line.strip().lstrip("#").strip()
            comments.append(c)
            continue
        if not line.strip():
            comments = []
            continue
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", line.strip())
        if not m:
            comments = []
            continue
        key, value = m.group(1), m.group(2).strip()
        desc = " ".join(comments).strip()
        rows.append((key, value, desc))
        comments = []
    return rows


def sync_env_vars() -> None:
    sources = [
        ("contexta-data-platform/infra/.env.example", DATA_PLATFORM / "infra" / ".env.example", DP_COMMIT),
        ("contexta-data-model/.env.example", DATA_MODEL / ".env.example", DM_COMMIT),
    ]
    out = [
        "# 环境变量\n\n",
        "> 本页由 `scripts/sync.py` 从两侧 `.env.example` 生成，勿手改。\n\n",
        "`.env` 不进版本库。真实凭据放本地 `.env` 或环境变量；"
        "业务库连接串用 `CONTEXTA_CRED_<REF>_*` 约定（见[接入](../concepts/ingestion.md)）。\n\n",
    ]
    for display, path, commit in sources:
        if not path.exists():
            continue
        rows = _parse_env(path)
        out.append(f"## `{display}` @ `{commit}`\n\n")
        out.append("| 变量 | 示例 / 默认 | 说明 |\n| --- | --- | --- |\n")
        for key, value, desc in rows:
            out.append(
                f"| `{key}` | `{escape_cell(value) or '（空）'}` | {escape_cell(desc)} |\n"
            )
        out.append("\n")
    write(DOCS / "reference" / "env-vars.md", "".join(out))


def main() -> int:
    print("同步权威文档 ...")
    sync_table_catalog()
    sync_contracts()
    sync_adrs()
    sync_design_notes()
    sync_migration()
    sync_env_vars()
    print("完成。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
