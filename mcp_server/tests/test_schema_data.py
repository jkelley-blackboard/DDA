def test_list_schemas_counts_match_total(schema_data):
    result = schema_data.list_schemas()
    assert sum(s["table_count"] for s in result["schemas"]) == result["table_count"]
    assert result["table_count"] > 0


def test_list_schemas_includes_database_hints(schema_data):
    result = schema_data.list_schemas()
    by_name = {s["name"]: s for s in result["schemas"]}
    assert "separate database" in by_name["stats"]["database_hint"]
    assert by_name["crs_content"]["database_hint"].startswith("Primary database")


def test_get_table_unambiguous(schema_data):
    table = schema_data.get_table("course_contents")
    assert table["table"] == "course_contents"
    assert table["schema"] == "crs_content"
    assert table["primary_key"]["columns"] == ["pk1"]


def test_get_table_ambiguous_without_schema(schema_data):
    result = schema_data.get_table("course_main")
    assert result["ambiguous"] is True
    schemas = {c["schema"] for c in result["candidates"]}
    assert schemas == {"as_core", "stats"}


def test_get_table_disambiguated_with_schema(schema_data):
    table = schema_data.get_table("course_main", schema="as_core")
    assert table["schema"] == "as_core"
    assert table["table"] == "course_main"


def test_get_table_not_found(schema_data):
    result = schema_data.get_table("not_a_real_table_xyz")
    assert "error" in result


def test_list_tables_filter_by_schema(schema_data):
    result = schema_data.list_tables(schema="crs_content", limit=1000)
    assert result["total_count"] > 0
    assert all(t["schema"] == "crs_content" for t in result["tables"])


def test_list_tables_pagination(schema_data):
    page1 = schema_data.list_tables(limit=5, offset=0)
    page2 = schema_data.list_tables(limit=5, offset=5)
    assert len(page1["tables"]) == 5
    assert page1["tables"] != page2["tables"]


def test_search_tables_ranks_name_match_first(schema_data):
    result = schema_data.search_tables("course_contents")
    assert result["match_count"] > 0
    assert result["results"][0]["matched_in"] == "table_name"
    assert result["results"][0]["table"] == "course_contents"


def test_search_tables_no_matches(schema_data):
    result = schema_data.search_tables("zzz_definitely_not_a_real_term_zzz")
    assert result["match_count"] == 0
    assert result["results"] == []


def test_get_relationships_outgoing(schema_data):
    result = schema_data.get_relationships("course_contents")
    assert result["schema"] == "crs_content"
    assert any(r["to_table"] == "course_main" for r in result["outgoing"])


def test_get_relationships_direction_filter(schema_data):
    result = schema_data.get_relationships("course_contents", direction="incoming")
    assert "incoming" in result
    assert "outgoing" not in result


def test_get_relationships_invalid_direction_is_an_error(schema_data):
    result = schema_data.get_relationships("course_contents", direction="in")
    assert "error" in result


def test_get_relationships_stays_within_the_requested_copy(schema_data):
    # course_main exists in as_core (primary database) and stats (separate
    # database). The primary database's references to course_main must not be
    # reported for the stats copy, which can only be reached through dblink.
    core = schema_data.get_relationships("course_main", schema="as_core")
    stats = schema_data.get_relationships("course_main", schema="stats")
    assert any(e["from_table"] == "course_contents" for e in core["incoming"])
    assert not any(e["from_schema"] != "stats" for e in stats["incoming"])
    assert not any(e["from_schema"] != "stats" for e in stats["outgoing"])


def test_get_relationships_edges_name_both_schemas(schema_data):
    result = schema_data.get_relationships("course_contents")
    edge = next(e for e in result["outgoing"] if e["to_table"] == "course_main")
    assert edge["from_schema"] == "crs_content"
    assert edge["to_schema"] == "as_core"
    assert "cross_database" not in edge
    assert edge["to_column"] == "pk1"


def test_get_relationships_names_non_pk1_join_columns(schema_data):
    out = schema_data.get_relationships("rubric_link", direction="outgoing")["outgoing"]
    joins = {(e["from_column"], e["to_table"], e["to_column"]) for e in out}
    assert ("version", "rubric", "version") in joins
    assert ("rubric_pk1", "rubric", "pk1") in joins


def test_search_tables_lists_matched_columns(schema_data):
    # limit=1000: exact column matches now rank first, so course_hierarchy (a
    # partial match) falls past the default 30.
    result = schema_data.search_tables("crsmain_pk1", limit=1000)
    column_hits = [r for r in result["results"] if r["matched_in"] == "column_name"]
    assert column_hits
    # Substring match, so course_hierarchy reports container_crsmain_pk1 and
    # contained_crsmain_pk1 rather than a bare crsmain_pk1.
    assert all(r["matched_columns"] for r in column_hits)
    assert all(all("crsmain_pk1" in c.lower() for c in r["matched_columns"]) for r in column_hits)
    hierarchy = next(r for r in column_hits if r["table"] == "course_hierarchy")
    assert "container_crsmain_pk1" in hierarchy["matched_columns"]


def test_search_tables_ignores_separators(schema_data):
    # Spaces, hyphens and underscores are interchangeable in names.
    for query in ("course contents", "course-contents", "COURSE_CONTENTS"):
        result = schema_data.search_tables(query)
        assert result["results"][0]["table"] == "course_contents", query


def test_search_tables_puts_exact_name_first(schema_data):
    # users exists in as_core and stats; both copies come before course_users.
    names = [r["table"] for r in schema_data.search_tables("users")["results"]]
    assert names[:2] == ["users", "users"]


def test_search_tables_prefers_names_starting_with_the_query(schema_data):
    results = schema_data.search_tables("gradebook")["results"]
    assert results[0]["table"].startswith("gradebook")


def test_search_tables_exact_column_name_first(schema_data):
    results = schema_data.search_tables("crsmain_pk1", limit=1000)["results"]
    column_hits = [r for r in results if r["matched_in"] == "column_name"]
    # Tables with a bare crsmain_pk1 column come before course_hierarchy's
    # container_crsmain_pk1.
    assert "crsmain_pk1" in column_hits[0]["matched_columns"]
    positions = {r["table"]: i for i, r in enumerate(results)}
    assert positions["announcements"] < positions.get("course_hierarchy", len(results))


def test_search_tables_blank_query(schema_data):
    assert schema_data.search_tables("   ")["match_count"] == 0
