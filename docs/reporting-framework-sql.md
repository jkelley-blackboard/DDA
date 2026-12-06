---
title: Writing SQL for the Reporting Framework
---

# Writing SQL for the Reporting Framework

This page lists SQL that the Blackboard Reporting Framework rejects even though it runs in a Direct Data Access (DDA) client, and what to write instead. It's for administrators who develop a custom SQL report in DDA and then move it into the Reporting Framework.

These are observed behaviors from testing on a Blackboard SaaS test site in November 2026, against both the main Learn database and the Content Collection database. They aren't documented limits, and they may change between releases.

## How a rejection shows up

The Reporting Framework checks the query text before sending it to PostgreSQL. When it rejects the text, it shows only "Error occured! Please retry." and the query never reaches the database. When the text passes but PostgreSQL can't run it, you get a `PSQLException: ERROR:` message with a position, the same error DDA would show.

## What the Reporting Framework rejects

| Rejected | Example | Write instead |
|---|---|---|
| A multi-line paste | A query copied from an editor failed with `PSQLException: ERROR: syntax error at or near "S" Position: 2` | Collapse the query onto one line before pasting, and remove `--` comments first |
| A query with no `FROM` clause | `SELECT 'a' AS x UNION ALL SELECT 'b'` | Select from a real table |
| Regular expressions | `full_path ~ '^/internal/'`, `substring(full_path from '_([0-9]+)_1/')` | `LIKE`, `SUBSTRING(x, start, length)`, `POSITION('/' IN x)`, `split_part(x, '/', n)` |
| A colon inside a string literal | `principal_id LIKE 'BB:U:%'` (likely read as a `:U` parameter) | Compare by position: `SUBSTRING(principal_id, 1, 2) = 'BB' AND SUBSTRING(principal_id, 4, 1) = 'U'` |
| A subquery in `FROM`, or `<>` | `FROM (SELECT ...) t` with `x <> 'y'` (removed together, so either may be the cause) | Repeat the expression where it's needed; write `NOT x = 'y'` |
| `COUNT(*)` | See the [PostgreSQL & SQL Guide](postgres-sql-guide.md#count1-vs-countcolumn) | `COUNT(1)` |

A colon in `'https://'` inside `CONCAT` was accepted.

Not tested on their own yet, so avoid them for now: a trailing semicolon, `ORDER BY` by column number, `WITH` (common table expressions), `UNION ALL` in a query that has a `FROM` clause, and `::` casts.

## What it accepts

Confirmed in the same testing: inner and `LEFT JOIN`s, `LIKE` with `%`, `UPPER`, `CONCAT`, `CASE`, `split_part`, `SUBSTRING(x, start, length)`, `POSITION(... IN ...)`, `LENGTH`, `CAST(x AS varchar)`, `IN` lists, `NOT`, `AND` and `OR` with parentheses, and `ORDER BY` a column name.

---

This is a supplemental community resource. Content is the property of Blackboard, Inc. and is provided without official support or endorsement. Always refer to official Blackboard documentation and your institution's agreements.
