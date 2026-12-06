---
title: Using This Site with AI Tools
---

[← Back to Overview](index.md)

This page is for Blackboard administrators and analysts who want an AI assistant, such as ChatGPT, Claude or Copilot, to help them write Direct Data Access (DDA) queries using this site's schema reference and tested SQL. No programming is needed for the first option, and about five minutes of setup for the second.

## How AI tools use this site

An AI assistant writes better DDA queries when it can look up the real table and column names instead of guessing them. This site gives it two ways to do that:

| | Point the AI at the site | Connect Claude Desktop to the schema tools |
|---|---|---|
| **Works with** | Any AI chat that can read web pages (ChatGPT, Claude, Copilot, Gemini) | Claude Desktop, and other apps that support the Model Context Protocol (MCP) |
| **Setup** | None | Install one program and paste a settings block, once |
| **How the AI looks things up** | It reads the site's pages and files as it needs them | It calls lookup tools: search tables, get a table's columns, follow its joins, find a tested query |
| **Precision** | Good. It can miss details in a large page | Best. It gets exact answers for each table |

*MCP* is an open standard that lets an AI app use tools a program provides. Here, the program is a small schema lookup service published with this site.

In both cases the AI reads only this site's public documentation. It never connects to your DDA database, never sees your data, and needs no credentials. When you paste query results or institution details into an AI chat yourself, follow your institution's policy on AI tools and student data.

## Point any AI chat at this site

This is the quickest way to start. The site publishes a file called `llms.txt`: a plain-text index written for AI tools, listing the schema reference, every guide page and the SQL library, with the rules that apply to every DDA query.

1. Open your AI chat and check that web access or browsing is turned on.
2. Start the conversation by pointing it at the index, then ask your question:

   ```
   Use https://jkelley-blackboard.github.io/DDA/llms.txt as your reference for Blackboard Direct Data Access (DDA). Read it first, and look up real table and column names there instead of guessing. My question: which tables hold gradebook grades, and how do they join to courses and users?
   ```

3. Keep asking in the same conversation. The AI keeps the site in mind until you start a new one.

Other questions that work well:

- "Is there a tested query in the SQL library for auto-zero grades? Show it and explain what to change for my institution."
- "Write a query that counts logins per day for the last 30 days. Remember that activity_accumulator needs a date filter."
- "What changed in the schema in the last release?"

DDA is normally available for your production site only, so there's usually no separate copy to test against. Try a generated query with a small date range or a `LIMIT` first, and spot-check a few rows against what Blackboard shows before you rely on the results.

## Connect Claude Desktop to the schema tools

With this setup, Claude can look up any table, column or join directly while it answers, and search the site's library of tested queries. You install a small helper program called `uv` once. Claude Desktop then downloads and starts the schema tools itself whenever it opens.

### Install uv

`uv` is a free tool that installs and runs Python programs in their own folder, without changing anything else on your computer.

1. Open a terminal: **PowerShell** on Windows, or **Terminal** on a Mac.
2. Paste the command for your computer and press Enter:

   | Windows (PowerShell) | macOS (Terminal) |
   |---|---|
   | `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

3. When it finishes, close the terminal.

If your computer is managed by your institution and the install is blocked, ask your IT team. These are the official commands from the [uv documentation](https://docs.astral.sh/uv/getting-started/installation/).

### Add the schema tools to Claude Desktop

1. In Claude Desktop, open **Settings**, then **Developer**, then select **Edit Config**. This opens the folder holding `claude_desktop_config.json`.
2. Open `claude_desktop_config.json` in a text editor such as Notepad or TextEdit.
3. If the file is empty or contains only `{}`, replace its contents with:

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

   If the file already has an `"mcpServers"` section, add only the `"dda-schema"` entry inside it, with a comma between it and the entry before it.
4. Save the file.
5. Quit Claude Desktop completely and open it again. Closing the window isn't enough, because the app keeps running in the background. On Windows, right-click the Claude icon in the system tray and select **Quit**. On a Mac, press **Cmd+Q**.
6. Ask Claude a DDA question, for example "Which DDA tables hold course enrollments?" The first time Claude uses a DDA tool, it asks your permission. Allow it.

The first start takes a minute or so while the tools download. After that they start in seconds.

### Use other AI apps

Other apps that support MCP, such as Cursor, VS Code with GitHub Copilot, and Claude Code, take the same settings in their own configuration file. The [MCP server README](https://github.com/jkelley-blackboard/DDA/tree/main/mcp_server#install-without-cloning-the-repo) lists the file and format for each.

## Troubleshooting

| What you see | What it means | What to do |
|---|---|---|
| The AI says it can't open the `llms.txt` link | Web access is off, or the chat can't read web pages | Turn on web access or browsing, or use a chat app that supports it |
| The AI uses table or column names that don't exist | It answered from its own memory instead of the site | Ask it to look up each table in the site before writing the query |
| Claude Desktop shows an error about `uvx` not being found, or "spawn uvx ENOENT" | Claude Desktop can't find `uv`, usually because it was open during the install | Quit and reopen Claude Desktop. If that doesn't fix it, replace `"uvx"` in the settings with its full path: `C:\\Users\\<you>\\.local\\bin\\uvx.exe` on Windows (double backslashes) or `/Users/<you>/.local/bin/uvx` on a Mac |
| The DDA tools don't appear after a restart | The settings file has a typo, or the first download was still running | Check the file against the block above (quotes and commas matter, and text pasted through Word or email can get curly quotes). Then wait a minute and restart Claude Desktop again |
| Answers reflect an older schema release | The tools are cached from when they were first downloaded | Add `"--refresh",` as the first item in `"args"`, restart Claude Desktop once, then remove it again |

---

This is a supplemental community resource. Content is the property of Blackboard, Inc. and is provided without official support or endorsement. Always refer to official Blackboard documentation and your institution's agreements.
