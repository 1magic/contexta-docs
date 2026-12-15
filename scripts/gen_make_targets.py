"""从 data-platform/infra/Makefile 的 `##` 注释生成 make 目标参考页。"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _util import DATA_PLATFORM, DOCS, escape_cell, git_head, provenance, write  # noqa: E402

MAKEFILE = DATA_PLATFORM / "infra" / "Makefile"
TARGET_RE = re.compile(r"^([A-Za-z0-9_.-]+):[^#]*##\s*(.+?)\s*$")


def main() -> int:
    commit = git_head(DATA_PLATFORM)
    rows = []
    for line in MAKEFILE.read_text(encoding="utf-8").splitlines():
        m = TARGET_RE.match(line)
        if m:
            rows.append((m.group(1), m.group(2)))
    out = [
        provenance("contexta-data-platform/infra/Makefile", commit),
        "# make 目标\n\n",
        f"共 {len(rows)} 个带说明的目标。命令都在 `data-platform/infra/` 下执行，"
        "或在任意目录用 `make -C data-platform/infra <目标>`。\n\n",
        "| 目标 | 说明 |\n| --- | --- |\n",
    ]
    for target, desc in rows:
        out.append(f"| `{target}` | {escape_cell(desc)} |\n")
    write(DOCS / "reference" / "make-targets.md", "".join(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
