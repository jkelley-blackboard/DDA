# DDA Schema Explorer

A single-page explorer for the DDA schema and SQL library, published as a Claude artifact so colleagues can open it with no setup.

- **Explore:** search tables, columns and scripts (same matching and ranking as the MCP server), then open a table for its columns, allowed values, keys, database, joins in both directions, and the scripts that use it.
- **Ask Claude:** describe a report; Claude answers using the same lookups as the MCP server, run in the page.
- **About & setup:** what DDA is, the five databases, plugin and MCP setup, and a guide to this repo.

| File | What it is | Tracked |
|---|---|---|
| `index.html` | The page | Yes |
| `dda-data.json` | Schema and SQL library data the page loads, about 1.2 MB | Yes, generated |
| `dist/index.html` | The page with contact details filled in, ready to publish | No, generated |
| `contact.local.json` | `{"email": "...", "slack": "U..."}` for the page's contact line, kept out of the public repo | No |

## Keeping it current

`dda-data.json` is rebuilt by `python tools/build_explorer_data.py`, which runs:

- in `tools/update_schema.py`, so every schema-update PR includes it
- in the `build-explorer-data` workflow, when `sql_library/`, the schema or the MCP server's loaders change on `main`

The artifact doesn't update itself: artifact pages can't fetch from GitHub. After a change is merged, ask Claude to "refresh the DDA explorer". The `refresh-explorer` skill in `.claude/skills/` rebuilds the data and republishes it to the same link. Check for drift with `python tools/build_explorer_data.py --check`.

The page also works opened from a local web server (`python -m http.server` in this folder) for Explore and About; Ask Claude only works inside Claude.
