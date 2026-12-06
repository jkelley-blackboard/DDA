#!/usr/bin/env python3
"""Build explorer/dda-data.json, the data file behind the DDA Schema Explorer page.

The page (explorer/index.html) is published as a Claude artifact. It can't fetch
from GitHub, so it carries its own copy of the schema and SQL library in this
file. Rebuild it whenever the schema or sql_library/ changes, then republish the
artifact (see .claude/skills/refresh-explorer/SKILL.md).

The data comes from the MCP server's own loaders (mcp_server/src/dda_schema_mcp),
so the page's database labels, resolved foreign-key edges and "tables used" per
script match what the server returns. Those modules are standard library only.

Runs automatically:
  - from tools/update_schema.py, after a schema update
  - from .github/workflows/build-explorer-data.yml, on pushes that change
    sql_library/, schema.json or this script

It also writes explorer/dist/index.html, the page ready to publish: a copy of
explorer/index.html with the maintainer's contact details filled in: an email
and a Slack user ID (for a "direct message on Slack" link). They come from the
DDA_EXPLORER_CONTACT_EMAIL / DDA_EXPLORER_CONTACT_SLACK environment variables or
from explorer/contact.local.json ({"email": "...", "slack": "U..."}), which is
.gitignored, so they never reach the public repo. With neither, the page points
people to GitHub issues instead.

Usage (from the repo root):
  python tools/build_explorer_data.py           # write explorer/dda-data.json and explorer/dist/index.html
  python tools/build_explorer_data.py --check   # exit 1 if the committed file is stale

Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "explorer" / "dda-data.json"
PAGE = REPO / "explorer" / "index.html"
DIST_PAGE = REPO / "explorer" / "dist" / "index.html"
CONTACT_FILE = REPO / "explorer" / "contact.local.json"
# Lines in index.html replaced at publish time, keyed by contact.local.json field.
CONTACT_MARKERS = {"email": "const CONTACT_EMAIL = '';", "slack": "const CONTACT_SLACK = '';"}
SERVER_SRC = REPO / "mcp_server" / "src"


def _column(c: dict) -> dict:
    # Short keys keep the file around 1.2 MB; index.html reads the same names.
    out = {"n": c["name"], "t": c["type"]}
    if not c.get("nullable", True):
        out["nn"] = 1
    if c.get("default") not in (None, ""):
        out["df"] = c["default"]
    if c.get("value_constraint"):
        out["vc"] = c["value_constraint"]
    if c.get("description"):
        out["d"] = c["description"]
    return out


def build() -> str:
    # Imported here, not at the top: schema_data picks the newest
    # docs/schema-*/ folder when it is first imported, and update_schema.py
    # calls this only after the new folder is in place.
    sys.path.insert(0, str(SERVER_SRC))
    from dda_schema_mcp import schema_data, sql_library

    data = schema_data._data
    tables = [
        {
            "s": t["schema"],
            "n": t["table"],
            "d": t.get("description") or "",
            "db": schema_data._database(t["schema"]),
            "pk": (t.get("primary_key") or {}).get("columns") or [],
            "ix": [[i["name"], i["columns"]] for i in t.get("indexes") or []],
            "c": [_column(c) for c in t["columns"]],
        }
        for t in schema_data._tables
    ]
    # [from_schema, from_table, from_column, to_schema, to_table, to_schema_candidates, cross_database, to_column]
    edges = [
        [e["from_schema"], e["from_table"], e["from_column"], e["to_schema"], e["to_table"],
         e.get("to_schema_candidates") or [], 1 if e.get("cross_database") else 0, e["to_column"]]
        for e in schema_data._edges
    ]
    payload = {
        "version": data["schema_version"],
        "generated": data["generated_at"],
        "anchors": data["anchor_tables"],
        "hints": data["database_hints"],
        "tables": tables,
        "edges": edges,
        "sql": [{"p": s["path"], "d": s["description"], "t": s["tables"], "x": s["text"]} for s in sql_library._scripts],
    }
    return json.dumps(payload, separators=(",", ":")) + "\n"


def contact() -> dict:
    local = json.loads(CONTACT_FILE.read_text(encoding="utf-8")) if CONTACT_FILE.is_file() else {}
    return {
        key: (os.environ.get(f"DDA_EXPLORER_CONTACT_{key.upper()}") or local.get(key) or "").strip()
        for key in CONTACT_MARKERS
    }


def write_page() -> tuple[Path, dict]:
    """Write explorer/dist/index.html with the contact details filled in. Returns the path and the details used."""
    html = PAGE.read_text(encoding="utf-8")
    details = contact()
    for key, marker in CONTACT_MARKERS.items():
        if html.count(marker) != 1:
            sys.exit(f"{PAGE.relative_to(REPO)} must contain exactly one line: {marker}")
        if details[key]:
            name = marker.split("=")[0].strip()
            html = html.replace(marker, f"{name} = {json.dumps(details[key])};")
    DIST_PAGE.parent.mkdir(parents=True, exist_ok=True)
    DIST_PAGE.write_text(html, encoding="utf-8", newline="\n")
    return DIST_PAGE, details


def write() -> Path:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build(), encoding="utf-8", newline="\n")
    return OUT


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="Exit 1 if explorer/dda-data.json is out of date.")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    fresh = build()
    if args.check:
        current = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
        if current != fresh:
            sys.exit(f"{OUT.relative_to(REPO)} is out of date: run python tools/build_explorer_data.py")
        print(f"{OUT.relative_to(REPO)} is up to date.")
        return

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(fresh, encoding="utf-8", newline="\n")
    page, details = write_page()
    who = ", ".join(f"{k}: {v}" for k, v in details.items() if v) or "none set: the page will point to GitHub issues"
    print(f"Wrote {page.relative_to(REPO)} (contact {who})")
    d = json.loads(fresh)
    print(f"Wrote {OUT.relative_to(REPO)}: schema {d['version']}, {len(d['tables'])} tables, "
          f"{len(d['edges'])} joins, {len(d['sql'])} scripts, {len(fresh) / 1048576:.1f} MB")


if __name__ == "__main__":
    main()
