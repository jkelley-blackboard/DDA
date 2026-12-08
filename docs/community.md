---
meta-viewport: width=device-width,initial-scale=1
title: Community & Resources
---

# Community & Resources

[← Back to Overview](index.md)

Most practical knowledge lives in the community. This page collects the best places to find help, share queries, and stay current.  Let us know if you have other resources you'd like to publicize.

---

## Blackboard Techies Slack

The most active community for Blackboard LMS administrators and report writers. The DDA-specific channel is the best place to ask questions, share queries, and learn from others working with the same data.

- **Workspace:** [Blackboard Techies](https://blackboardtechies.slack.com)
- **Channel:** [#direct-data-access](https://blackboardtechies.slack.com/archives/CFAEA8KD3)

Not yet a member? The workspace is open to the community — search for "Blackboard Techies Slack" to find the current invite link.

---

## SQL Library

This repository includes a growing collection of ready-to-use SQL queries for common DDA reporting needs. Scripts are organized by subject area and designed for Blackboard SaaS DDA environments.

- [Browse the SQL Library on GitHub](https://github.com/jkelley-blackboard/DDA/tree/main/sql_library)

> Always check a query before using its results in institutional reports: run it first with a small date range or a `LIMIT`, and spot-check a few rows against what Blackboard shows. Scripts may require adaptation for your schema version or institutional configuration.

---

## Schema Resources

- **Schema Explorer (v4001.9)** — [Browse the expanded schema](https://jkelley-blackboard.github.io/DDA/schema-4001.9.0/schema/index.html)
- **Schema Downloads** — [bbprepo schema releases](https://bbprepo.blackboard.com/#browse/browse:releases:bbdn%2Fschema)
- **Changes Packages** — [bbprepo jdiff releases](https://bbprepo.blackboard.com/#browse/browse:releases:bbdn%2fjdiff)

---

## Official Documentation

- [Direct Data Access — Blackboard Help](https://help.anthology.com/blackboard/administrator/en/integrations/direct-data-access.html)

Nothing in this repository supersedes your institution's contract or Blackboard's official documentation.

---

## Related Repositories

Other community members who have shared DDA-related SQL and resources:

- [zenandjuice/bbLearnDDA](https://github.com/zenandjuice/bbLearnDDA)
- [carolynponce/Bb-DBQueryRepository](https://github.com/carolynponce/Bb-DBQueryRepository)
- [lloydabell4/Blackboard-Feature-SQL-Query](https://github.com/lloydabell4/Blackboard-Feature-SQL-Query)

---

## A Note on Legacy Database Names

Older documentation, community SQL examples, and schema references — including some in these related repositories — may use `bb_bb60` or `BBLEARN` as the database name. These were used in self-hosted and managed-hosted Blackboard LMS deployments. In SaaS environments, they are equivalent to your `BB<deployment_id>` primary DDA database.

---

## Contributing

Contributions to this repository are welcome. If you have useful SQL scripts, corrections, or DDA tips:

- Open a **pull request** to add or update content
- Submit an **issue** to flag errors or suggest new topics
- Share queries in the [Blackboard Techies Slack](#blackboard-techies-slack) channel

---

This is a supplemental community resource. Content is the property of Blackboard, Inc. and is provided without official support or endorsement. Always refer to official Blackboard documentation and your institution's agreements.
