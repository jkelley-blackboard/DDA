from typing import Any, Literal

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from . import schema_data, sql_library

# Sent to the client once, when it connects. Clients typically add it to the
# model's context, so it carries the facts that apply to every query rather than
# to one tool.
INSTRUCTIONS = """\
Schema reference for Blackboard Direct Data Access (DDA): a read-only PostgreSQL copy \
of a Blackboard LMS (Learn) database. These tools read committed documentation only; \
they never connect to a database.

When writing SQL for DDA:
- Access is SELECT only. All tables are in the public schema, so no prefix is needed.
- Timestamps are stored in UTC.
- A deployment has five separate databases: primary (courses, users, enrollments, \
grades), _stats (activity history beyond about 180 days), _admin, _cms_doc and _cms \
(Content Collection). A query can join across them only through dblink. list_schemas \
says which database each schema-folder group lives in.
- activity_accumulator is very large: always filter it by a date range.
- Use LEFT JOIN for optional or extended-data tables; an inner join drops rows silently.

Suggested order: search_tables to find tables, get_table for columns, \
get_relationships for joins, and find_sql_examples to start from a tested query \
before writing one from scratch."""

mcp = FastMCP("dda-schema", instructions=INSTRUCTIONS)

# Every tool only reads committed files: it changes nothing, returns the same
# answer for the same input, and reaches nothing outside this repo. Clients use
# these hints to decide, for example, whether to ask before calling a tool.
READ_ONLY = ToolAnnotations(readOnlyHint=True, idempotentHint=True, openWorldHint=False)


@mcp.tool(annotations=READ_ONLY)
def list_schemas() -> dict[str, Any]:
    """List all vendor schema-folder groups in the DDA schema, with per-group table
    counts and a hint about which physical DDA database each group's tables actually
    live in. Call this first to get the lay of the land before searching or looking up
    individual tables."""
    return schema_data.list_schemas()


@mcp.tool(annotations=READ_ONLY)
def list_tables(
    schema: str | None = None,
    common_only: bool = False,
    limit: int = 100,
    offset: int = 0,
) -> dict[str, Any]:
    """List tables with lightweight summaries (not full column detail) - optionally
    filtered to one schema-folder group, or to only tables with at least one of the
    standard "common fields" (pk1, row_status, available_ind, dtcreated, dtmodified,
    batch_uid, data_src_pk1, uuid). Paginated via limit/offset since there are 758
    tables total."""
    return schema_data.list_tables(schema=schema, common_only=common_only, limit=limit, offset=offset)


@mcp.tool(annotations=READ_ONLY)
def get_table(table: str, schema: str | None = None) -> dict[str, Any]:
    """Get full detail for one table by name (case-insensitive): description, columns
    (with types, nullability, defaults, enum value constraints), primary key, foreign
    keys, indexes, which common fields it has, and its FK-graph distance from the core
    anchor tables. Some table names exist in more than one schema-folder group (e.g.
    course_main exists in both "as_core" and "stats") - if the name is ambiguous and
    `schema` isn't given, this returns a list of candidates instead of guessing; call
    again with `schema` set to the one you want."""
    return schema_data.get_table(table, schema=schema)


@mcp.tool(annotations=READ_ONLY)
def search_tables(query: str, limit: int = 30) -> dict[str, Any]:
    """Case-insensitive search across table names, column names, and their
    descriptions. Spaces, hyphens and underscores are interchangeable ("course
    contents" finds course_contents). A name matches when the query appears in it as
    a phrase; a description matches when every query word appears, in any order.
    Within each kind of match, exact names come first, then names starting with the
    query ("users" lists the users table before course_users).
    Results are ranked table-name match first, then column-name match,
    then description-text match, and each result lists the matching column names in
    `matched_columns` when any columns matched. Useful for discovering relevant tables
    when you don't already know the exact name."""
    return schema_data.search_tables(query, limit=limit)


@mcp.tool(annotations=READ_ONLY)
def get_relationships(
    table: str,
    schema: str | None = None,
    direction: Literal["outgoing", "incoming", "both"] = "both",
) -> dict[str, Any]:
    """Get the foreign-key relationships touching a table: which tables/columns it
    references (outgoing) and which tables/columns reference it (incoming). Same
    ambiguous-name handling as get_table. Each edge gives the join columns:
    `from_table.from_column = to_table.to_column`. `to_column` is usually pk1, but a few
    keys reference another column (rubric_link.version joins rubric.version). Each edge names the schema-folder group on
    both ends (`from_schema`, `to_schema`), and edges are matched to the exact copy of
    a table you asked for: as_core.course_main has the primary database's references,
    stats.course_main (in the separate stats database) has none, since the vendor docs
    define no foreign keys there. `to_schema` is null when the vendor docs name a
    referenced table that doesn't exist (usually a typo) or that exists in several
    groups (then listed in `to_schema_candidates`). An edge marked
    `cross_database: true` joins two separate DDA databases, which a query can only do
    through dblink."""
    return schema_data.get_relationships(table, schema=schema, direction=direction)


@mcp.tool(annotations=READ_ONLY)
def find_sql_examples(query: str | None = None, table: str | None = None, limit: int = 10) -> dict[str, Any]:
    """Search the repo's library of tested DDA reporting scripts (sql_library/), so you
    can start from a working query instead of writing one from scratch. `query` is
    matched case-insensitively, with spaces, hyphens and underscores interchangeable
    ("auto zero" finds auto_zero_analysis.sql), against the tables each script uses,
    its file name and one-line description, then its full SQL text (ranked in that
    order; description and SQL text match when every query word appears).
    `table` limits results to scripts that query that table. Give either, both, or
    neither (neither lists every script). Returns summaries only: path, description
    and tables used. Call get_sql_example with a path for the SQL itself."""
    return sql_library.find_sql_examples(query=query, table=table, limit=limit)


@mcp.tool(annotations=READ_ONLY)
def get_sql_example(path: str) -> dict[str, Any]:
    """Get the full SQL of one sql_library script, by the `path` find_sql_examples
    returned (for example "auto_zero_analysis.sql" or
    "content_collection/_BASE_course_purge_storage_impact.sql"). Scripts keep
    institution-specific values (course IDs, dates, usernames) as commented-out
    examples, so read the header and adjust those before running."""
    return sql_library.get_sql_example(path)


def main() -> None:
    """Entry point for the dda-schema-mcp command (see pyproject.toml)."""
    mcp.run()


if __name__ == "__main__":
    main()
