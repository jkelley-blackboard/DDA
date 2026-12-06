# dda-schema-mcp

An MCP (Model Context Protocol) server exposing read-only lookup tools over the Blackboard DDA Postgres schema — search tables, look up columns/types/constraints, and trace foreign-key relationships, without needing a live database connection or credentials.

It serves the `schema.json` in the repo's current `docs/schema-<version>/schema/` folder, generated from the vendor's schema HTML by [`tools/build_schema_json.py`](../tools/build_schema_json.py). The version is picked up automatically, so it follows the repo when [`tools/update_schema.py`](../tools/update_schema.py) moves to a new release. To serve a different file, set `DDA_SCHEMA_JSON_PATH`.

**Scope:** schema lookup only. This server does not connect to a live DDA database and needs no credentials — it's safe to run against just the data already committed to this repo. Live-database scripts (`tools/dda_query.ps1`, `tools/dda_schema_introspect.ps1/.sql`) are separate, stay local/`.gitignore`d, and are not part of this server.

## Install without cloning the repo

Most MCP clients can start the server straight from GitHub with [`uv`](https://docs.astral.sh/uv/)'s `uvx`, which downloads, builds and runs it in one step:

```
uvx --from "git+https://github.com/jkelley-blackboard/DDA#subdirectory=mcp_server" dda-schema-mcp
```

The build bundles the schema and the SQL library from the repo into the package (see [`hatch_build.py`](hatch_build.py)), so the server needs no clone and no network once installed. `uvx` caches the build: add `--refresh` to pick up a newer schema release.

Configuration for common clients:

- **Claude Code:** `claude mcp add dda-schema -- uvx --from "git+https://github.com/jkelley-blackboard/DDA#subdirectory=mcp_server" dda-schema-mcp`
- **Claude Desktop, Cursor, VS Code and most others:** add this to the client's MCP configuration (`claude_desktop_config.json`, `.cursor/mcp.json`, or `.vscode/mcp.json`, where the top-level key is `servers` instead of `mcpServers`):

```json
{
  "mcpServers": {
    "dda-schema": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/jkelley-blackboard/DDA#subdirectory=mcp_server", "dda-schema-mcp"]
    }
  }
}
```

Without `uv`, `pipx run --spec "git+https://github.com/jkelley-blackboard/DDA#subdirectory=mcp_server" dda-schema-mcp` does the same.

AI tools that don't support MCP can read the site's [`llms.txt`](https://jkelley-blackboard.github.io/DDA/llms.txt) instead, which links the same schema JSON and SQL library.

## Setup for development

```
cd mcp_server
pip install -e .
```

An editable install reads `docs/` and `sql_library/` from the repo directly, so changes show up without reinstalling. (`uv` works too if you have it, `uv sync`, but isn't required.)

## Tools

| Tool | Purpose |
|---|---|
| `list_schemas()` | Vendor schema-folder groups, per-group table counts, and which physical DDA database each group's tables actually live in. Call this first. |
| `list_tables(schema=None, common_only=False, limit=100, offset=0)` | Lightweight table summaries, optionally filtered/paginated. |
| `get_table(table, schema=None)` | Full detail for one table: columns, types, constraints, enum values, PK/FK, indexes. |
| `search_tables(query, limit=30)` | Search across table/column names and descriptions. Spaces, `-` and `_` are interchangeable; names match the query as a phrase, descriptions match when every word appears in any order. Each result lists the columns that matched. |
| `find_sql_examples(query=None, table=None, limit=10)` | Search the scripts in [`sql_library/`](../sql_library/README.md) by the tables they use, their name and description, or their SQL text, with the same separator-insensitive matching (`auto zero` finds `auto_zero_analysis.sql`). Returns summaries. |
| `get_sql_example(path)` | The full SQL of one script, by the path `find_sql_examples` returned. Only scripts in `sql_library/` can be read. |
| `get_relationships(table, schema=None, direction="both")` | FK edges touching a table, incoming and/or outgoing. `direction` must be `outgoing`, `incoming` or `both`. Each edge gives the join columns (`from_column` and `to_column`, usually `pk1`), names the group on both ends and is flagged `cross_database` when it crosses into a separate DDA database. |

Every tool is marked read-only (`readOnlyHint`), idempotent and closed-world (`openWorldHint: false`), since all of them only read files committed to this repo.

**Server instructions:** when a client connects, the server sends a short briefing (`INSTRUCTIONS` in `server.py`) with the rules that apply to every DDA query: SELECT only, UTC timestamps, the five databases and `dblink`, date-filtering `activity_accumulator`, and `LEFT JOIN` for optional tables. Keep it in step with the DDA Environment Notes in the repo's `CLAUDE.md`.

The SQL library is read from `sql_library/` at startup; set `DDA_SQL_LIBRARY_PATH` to use another folder. For both files the server looks first at the environment variable, then at the repo it sits in, then at the copy bundled into the package at build time.

**Ambiguous table names:** 24 table names (including `course_main`, `users`, and `course_users`) exist in more than one schema-folder group — e.g. `course_main` lives under both `as_core` and `stats`. `get_table`/`get_relationships` return `{"ambiguous": true, "candidates": [...]}` instead of guessing when `schema` isn't given for one of these; call again with `schema` set.

**Relationships are matched to the exact copy.** `schema.json`'s top-level `relationships` list has table names only, so the server builds its edges from each table's own `foreign_keys` instead, which know their group. A foreign key's target is resolved to the referencing table's own group first, then to a group in the same database. As a result `stats.course_main` has no relationships (the vendor docs define no foreign keys in the stats database), rather than the primary database's 90 references to `as_core.course_main`.

## Running it

Manual check (opens the MCP Inspector in a browser, no client config needed):

```
mcp dev src/dda_schema_mcp/server.py
```

Point a real MCP client at it — Claude Code:

```
claude mcp add dda-schema -- python -m dda_schema_mcp.server
```

(run from inside `mcp_server/` with its environment active, or use an absolute interpreter path). Claude Desktop: add an equivalent entry to `claude_desktop_config.json`'s `mcpServers` block, with an **absolute** path — relative paths are the most common reason a server silently doesn't show up.

## Testing

```
pytest
```

Two layers: `tests/test_schema_data.py` and `tests/test_sql_library.py` unit-test the plain query functions directly, `tests/test_server.py` exercises the actual tool wiring via an in-memory MCP client session (no subprocess, no live DDA connection).

## Possible follow-ups (not built yet)

- Layering in `docs/key-tables.md`'s hand-written gotchas and join-pattern notes for the handful of tables it covers in depth — it's prose, not structured data, so this needs its own small parser rather than a JSON lookup.
- A live-query tool (see `tools/dda_query.ps1` for the equivalent standalone script) — deliberately out of scope for this server since it would require handling real DDA credentials.
