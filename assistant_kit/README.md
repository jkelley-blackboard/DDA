# DDA assistant kit

Everything needed to set up a DDA query assistant in a chat app: a Claude project for your team, or a Custom GPT in ChatGPT. This is for whoever sets up and maintains the assistant. The people who use it need no setup; they open the shared project or GPT link.

For other ways to use this site with AI tools (pointing any chat at `llms.txt`, or connecting Claude Desktop to the MCP server), see [Using This Site with AI Tools](https://jkelley-blackboard.github.io/DDA/ai-tools.html).

## What's in the kit

An assistant like this is two things: *instructions* (standing rules the AI follows in every conversation) and *knowledge files* (documents it searches when answering). The same two work in both apps.

| File | What it is | Tracked in git |
|---|---|---|
| [`instructions.md`](instructions.md) | The assistant's role, its sources, the rules for every DDA query, and its boundaries. About 3,500 characters | Yes |
| `knowledge/dda-schema.md` | Every table, one section each: database, columns, types, allowed values, keys. About 950 KB | No, generated |
| `knowledge/dda-guides.md` | Every page of the site, with links made absolute. About 100 KB | No, generated |
| `knowledge/dda-sql-library.md` | Every script in `sql_library/`, with its description and the tables it uses. About 50 KB | No, generated |

The knowledge files are generated from the repo and aren't committed, so they never drift from the source. They're Markdown rather than the raw `schema.json` because both apps search uploaded files in chunks, and a section per table keeps each table's details together.

## Build the knowledge files

Build them before the first setup and again after each schema update.

1. From the repo root, run:

   ```
   python tools/build_assistant_kit.py
   ```

2. Check the output names the schema release you expect, for example `Schema release 4001.4.0`.

The files are written to `assistant_kit/knowledge/`.

## Set up a Claude project

A Claude project shares one set of instructions and files with everyone you share it with. On a Team or Enterprise plan, projects can be shared with people in your organization, not publicly.

1. In Claude (claude.ai or Claude Desktop), select **Projects**, then **Create project**.
2. Name it, for example "DDA Query Assistant", and add a one-line description such as "Writes and explains SQL for Blackboard Direct Data Access."
3. Open the project's instructions, paste the whole of `instructions.md`, and save.
4. In the project's knowledge, upload the three files from `assistant_kit/knowledge/`.
5. Test it: start a chat in the project and ask "Which tables hold gradebook grades, and how do they join to users?" The answer should name `gradebook_grade`, `gradebook_main` and `course_users`, and cite the schema file.
6. Select **Share**, and add the people or groups who should use it.

## Set up a Custom GPT

A Custom GPT can be shared with anyone who has a ChatGPT account. Creating one needs a paid ChatGPT plan; using one doesn't.

1. In ChatGPT, open **GPTs**, then select **Create**, and switch to the **Configure** tab.
2. Fill in:
   - **Name:** for example "Blackboard DDA Query Assistant"
   - **Description:** "Writes and explains SQL for Blackboard Direct Data Access (DDA), using the community schema reference and tested query library."
   - **Instructions:** paste the whole of `instructions.md`.
   - **Conversation starters:** for example "Which tables hold course enrollments?", "Find a tested query for auto-zero grades", "Count logins per day for the last 30 days".
3. Under **Knowledge**, upload the three files from `assistant_kit/knowledge/`.
4. Under **Capabilities**, turn on **Web Search**, so the GPT can read `llms.txt` for pages newer than its files.
5. Test it with the same question as in the Claude project, in the preview pane.
6. Select **Create**, choose who can use it (**Anyone with the link** to share it by link), and confirm.

## Update the assistant after a schema release

When the site moves to a new schema release, the uploaded files keep the old one until you replace them.

1. Pull the latest repo and rebuild the knowledge files.
2. In the project or GPT, delete the three old knowledge files and upload the new ones.
3. If `instructions.md` changed, paste it again.

---

This is a supplemental community resource. Content is the property of Blackboard, Inc. and is provided without official support or endorsement. Always refer to official Blackboard documentation and your institution's agreements.
