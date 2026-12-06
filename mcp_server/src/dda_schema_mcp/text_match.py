"""Forgiving text matching shared by the search tools.

Users and models type "auto zero", "auto-zero" or "auto_zero" for the same thing,
and table/column names use underscores while descriptions use spaces. Both
matchers normalize separators first:

- ``matches_name`` for identifiers (table, column, script names): the query must
  appear as one contiguous phrase, so "crsmain_pk1" doesn't match
  "crsmain_parent_pk1".
- ``matches`` for prose (descriptions, SQL text): every query word must appear,
  in any order.
"""

import re

_SEPARATORS = re.compile(r"[\s_\-./]+")


def normalize(text: str | None) -> str:
    """Lowercase and collapse spaces, underscores, hyphens, dots and slashes to one space."""
    return _SEPARATORS.sub(" ", (text or "").lower()).strip()


def query_words(query: str | None) -> list[str]:
    """The words of a query after normalizing; empty list for a blank query."""
    return normalize(query).split()


def matches(words: list[str], text: str | None) -> bool:
    """True when every query word appears somewhere in the normalized text."""
    if not words:
        return False
    haystack = normalize(text)
    return all(w in haystack for w in words)


def matches_name(words: list[str], name: str | None) -> bool:
    """True when the query words appear contiguously, in order, in the normalized name."""
    if not words:
        return False
    return " ".join(words) in normalize(name)


def name_closeness(words: list[str], name: str | None) -> int:
    """How closely a name matches, for ranking: 0 exact, 1 starts with the query,
    2 contains it elsewhere. Call only on names matches_name accepted."""
    phrase, normalized = " ".join(words), normalize(name)
    if normalized == phrase:
        return 0
    if normalized.startswith(phrase):
        return 1
    return 2
