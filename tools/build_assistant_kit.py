#!/usr/bin/env python3
"""Build the knowledge files for a DDA assistant (a Claude project or a Custom GPT).

Writes three Markdown files to assistant_kit/knowledge/, rebuilt from the repo:

  dda-schema.md        every table: description, database, columns (type, nullability,
                       default, allowed values, description), primary key, foreign keys
  dda-guides.md        every committed docs/ page, with site-relative links made absolute
  dda-sql-library.md   every sql_library/ script, with its description and the tables it uses

Markdown rather than schema.json because the assistants search uploaded files in
chunks, and a section per table keeps each table's details together in one chunk.

The folder is .gitignored: rebuild it after each schema update, then re-upload the
files. Setup steps are in assistant_kit/README.md.

Usage (from the repo root):
  python tools/build_assistant_kit.py

Standard library only. Needs git on PATH.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "assistant_kit" / "knowledge"
SITE = "https://jkelley-blackboard.github.io/DDA"
RAW = "https://raw.githubusercontent.com/jkelley-blackboard/DDA/main"

# Same pattern as mcp_server/src/dda_schema_mcp/sql_library.py.
TABLE_REF = re.compile(r"\b(?:from|join)\s+(?:[a-z_][a-z0-9_]*\.)?([a-z_][a-z0-9_]*)", re.IGNORECASE)


def git_files(*patterns: str) -> list[str]:
    result = subprocess.run(
        ["git", "-C", str(REPO), "ls-files", *patterns], capture_output=True, text=True, check=True
    )
    return result.stdout.split()


def version_key(path: Path) -> tuple:
    return tuple(int(x) for x in path.parent.parent.name.removeprefix("schema-").split("."))


def load_schema() -> dict:
    paths = sorted((REPO / "docs").glob("schema-*/schema/schema.json"), key=version_key)
    if not paths:
        sys.exit("No docs/schema-*/schema/schema.json found.")
    return json.loads(paths[-1].read_text(encoding="utf-8"))


def database_of(schema: dict, group: str) -> str:
    hint = schema["database_hints"].get(group) or ""
    return "primary database" if hint.startswith("Primary database") else f"separate database ({group})"


def column_line(col: dict) -> str:
    facts = [col["type"] or "unknown type", "null" if col["nullable"] else "not null"]
    if col.get("default") is not None:
        facts.append(f"default {col['default']}")
    if col.get("value_constraint"):
        facts.append("values " + ", ".join(col["value_constraint"]["values"]))
    line = f"- `{col['name']}`: {'; '.join(facts)}."
    if col.get("description"):
        line += " " + " ".join(col["description"].split())
    return line


def build_schema(schema: dict) -> str:
    out = [
        f"# DDA schema reference, release {schema['schema_version']}",
        "",
        "Every table in the Blackboard LMS database as exposed by Direct Data Access (DDA), from "
        "Blackboard's published schema package. Each table is one section, headed by its name. "
        "All tables are in the PostgreSQL `public` schema; the group in each heading is the vendor "
        "documentation's folder, which tells you which database the table lives in.",
        "",
        "## Databases",
        "",
    ]
    for group in sorted(schema["database_hints"]):
        out.append(f"- `{group}`: {schema['database_hints'][group]}")
    out.append("")

    tables = sorted(schema["tables"], key=lambda t: (t["table"].lower(), t["schema"]))
    for t in tables:
        out += [f"## Table {t['table']} (group {t['schema']}, {database_of(schema, t['schema'])})", ""]
        if t.get("description"):
            out += [" ".join(t["description"].split()), ""]
        if t.get("primary_key"):
            out += [f"Primary key: {', '.join(t['primary_key']['columns'])}", ""]
        out.append("Columns:")
        out += [column_line(c) for c in t["columns"]]
        fks = [
            f"- {', '.join(fk['columns'])} references {fk['referenced_table']}"
            + (f".{fk['referenced_column']}" if fk.get("referenced_column") else "")
            for fk in t["foreign_keys"]
            if fk.get("referenced_table")
        ]
        if fks:
            out += ["", "Foreign keys:"] + fks
        out.append("")
    return "\n".join(out)


def strip_front_matter(text: str) -> tuple[str | None, str]:
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
    if not match:
        return None, text
    title = re.search(r"^title:\s*(.+)$", match.group(1), re.MULTILINE)
    return (title.group(1).strip() if title else None), text[match.end():]


def absolute_links(text: str) -> str:
    # [label](page.md) and [label](page.md#anchor) -> the published page on the site.
    return re.sub(
        r"\]\((?!https?:|#|mailto:)([^)\s]+?)\.md(#[^)\s]*)?\)",
        lambda m: f"]({SITE}/{m.group(1)}.html{m.group(2) or ''})",
        text,
    )


def build_guides() -> str:
    out = [
        "# DDA guides",
        "",
        f"Every page of the Blackboard DDA Resource Guide ({SITE}/), one section per page.",
        "",
    ]
    # Top-level pages only: not the generated docs/schema-<version>/ folders.
    pages = [p for p in git_files("docs/*.md") if p.count("/") == 1]
    for rel in sorted(pages):
        title, body = strip_front_matter((REPO / rel).read_text(encoding="utf-8"))
        body = re.sub(r"^\[← Back to Overview\]\(index\.md\)\s*$", "", body, flags=re.MULTILINE)
        body = body.split("\n---\n\nThis is a supplemental community resource.")[0]
        # The page's own top heading repeats its title: use it as the title when the
        # front matter has none, and drop it so the section isn't headed twice.
        h1 = re.search(r"^# (.+)$", body, re.MULTILINE)
        if h1:
            title = title or h1.group(1).strip()
            body = body[: h1.start()] + body[h1.end():]
        # Demote the remaining headings one level so each page stays one section.
        body = re.sub(r"^(#{1,5}) ", r"#\1 ", body, flags=re.MULTILINE)
        name = Path(rel).stem
        url = f"{SITE}/" if name == "index" else f"{SITE}/{name}.html"
        out += [f"## {title or name}", "", f"Source: {url}", "", absolute_links(body).strip(), ""]
    return "\n".join(out)


def build_sql_library(table_names: set[str]) -> str:
    out = [
        "# DDA SQL library",
        "",
        "Tested reporting scripts from the Blackboard DDA Resource Guide. Each script keeps "
        "institution-specific values (course IDs, dates, usernames) as commented-out examples to "
        "adjust before running.",
        "",
    ]
    for rel in sorted(git_files("sql_library/*.sql"), key=str.lower):
        text = (REPO / rel).read_text(encoding="utf-8", errors="replace")
        first = next((line.strip() for line in text.splitlines() if line.strip()), "")
        description = first.lstrip("-").strip() if first.startswith("--") else ""
        used = sorted({m.group(1).lower() for m in TABLE_REF.finditer(text)} & table_names)
        out += [
            f"## Script {rel.removeprefix('sql_library/')}",
            "",
            f"Description: {description}",
            f"Tables used: {', '.join(used) or 'none from the documented schema'}",
            f"Source: {RAW}/{rel}",
            "",
            "```sql",
            text.strip(),
            "```",
            "",
        ]
    return "\n".join(out)


def main() -> None:
    schema = load_schema()
    OUT.mkdir(parents=True, exist_ok=True)
    files = {
        "dda-schema.md": build_schema(schema),
        "dda-guides.md": build_guides(),
        "dda-sql-library.md": build_sql_library({t["table"].lower() for t in schema["tables"]}),
    }
    for name, text in files.items():
        path = OUT / name
        path.write_text(text + "\n", encoding="utf-8", newline="\n")
        print(f"{path.relative_to(REPO).as_posix()}: {len(text.encode('utf-8')) / 1024:,.0f} KB")
    print(f"Schema release {schema['schema_version']}. Upload these files, then see assistant_kit/README.md.")


if __name__ == "__main__":
    main()
