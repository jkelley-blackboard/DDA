import json
import os
from pathlib import Path

from .text_match import matches, matches_name, name_closeness, query_words

# Where the data comes from, in order:
#   1. DDA_SCHEMA_JSON_PATH / DDA_SQL_LIBRARY_PATH, if set.
#   2. The repo this package sits in (a clone, or pip install -e), so edits to
#      docs/ and sql_library/ show up without reinstalling.
#   3. The copy bundled into the package at build time by hatch_build.py, for an
#      install from GitHub with no clone (uvx --from git+https://...).
REPO_ROOT = Path(__file__).resolve().parents[3]
BUNDLED = Path(__file__).resolve().parent / "_bundled"


# The repo holds one docs/schema-<version>/ folder at a time, and
# tools/update_schema.py swaps it out on each release. Pick the newest
# (numerically, so 4001.10.0 beats 4001.2.0) rather than pinning a version.
def _default_schema_path() -> Path:
    candidates = sorted(
        (REPO_ROOT / "docs").glob("schema-*/schema/schema.json"),
        key=lambda p: tuple(int(x) for x in p.parent.parent.name.replace("schema-", "").split(".")),
    )
    if candidates:
        return candidates[-1]
    if (BUNDLED / "schema.json").is_file():
        return BUNDLED / "schema.json"
    raise FileNotFoundError("No docs/schema-*/schema/schema.json or bundled schema.json found; set DDA_SCHEMA_JSON_PATH.")


SCHEMA_PATH = Path(os.environ.get("DDA_SCHEMA_JSON_PATH") or _default_schema_path())

_data = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
_tables = _data["tables"]

# 24 table names (including 3 of the 4 anchor tables) exist in more than one
# schema-folder group - e.g. course_main lives under both "as_core" and
# "stats". A bare-name lookup is genuinely ambiguous for exactly the tables
# people look up most, so every name-based lookup goes through this index
# and _resolve() below rather than assuming the first match is the right one.
_by_name: dict[str, list[dict]] = {}
for _t in _tables:
    _by_name.setdefault(_t["table"].lower(), []).append(_t)


def _database(schema: str) -> str:
    """Which physical DDA database a schema-folder group lives in: "primary" for
    everything a standard connection sees, otherwise the group's own name (stats
    and admin are separate databases, reachable only through dblink)."""
    hint = _data["database_hints"].get(schema) or ""
    return "primary" if hint.startswith("Primary database") else schema


def _target_schema(from_schema: str, to_table: str | None) -> tuple[str | None, list[str]]:
    """Resolve which group an FK's referenced table is in. A foreign key only ever
    names the table, so prefer the referencing table's own group, then any group in
    the same database. Returns (schema, []) when that settles it, or (None,
    candidate_schemas) when it doesn't."""
    if not to_table:
        return None, []
    candidates = [t["schema"] for t in _by_name.get(to_table.lower(), [])]
    if from_schema in candidates:
        return from_schema, []
    same_db = [s for s in candidates if _database(s) == _database(from_schema)]
    pool = same_db or candidates
    if len(pool) == 1:
        return pool[0], []
    return None, pool


def _to_column(fk: dict, from_column: str, target: dict | None) -> str:
    """The referenced column a foreign-key column joins to. Most keys reference pk1.
    A single-column key names its referenced column (or leaves it out for pk1). The
    vendor schema names at most one referenced column for a multi-column key, so each
    of its columns joins to the same-named column of the referenced table when there
    is one (rubric_link.version to rubric.version), otherwise to pk1."""
    if len(fk["columns"]) == 1:
        return fk.get("referenced_column") or "pk1"
    if from_column == fk.get("referenced_column"):
        return from_column
    if target and any(c["name"] == from_column for c in target["columns"]):
        return from_column
    return "pk1"


# schema.json's top-level "relationships" list carries table names only, so for a
# name that exists in two groups (users in as_core and in stats) it can't say which
# copy an edge belongs to. Build the edges from each table's own foreign keys, which
# do know their group, and resolve the referenced group with _target_schema().
_edges: list[dict] = []
for _t in _tables:
    for _fk in _t["foreign_keys"]:
        _to_schema, _to_candidates = _target_schema(_t["schema"], _fk["referenced_table"])
        _target = next(
            (x for x in _by_name.get((_fk["referenced_table"] or "").lower(), [])
             if x["schema"] == (_to_schema or (_to_candidates or [None])[0])),
            None,
        )
        for _col in _fk["columns"]:
            _edge = {
                "from_schema": _t["schema"],
                "from_table": _t["table"],
                "from_column": _col,
                "to_schema": _to_schema,
                "to_table": _fk["referenced_table"],
                "to_column": _to_column(_fk, _col, _target),
            }
            if _to_candidates:
                _edge["to_schema_candidates"] = _to_candidates
            if _to_schema and _database(_to_schema) != _database(_t["schema"]):
                _edge["cross_database"] = True
            _edges.append(_edge)


def list_schemas() -> dict:
    counts = {schema: len(names) for schema, names in _data["schemas"].items()}
    return {
        "schema_version": _data["schema_version"],
        "generated_at": _data["generated_at"],
        "table_count": _data["table_count"],
        "anchor_tables": _data["anchor_tables"],
        "schemas": [
            {
                "name": schema,
                "table_count": count,
                "database_hint": _data["database_hints"].get(schema),
            }
            for schema, count in sorted(counts.items())
        ],
    }


def _resolve(table: str, schema: str | None):
    """Returns (table_dict, None) on an unambiguous match, (None, ambiguous_payload) if
    more than one schema-folder has this name and `schema` wasn't given to disambiguate,
    or (None, None) if nothing matches at all."""
    candidates = _by_name.get(table.lower())
    if not candidates:
        return None, None
    if schema is not None:
        schema = schema.lower()
        matches = [t for t in candidates if t["schema"].lower() == schema]
        return (matches[0], None) if matches else (None, None)
    if len(candidates) == 1:
        return candidates[0], None
    return None, {
        "ambiguous": True,
        "table": table,
        "candidates": [
            {"schema": t["schema"], "table": t["table"], "description": t["description"]}
            for t in candidates
        ],
    }


def _not_found(table: str, schema: str | None) -> dict:
    suffix = f" in schema '{schema}'" if schema else ""
    return {"error": f"No table named '{table}' found{suffix}"}


def list_tables(
    schema: str | None = None,
    common_only: bool = False,
    limit: int = 100,
    offset: int = 0,
) -> dict:
    filtered = _tables
    if schema is not None:
        schema_lower = schema.lower()
        filtered = [t for t in filtered if t["schema"].lower() == schema_lower]
    if common_only:
        filtered = [t for t in filtered if t["common_fields"]]

    total = len(filtered)
    page = filtered[offset : offset + limit]
    return {
        "total_count": total,
        "returned_count": len(page),
        "tables": [
            {
                "schema": t["schema"],
                "table": t["table"],
                "description": t["description"],
                "common_fields": t["common_fields"],
                "anchor_distance": t["anchor_distance"],
            }
            for t in page
        ],
    }


def get_table(table: str, schema: str | None = None) -> dict:
    match, ambiguous = _resolve(table, schema)
    if ambiguous:
        return ambiguous
    if match is None:
        return _not_found(table, schema)
    return match


_MATCH_RANK = {"table_name": 0, "column_name": 1, "description": 2, "column_description": 3}


def search_tables(query: str, limit: int = 30) -> dict:
    words = query_words(query)
    if not words:
        return {"query": query, "match_count": 0, "results": []}

    results = []
    for t in _tables:
        name_hits = [c["name"] for c in t["columns"] if matches_name(words, c["name"])]
        description_hits = [c["name"] for c in t["columns"] if matches(words, c.get("description"))]

        if matches_name(words, t["table"]):
            matched_in = "table_name"
        elif name_hits:
            matched_in = "column_name"
        elif matches(words, t.get("description")):
            matched_in = "description"
        elif description_hits:
            matched_in = "column_description"
        else:
            continue

        result = {
            "schema": t["schema"],
            "table": t["table"],
            "matched_in": matched_in,
            "description": t["description"],
        }
        # Name the columns that matched, so a column search says where to look
        # without a get_table call per result.
        matched_columns = name_hits or description_hits
        if matched_columns:
            result["matched_columns"] = matched_columns

        # Within a rank, best name match first: exact, then starts with the query,
        # then contains it, shorter names first. So "users" puts the users table
        # ahead of course_users. Description matches keep their schema order.
        if matched_in == "table_name":
            closeness, length = name_closeness(words, t["table"]), len(t["table"])
        elif matched_in == "column_name":
            closeness, length = min(name_closeness(words, c) for c in name_hits), len(t["table"])
        else:
            closeness, length = 0, 0
        results.append((_MATCH_RANK[matched_in], closeness, length, result))

    results.sort(key=lambda r: r[:3])
    ranked = [r[3] for r in results]
    return {"query": query, "match_count": len(ranked), "results": ranked[:limit]}


DIRECTIONS = ("outgoing", "incoming", "both")


def get_relationships(table: str, schema: str | None = None, direction: str = "both") -> dict:
    if direction not in DIRECTIONS:
        return {"error": f"direction must be one of {', '.join(DIRECTIONS)}; got '{direction}'"}
    match, ambiguous = _resolve(table, schema)
    if ambiguous:
        return ambiguous
    if match is None:
        return _not_found(table, schema)

    name, group = match["table"], match["schema"]
    result = {"schema": group, "table": name}
    if direction in ("outgoing", "both"):
        result["outgoing"] = [e for e in _edges if e["from_schema"] == group and e["from_table"] == name]
    if direction in ("incoming", "both"):
        result["incoming"] = [
            e
            for e in _edges
            if (e["to_table"] or "").lower() == name.lower() and (e["to_schema"] == group or group in e.get("to_schema_candidates", []))
        ]
    return result
