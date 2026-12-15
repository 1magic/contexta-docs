from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_WORKSPACE = ROOT.parent / "Contexta"
WORKSPACE = Path(os.environ.get("CONTEXTA_WORKSPACE", DEFAULT_WORKSPACE)).resolve()

DATA_MODEL = Path(os.environ.get("DATA_MODEL", WORKSPACE / "data-model")).resolve()
DATA_PLATFORM = Path(os.environ.get("DATA_PLATFORM", WORKSPACE / "data-platform")).resolve()
MIGRATION = Path(os.environ.get("MIGRATION", WORKSPACE / "migration")).resolve()

DOCS = ROOT / "docs"

REPOS = (
    (DATA_MODEL, "contexta-data-model"),
    (DATA_PLATFORM, "contexta-data-platform"),
)
GITHUB_BASE = "https://github.com/1magic"


def git_head(repo: Path) -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
        return out.stdout.strip()
    except Exception:
        return "unknown"


def provenance(display: str, commit: str) -> str:
    return (
        "<!-- 自动生成，勿手改：由 scripts/ 从源文件同步 -->\n"
        f"> 来源：`{display}` @ `{commit}`。本页自动生成，请改源文件后重跑 `make sync`。\n\n"
    )


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(f"  wrote {path.relative_to(ROOT)}")


_LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)\s]+)(\s+\"[^\"]*\")?\)")


def _github_url(resolved: Path) -> str | None:
    for base, name in REPOS:
        try:
            rel = resolved.relative_to(base)
        except ValueError:
            continue
        return f"{GITHUB_BASE}/{name}/blob/main/{rel.as_posix()}"
    return None


def rewrite_links(text: str, source: Path) -> str:
    """把同步进来的 markdown 里的相对链接改写成 GitHub 绝对链接。

    解析不到仓库内的（例如工作区根的 migration/）退化为普通文字，
    避免 mkdocs --strict 报坏链。
    """

    def repl(match: re.Match[str]) -> str:
        label, target, suffix = match.group(1), match.group(2), match.group(3) or ""
        if (
            "://" in target
            or target.startswith("#")
            or target.startswith("/")
            or target.startswith("mailto:")
        ):
            return match.group(0)
        path_part, _, anchor = target.partition("#")
        if not path_part:
            return match.group(0)
        resolved = (source.parent / path_part).resolve()
        url = _github_url(resolved)
        if url is None:
            return label
        return f"[{label}]({url}{'#' + anchor if anchor else ''}{suffix})"

    return _LINK_RE.sub(repl, text)


def escape_cell(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")
