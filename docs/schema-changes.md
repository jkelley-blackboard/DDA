---
meta-viewport: width=device-width,initial-scale=1
title: Schema Changes
---

# Schema Changes

[← Back to Overview](index.md)

This page records how the DDA schema changes from one release to the next, based on Blackboard's published schema documentation. Newest changes are at the top.

**How releases are compared.** Blackboard publishes a schema package to [bbprepo](https://bbprepo.blackboard.com/#browse/browse:releases:bbdn%2fschema) for every build, but not every build is a release. Only some builds are released to Test/Stage and then Production (see the [Blackboard release schedule](https://help.anthology.com/blackboard/)). This site follows the Test/Stage releases, so the [Schema Explorer](index.md#expanded-schema-explorer) is never ahead of what institutions can see on their own Test/Stage servers. Each entry below compares one Test/Stage release with the next one published here, so any builds in between are folded into that entry.

**What is compared.** Tables, columns (name, data type, nullability and allowed values), foreign keys and indexes. Changes to descriptions are not listed. The schema group is the folder Blackboard's documentation files a table under; it is not a PostgreSQL schema (every DDA table is in `public`).

**Content that may need review.** When a table or column is removed, the entry lists any SQL scripts or pages on this site that mention it.

<!-- New entries are added below this line by tools/update_schema.py -->

## 4001.9.0 (from 4001.7.0)

Updated 2026-12-08. Compares the 4001.7.0 and 4001.9.0 Test/Stage releases. Intermediate builds (4001.8.0) were not released to Test/Stage on their own, so their changes are included here.

763 → 753 tables: 0 added, 10 removed, 0 moved, 3 changed.

### Tables removed

| Table | Schema group |
|---|---|
| `pflio` | portfolio |
| `pflio_acc_course` | portfolio |
| `pflio_acc_portal_role` | portfolio |
| `pflio_acc_user` | portfolio |
| `pflio_comment` | portfolio |
| `pflio_folder_association` | portfolio |
| `pflio_item` | portfolio |
| `pflio_page_tmplt` | portfolio |
| `pflio_pass` | portfolio |
| `pflio` | portfolio_b2 |

### Tables changed

| Table | Change |
|---|---|
| `users` (as_core) | Removed index `users_ak3` |
| `mdata_cnt_area_ass` (cms) | Removed foreign key `pf_it_fk1`<br>Removed index `mdata_cnt_area_ass_if3` |
| `groups` (group) | `group_desc`: now NOT NULL |


## 4001.7.0 (from 4001.4.0)

Updated 2026-12-07. Compares the 4001.4.0 and 4001.7.0 Test/Stage releases. Intermediate builds (4001.5.0, 4001.6.0) were not released to Test/Stage on their own, so their changes are included here.

761 → 763 tables: 2 added, 0 removed, 0 moved, 11 changed.

### Tables added

| Table | Schema group | Description |
|---|---|---|
| `annotatable_file_link` | assignment_b2_docviewer | Links a file to the document it was ingested as in the annotate service. When the file is deleted the row stays, with files_pk1 null and dtdeleted set, until the document has been deleted from the service. |
| `fnds_daffy_migration` | foundations_daffy_b2 | One row per service migrating to Foundations through Daffy. Daffy's tracer writes only the tracer columns. |

### Tables changed

| Table | Change |
|---|---|
| `avl_crit` (adaptive_release) | `crit_type`: allowed values added `VIDEO_COMPLETED` |
| `bb_instance_host` (admin) | Added column `expose_ind` (char(1))<br>Added column `friendly_name` (nvarchar(200))<br>Added column `valid_host_ind` (char(1)) |
| `event` (as_core) | Removed index `event_ak2` |
| `virtual_hosts` (as_core) | Added column `resource_page_name` (nvarchar(80)) |
| `lti_asset_processor_asset_score` (asset_processor) | Added column `report_type` (varchar(255)) |
| `course_msg` (course_messages) | Added column `uuid` (varchar(32))<br>Removed index `course_msg_if3` |
| `course_contents` (crs_content) | Added column `thumbnail_decorative` (char(1)) |
| `course_contents_reviewed` (crs_content) | `engaged_event_type`: allowed values added `VC` |
| `gradebook_grade` (gradebook) | Added column `manual_score_den` (numeric(38,0))<br>Added column `manual_score_num` (numeric(38,0))<br>Added column `pending_manual_score_den` (numeric(38,0))<br>Added column `pending_manual_score_num` (numeric(38,0)) |
| `gradebook_log` (gradebook) | Added column `numeric_grade_den` (numeric(38,0))<br>Added column `numeric_grade_num` (numeric(38,0)) |
| `mobile_auth_token` (mobile_b2) | Added column `cookie_header_enc` (ntext) |


## 4001.4.0 (from 4001.2.0)

Updated 2026-10-13. Compares the 4001.2.0 and 4001.4.0 Test/Stage releases. Intermediate builds (4001.3.0) were not released to Test/Stage on their own, so their changes are included here.

760 → 761 tables: 1 added, 0 removed, 0 moved, 3 changed.

### Tables added

| Table | Schema group | Description |
|---|---|---|
| `mobile_auth_token` | mobile_b2 | Stores authentication tokens generated after auth code exchange for mobile SDK sessions. |

### Tables changed

| Table | Change |
|---|---|
| `bb_instance` (admin) | Removed column `db_pass`<br>Removed column `stat_db_pass` |
| `clp_content_alignment` (clp_sog) | Added index `clp_content_alignment_ic1` |
| `attempt_receipt` (gradebook) | Added column `on_behalf_reason` (nvarchar(255))<br>Added column `submitted_on_behalf_by` (id)<br>Added column `submitted_on_behalf_by_name` (nvarchar(255))<br>`submission_type_ind`: allowed values added `O`<br>Added foreign key `attempt_receipt_fk5`<br>Added index `attempt_receipt_if6` |


## 4001.2.0 (from 4000.19.0)

Updated 2026-09-29. Compares the 4000.19.0 and 4001.2.0 Test/Stage releases. The 4000.21.0 and 4001.0.0 releases, and the builds between them, were not published here on their own, so their changes are included here.

758 → 760 tables: 3 added, 1 removed, 0 moved, 8 changed.

### Tables added

| Table | Schema group | Description |
|---|---|---|
| `lti_pns_deliveries` | blti | This table tracks asynchronous delivery attempts for LTI Platform Notification Service notices. |
| `lti_pns_subscriptions` | blti | This table stores per-tool, per-deployment handler registrations for LTI Platform Notification Service notice types. |
| `course_contents_jf_links_description_backup` | crs_content | Backup table to preserve description data from journal link, forum link, and course link (discussion) content items before removal by RemoveDescriptionFromJournalForumLinksUpgradeListener. AB-685876: Drop this table once clients confirm the data is not needed. |

### Tables removed

| Table | Schema group |
|---|---|
| `dead_node` | as_core |

### Tables changed

| Table | Change |
|---|---|
| `rubric` (as_core) | Added column `content_hash` (varchar(64)) |
| `users` (as_core) | Added index `idx_users_lastname_lc_icu` |
| `proctoring_service` (assessment) | Added column `respondus_lti13_dash_handle` (varchar(32))<br>Added index `proc_service_ak3` |
| `blti_domain_config` (blti) | Added column `issuer` (varchar(1024)) |
| `course_msg` (course_messages) | Added column `receivers_jsonb` (jsonb) |
| `gradebook_settings` (gradebook) | Added column `show_last_access_ind` (char(1))<br>Added column `show_user_name_ind` (char(1)) |
| `eud_item` (nautilus) | Added column `secondary_date` (datetime) |
| `scormregistration` (scormengine_b2) | Added index `scormregistration_bmh2` |

---

This is a supplemental community resource. Content is the property of Blackboard, Inc. and is provided without official support or endorsement. Always refer to official Blackboard documentation and your institution's agreements.
