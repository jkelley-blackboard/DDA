"""Search and read the repo's sql_library/ scripts.

Plain functions, no MCP: server.py wires them up as tools, as it does for
schema_data. The scripts are loaded once at startup, like schema.json.
"""

import os
import re
from pathlib import Path

from .schema_data import BUNDLED, REPO_ROOT, _by_name
from .text_match import matches, matches_name, query_words

# Same lookup order as schema.json: environment variable, then the repo, then
# the copy bundled at build time (see schema_data.py).
LIBRARY_PATH = Path(
    os.environ.get("DDA_SQL_LIBRARY_PATH")
    or next((p for p in (REPO_ROOT / "sql_library", BUNDLED / "sql_library") if p.is_dir()), REPO_ROOT / "sql_library")
)

# Table names after FROM or JOIN, with an optional schema prefix
# (public.users). Matched against the known schema so CTE names, aliases and
# function calls such as generate_series() drop out.
_TABLE_REF = re.compile(r"\b(?:from|join)\s+(?:[a-z_][a-z0-9_]*\.)?([a-z_][a-z0-9_]*)", re.IGNORECASE)


def _description(text: str) -> str | None:
    """The script's first non-blank line, if it is a -- comment. Same rule as
    tools/build_sql_index.py, which builds the index in sql_library/README.md."""
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("--"):
            return stripped.lstrip("-").strip() or None
        return None
    return None


def _tables_used(text: str) -> list[str]:
    found = {m.group(1).lower() for m in _TABLE_REF.finditer(text)}
    return sorted(name for name in found if name in _by_name)


def _load() -> list[dict]:
    scripts = []
    if not LIBRARY_PATH.is_dir():
        return scripts
    for path in sorted(LIBRARY_PATH.rglob("*.sql"), key=lambda p: p.as_posix().lower()):
        text = path.read_text(encoding="utf-8", errors="replace")
        scripts.append(
            {
                "path": path.relative_to(LIBRARY_PATH).as_posix(),
                "description": _description(text),
                "tables": _tables_used(text),
                "text": text,
            }
        )
    return scripts


_scripts = _load()
_by_path = {s["path"].lower(): s for s in _scripts}

_MATCH_RANK = {"table": 0, "name_or_description": 1, "body": 2}


def _summary(script: dict) -> dict:
    return {"path": script["path"], "description": script["description"], "tables": script["tables"]}


def find_sql_examples(query: str | None = None, table: str | None = None, limit: int = 10) -> dict:
    words = query_words(query)
    # A query that names a table ("gradebook main" or "gradebook_main") matches
    # scripts that use it.
    q_table = "_".join(words)
    t = (table or "").lower().strip()

    results = []
    for script in _scripts:
        if t and t not in script["tables"]:
            continue
        if not words:
            matched_in = "table"
        elif q_table in script["tables"]:
            matched_in = "table"
        elif matches_name(words, script["path"]) or matches(words, script["description"]):
            matched_in = "name_or_description"
        elif matches(words, script["text"]):
            matched_in = "body"
        else:
            continue
        results.append({**_summary(script), "matched_in": matched_in})

    results.sort(key=lambda r: _MATCH_RANK[r["matched_in"]])
    return {
        "query": query,
        "table": table,
        "script_count": len(_scripts),
        "match_count": len(results),
        "results": results[:limit],
    }


def get_sql_example(path: str) -> dict:
    # Look the path up in what was loaded rather than opening it, so a path
    # outside sql_library/ (../../secrets) can never be read.
    script = _by_path.get(path.replace("\\", "/").lower())
    if script is None:
        return {"error": f"No script '{path}' in the SQL library; use find_sql_examples to list them"}
    return {**_summary(script), "sql": script["text"]}
