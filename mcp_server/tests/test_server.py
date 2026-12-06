import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from dda_schema_mcp.server import mcp


def _result_dict(result):
    """Tool return types must be annotated dict[str, Any] (not bare `dict`) for
    FastMCP to build an output schema and populate structuredContent - a bare `dict`
    silently produces structuredContent=None instead of erroring, so assert on it
    directly rather than falling back to parsing the text content block. That fallback
    is exactly what let this regress unnoticed once already (caught by the real
    stdio-transport smoke test, not by these in-memory tests, since pytest's own
    in-memory Client transport should raise if this ever breaks again)."""
    assert result.structuredContent is not None, (
        "structuredContent is None - check tool return type annotations are dict[str, Any], not bare dict"
    )
    return result.structuredContent


@pytest.mark.anyio
async def test_list_schemas_tool():
    async with create_connected_server_and_client_session(mcp, raise_exceptions=True) as session:
        result = await session.call_tool("list_schemas", {})
        assert result.isError is False
        assert _result_dict(result)["table_count"] > 0


@pytest.mark.anyio
async def test_get_table_ambiguous_tool():
    async with create_connected_server_and_client_session(mcp, raise_exceptions=True) as session:
        result = await session.call_tool("get_table", {"table": "course_main"})
        assert result.isError is False
        assert _result_dict(result)["ambiguous"] is True


@pytest.mark.anyio
async def test_get_table_disambiguated_tool():
    async with create_connected_server_and_client_session(mcp, raise_exceptions=True) as session:
        result = await session.call_tool("get_table", {"table": "course_main", "schema": "as_core"})
        assert result.isError is False
        data = _result_dict(result)
        assert data["table"] == "course_main"
        assert data["schema"] == "as_core"


@pytest.mark.anyio
async def test_search_tables_tool():
    async with create_connected_server_and_client_session(mcp, raise_exceptions=True) as session:
        result = await session.call_tool("search_tables", {"query": "enrollment"})
        assert result.isError is False
        assert _result_dict(result)["match_count"] > 0


@pytest.mark.anyio
async def test_get_relationships_tool():
    async with create_connected_server_and_client_session(mcp, raise_exceptions=True) as session:
        result = await session.call_tool("get_relationships", {"table": "course_contents"})
        assert result.isError is False
        data = _result_dict(result)
        assert data["table"] == "course_contents"
        assert any(r["to_table"] == "course_main" for r in data["outgoing"])


@pytest.mark.anyio
async def test_server_sends_instructions():
    async with create_connected_server_and_client_session(mcp) as session:
        init = await session.initialize()
        assert "dblink" in init.instructions
        assert "activity_accumulator" in init.instructions


@pytest.mark.anyio
async def test_every_tool_is_marked_read_only():
    async with create_connected_server_and_client_session(mcp) as session:
        tools = (await session.list_tools()).tools
        assert len(tools) == 7
        for tool in tools:
            assert tool.annotations.readOnlyHint is True, tool.name
            assert tool.annotations.openWorldHint is False, tool.name


@pytest.mark.anyio
async def test_sql_example_tools():
    async with create_connected_server_and_client_session(mcp, raise_exceptions=True) as session:
        found = _result_dict(await session.call_tool("find_sql_examples", {"table": "gradebook_grade"}))
        assert found["match_count"] > 0
        path = found["results"][0]["path"]
        script = _result_dict(await session.call_tool("get_sql_example", {"path": path}))
        assert script["path"] == path
        assert "gradebook_grade" in script["sql"].lower()


@pytest.mark.anyio
async def test_get_relationships_rejects_unknown_direction():
    # direction is a Literal, so the tool's input schema lists the allowed values
    # and a typo is rejected before it reaches schema_data, instead of silently
    # returning no edges.
    async with create_connected_server_and_client_session(mcp) as session:
        tools = {t.name: t for t in (await session.list_tools()).tools}
        assert tools["get_relationships"].inputSchema["properties"]["direction"]["enum"] == [
            "outgoing",
            "incoming",
            "both",
        ]
        result = await session.call_tool("get_relationships", {"table": "course_contents", "direction": "in"})
        assert result.isError is True
