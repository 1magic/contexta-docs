"""从 FastAPI 应用导出 OpenAPI，生成接口参考页。

需要能 import `serve.api` 的 Python（默认用工作区 <Contexta>/.venv/bin/python，
可用 CONTEXTA_PYTHON 覆盖）。找不到时保留现有生成页并返回 0。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _util import (  # noqa: E402
    DATA_PLATFORM,
    DOCS,
    WORKSPACE,
    escape_cell,
    git_head,
    provenance,
    write,
)

HTTP_METHODS = ("get", "post", "put", "patch", "delete")


def _python() -> Path:
    candidate = Path(os.environ.get("CONTEXTA_PYTHON", WORKSPACE / ".venv" / "bin" / "python"))
    return candidate


def _load_openapi() -> dict | None:
    py = _python()
    if not py.exists():
        print(f"  跳过 OpenAPI：找不到 {py}（设 CONTEXTA_PYTHON 可指定）", file=sys.stderr)
        return None
    code = (
        "import json, sys\n"
        f"sys.path.insert(0, {str(DATA_PLATFORM)!r})\n"
        "import serve.api as a\n"
        "print(json.dumps(a.app.openapi(), ensure_ascii=False))\n"
    )
    try:
        out = subprocess.run(
            [str(py), "-c", code],
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(out.stdout)
    except Exception as e:  # noqa: BLE001
        print(f"  跳过 OpenAPI：{e}", file=sys.stderr)
        if getattr(e, "stderr", None):
            print(e.stderr.strip()[:500], file=sys.stderr)
        return None


def _schema_type(schema: dict) -> str:
    if not schema:
        return "—"
    if "$ref" in schema:
        return schema["$ref"].rsplit("/", 1)[-1]
    t = schema.get("type", "—")
    if isinstance(t, list):
        t = " / ".join(t)
    if "anyOf" in schema:
        return " / ".join(_schema_type(s) for s in schema["anyOf"])
    if "items" in schema:
        return f"array<{_schema_type(schema['items'])}>"
    return str(t)


def _render_endpoint(path: str, method: str, spec: dict) -> list[str]:
    out = [f"## `{method.upper()} {path}`\n\n"]
    summary = spec.get("summary") or spec.get("operationId") or ""
    if summary:
        out.append(f"**{summary}**\n\n")
    desc = (spec.get("description") or "").strip()
    if desc:
        out.append(desc + "\n\n")
    params = spec.get("parameters", [])
    if params:
        out.append("| 参数 | 位置 | 必填 | 类型 | 说明 |\n| --- | --- | --- | --- | --- |\n")
        for p in params:
            out.append(
                f"| `{p.get('name')}` | {p.get('in')} | {'是' if p.get('required') else '否'} "
                f"| {escape_cell(_schema_type(p.get('schema', {})))} | {escape_cell(p.get('description', ''))} |\n"
            )
        out.append("\n")

    body = spec.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema")
    if body:
        ref = body.get("$ref")
        if ref:
            name = ref.rsplit("/", 1)[-1]
            out.append(f"请求体：`{name}`（字段见本页末尾的 Schema）。\n\n")
        else:
            props = body.get("properties", {})
            required = set(body.get("required", []))
            if props:
                out.append("| 请求体字段 | 类型 | 必填 |\n| --- | --- | --- |\n")
                for k, v in props.items():
                    out.append(
                        f"| `{k}` | {escape_cell(_schema_type(v))} | {'是' if k in required else '否'} |\n"
                    )
                out.append("\n")

    responses = spec.get("responses", {})
    if responses:
        out.append("响应：\n\n")
        for code, r in sorted(responses.items()):
            out.append(f"- `{code}` — {r.get('description', '').strip()}\n")
        out.append("\n")
    return out


def _render_schema(name: str, schema: dict) -> list[str]:
    out = [f"### `{name}`\n\n"]
    if schema.get("description"):
        out.append(schema["description"].strip() + "\n\n")
    props = schema.get("properties", {})
    required = set(schema.get("required", []))
    if props:
        out.append("| 字段 | 类型 | 必填 | 说明 |\n| --- | --- | --- | --- |\n")
        for k, v in props.items():
            out.append(
                f"| `{k}` | {escape_cell(_schema_type(v))} | {'是' if k in required else '否'} "
                f"| {escape_cell(v.get('description', ''))} |\n"
            )
        out.append("\n")
    return out


def main() -> int:
    spec = _load_openapi()
    if spec is None:
        return 0
    commit = git_head(DATA_PLATFORM)
    info = spec.get("info", {})
    out = [
        provenance("contexta-data-platform/serve/api.py（OpenAPI）", commit),
        f"# API（{info.get('title', 'Contexta API')}）\n\n",
        (info.get("description") or "").strip() + "\n\n" if info.get("description") else "",
        "本地起服务后可用 Swagger 交互：`make api` → "
        "<http://127.0.0.1:8000/docs>。\n\n",
    ]
    paths = spec.get("paths", {})
    for path in sorted(paths):
        for method in HTTP_METHODS:
            if method in paths[path]:
                out.extend(_render_endpoint(path, method, paths[path][method]))

    schemas = (spec.get("components", {}).get("schemas") or {})
    if schemas:
        out.append("## Schema\n\n")
        for name in sorted(schemas):
            out.extend(_render_schema(name, schemas[name]))

    write(DOCS / "reference" / "api.md", "".join(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
