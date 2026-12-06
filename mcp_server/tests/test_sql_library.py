from dda_schema_mcp import sql_library


def test_every_script_is_loaded_with_a_description():
    result = sql_library.find_sql_examples(limit=1000)
    assert result["match_count"] == result["script_count"] > 0
    # CLAUDE.md requires a -- description on every script's first line.
    assert all(r["description"] for r in result["results"])


def test_subfolder_scripts_use_forward_slash_paths():
    paths = {r["path"] for r in sql_library.find_sql_examples(limit=1000)["results"]}
    assert "content_collection/_BASE_course_purge_storage_impact.sql" in paths


def test_tables_used_are_detected_and_known():
    script = sql_library.get_sql_example("auto_zero_analysis.sql")
    assert "gradebook_grade" in script["tables"]
    assert "gradebook_main" in script["tables"]
    # CTE names such as autoZeros are not tables.
    assert "autozeros" not in script["tables"]


def test_filter_by_table():
    result = sql_library.find_sql_examples(table="gradebook_grade")
    assert result["match_count"] > 0
    assert all("gradebook_grade" in r["tables"] for r in result["results"])


def test_query_ranks_table_match_before_body_match():
    result = sql_library.find_sql_examples(query="gradebook_main", limit=1000)
    ranks = [r["matched_in"] for r in result["results"]]
    assert ranks[0] == "table"
    assert ranks == sorted(ranks, key=sql_library._MATCH_RANK.get)


def test_get_sql_example_returns_the_sql():
    script = sql_library.get_sql_example("auto_zero_analysis.sql")
    assert script["sql"].lstrip().startswith("--")
    assert "automatic_zero" in script["sql"]


def test_get_sql_example_accepts_backslashes_and_any_case():
    script = sql_library.get_sql_example("Content_Collection\\_BASE_course_purge_storage_impact.sql")
    assert "error" not in script


def test_get_sql_example_cannot_leave_the_library():
    result = sql_library.get_sql_example("../mcp_server/pyproject.toml")
    assert "error" in result
    assert "sql" not in result


def test_find_sql_examples_ignores_separators():
    # "auto zero", "auto-zero" and "auto_zero" should all find the same script.
    for query in ("auto zero", "auto-zero", "auto_zero", "Auto Zero"):
        paths = {r["path"] for r in sql_library.find_sql_examples(query=query)["results"]}
        assert "auto_zero_analysis.sql" in paths, query


def test_find_sql_examples_table_query_with_spaces():
    result = sql_library.find_sql_examples(query="gradebook main", limit=1000)
    assert any(r["matched_in"] == "table" for r in result["results"])
