from dda_schema_mcp.text_match import matches, matches_name, normalize, query_words


def test_normalize_collapses_separators():
    assert normalize("Auto_Zero-Analysis.sql") == "auto zero analysis sql"


def test_query_words_blank():
    assert query_words("  ") == []
    assert query_words(None) == []


def test_matches_requires_every_word():
    assert matches(["grade", "user"], "course_users joined to gradebook_grade")
    assert not matches(["grade", "zebra"], "gradebook_grade")
    assert not matches([], "anything")


def test_matches_name_is_contiguous():
    assert matches_name(["crsmain", "pk1"], "container_crsmain_pk1")
    assert not matches_name(["crsmain", "pk1"], "crsmain_parent_pk1")
