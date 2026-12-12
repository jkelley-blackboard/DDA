# Content Collection (`_cms_doc`) schema summary

This page is for anyone writing Direct Data Access (DDA) SQL against the Content Collection's
document database, `BB<deployment_id>_cms_doc`. It explains how files are stored there and lists
the tables, joins and values you need for storage and file reporting.

Blackboard doesn't publish documentation for this schema. Everything here was inferred by
querying one site's `_cms_doc` in December 2026: table structures came from the PostgreSQL
catalog, and each join in [Joins](#joins) was checked against the data. Validate on your own
site before relying on it, and expect changes between releases.

## Contents

1. [How Content Collection stores files](#how-content-collection-stores-files): paths, entries,
   versions and blobs, and why sizes need care
2. [Tables](#tables): the core tables, then supporting and system tables
3. [Joins](#joins): how the tables connect
4. [Values](#values): path areas, principal IDs and coded columns
5. [Related scripts](#related-scripts)

## How Content Collection stores files

Content Collection is built on Xythos, so almost every table starts with `xyf_`. A file is spread
across four layers:

- **Path** (`xyf_urls`): where the item sits, for example `/courses/<course_id>/syllabus.pdf`.
  Each file or folder has exactly one path.
- **Entry** (`xyf_files`): the file or folder itself, with owner, dates, size and flags. Folders
  are entries too (`file_type_code = 'D'`).
- **Version** (`xyf_file_versions`): one row per saved version of a file. Versioning has to be
  turned on for a file or folder, which is rare, so nearly every file has exactly one version.
  On the site examined, 17 of about 313,000 files had more than one.
- **Blob** (`xyf_blobs`): the stored bytes. A *blob* is stored once and shared by every version
  that has identical content.

Sharing is what makes sizes tricky. Copying a course adds new paths, entries and versions, but
they point at the existing blobs, so the copy takes almost no new storage. `xyf_blobs.ref_count`
counts the versions that use each blob, so:

- Adding up `blob_size` across paths gives the *logical* size: what the folders appear to hold.
- Counting each blob once gives the *stored* size: the disk actually used.
- A blob whose references all sit inside a set of paths is what deleting that set would free.

On the site examined, logical size was about 300 GB against about 190 GB stored.

Access control and identity are kept apart from the files. A *principal* is a user or group
known to Content Collection, such as a Learn user, a course role or an institution role. Owners,
creators and permission rows all store an internal integer principal ID, which
`xyf_principal_lookups` turns into a text ID that encodes the Learn identity (see
[Principal IDs](#principal-ids)).

## Tables

The schema declares primary keys on most tables but only one foreign key
(`xyf_file_versions.blob_id` to `xyf_blobs`). The other joins are listed in [Joins](#joins).

### Core tables

```mermaid
erDiagram
    xyf_urls }o--|| xyf_urls : "parent_id = file_id (parent folder)"
    xyf_urls ||--|| xyf_files : "file_id"
    xyf_files ||--o{ xyf_file_versions : "file_id (files only)"
    xyf_file_versions }o--|| xyf_blobs : "blob_id (declared FK)"

    xyf_urls {
        text full_path PK
        int virtual_server PK
        int file_id
        int parent_id
        text file_name
    }
    xyf_files {
        int file_id PK
        text file_type_code "F file, D folder"
        bigint file_size
        int owner_principal_id
        int latest_version
        text trashcan_path
    }
    xyf_file_versions {
        int file_version_id PK
        int file_id
        int version
        int blob_id FK
    }
    xyf_blobs {
        int blob_id PK
        bigint blob_size
        int ref_count "versions using this blob"
        int storage_location
    }
```

Read it left to right: each path has one entry; each file entry has one or more versions (in
practice almost always one, and folders have none); many versions, across any number of paths,
can share one blob.

| Table | One row per | Key columns |
|---|---|---|
| `xyf_urls` | Path to a file or folder | `full_path`, `file_id`, `parent_id` (the parent folder's `file_id`), `file_name`, `virtual_server`, `path_id`. Primary key `(full_path, virtual_server)` |
| `xyf_files` | File or folder | `file_id` (primary key), `file_type_code`, `file_size`, `mime_type`, `owner_principal_id`, `created_by`, `last_updated_by`, `creation_date`, `last_update_date`, `latest_version`, `highest_version`, `trashcan_path`, `quota`, `excluded_from_quota`, `entry_id` |
| `xyf_file_versions` | Saved version of a file | `file_version_id` (primary key), `file_id`, `version`, `blob_id`, `creation_date`, `created_by`, `ver_comment` |
| `xyf_blobs` | Stored content | `blob_id` (primary key), `blob_size`, `ref_count`, `storage_location`, `digest`, `storage_date`, `virusscan_date` |

### Permissions, identity and properties

| Table | One row per | Key columns |
|---|---|---|
| `xyf_entry_acls` | Permission grant on a file or folder | `file_id`, `principal_id` (primary key together), `read_flag`, `write_flag`, `delete_flag`, `permission_flag`, and `child_inherit_*` flags for each |
| `xyf_principal_lookups` | Principal | `internal_principal_id` (primary key), `principal_id` (the text ID) |
| `xyf_principal_lookup_aliases` | Alias of a principal | `internal_principal_id`, `principal_impl_id`, `principal_id` |
| `xyf_cached_principals` | Cached principal | `principal_id`, `alt_principal_id`, `digest` |
| `xyf_properties` | Property value on an entry | `property_owner_id` (a `file_id`), `property_owner_type`, `version_number`, `property_definition_id`, `value_position`, then typed value columns (`short_string_value`, `string_value`, `number_value`, `date_value`, `big_decimal_value`) |
| `xyf_comments` | Comment on a file | `comment_id`, `file_id`, `author_id`, `creation_date`, `comment_text` |

### Storage, history and logs

| Table | Holds | Notes |
|---|---|---|
| `xyf_blob_storage` | Blob bytes stored in the database itself | `blob_id`, `last_byte`, `data`. Only for blobs with `storage_location = 0` (a few small files); all others are stored outside the database |
| `xyf_delete_history` | Deleted file versions | `file_version_id`, `file_id`, `full_path`, `file_size`, `deleting_principal_id`, `deletion_date`, `blob_id`. Empty on the site examined |
| `xyf_logs` | File access events | `full_path`, `file_id`, `version_id`, `log_action`, `access_date`, `accessing_user_id`, `ip_address`, `file_size`. Holds few rows: not a full access history |
| `xyf_action_log`, `xyf_action_log_params` | Logged actions and their parameters | Empty on the site examined |
| `xyf_bandwidth_usage` | Bandwidth per folder and period | `directory`, `bytes_this_period`, `bytes_total`, `bandwidth_quota` |

### System tables

These support Content Collection's own processing and are rarely useful for reporting:
`xyf_index_queue` and `xyf_parse_queue` (search indexing), `xyf_indexed_properties` and
`xyf_property_namespaces` (property indexing), `xyf_locks` and `xyf_file_locks` (WebDAV-style
locks), `xyf_subscriptions` (change notifications), `xyf_size_offset` and
`xyf_size_offset_committed` (quota accounting), `xythos_version` (installed module versions),
and `xythos_dual`, `cs72_upgrade_restart` and `v710_upgrade_restart` (upgrade bookkeeping).

Temporary tables named `xyf_full_text_search_temp` can appear in `pg_temp_*` schemas. Ignore them.

## Joins

### The core join

Almost every storage or file query starts from this chain: path, entry, version, blob. Copy it
and add filters.

```sql
FROM xyf_urls furl
JOIN xyf_files ffile        ON ffile.file_id = furl.file_id
JOIN xyf_file_versions fver ON fver.file_id  = furl.file_id
JOIN xyf_blobs blob         ON blob.blob_id  = fver.blob_id
WHERE ffile.file_type_code = 'F'                     -- files only; folders have no versions
  -- AND fver.version = ffile.latest_version         -- current version only
  -- AND furl.full_path LIKE '/courses/%'            -- one area
```

The chain returns one row per version of each file, which in practice is one row per file:
versioning is rarely turned on. Sum `blob.blob_size` over it for the logical size; count each
`blob.blob_id` once for the stored size.

### All joins

| From | To | Match on | Checked |
|---|---|---|---|
| `xyf_urls` | `xyf_files` | `file_id` | One path per file |
| `xyf_urls` (child) | `xyf_urls` (parent folder) | child `parent_id` = parent `file_id` | 100% matched |
| `xyf_files` | `xyf_file_versions` | `file_id` | Use `version = latest_version` for the current version only |
| `xyf_file_versions` | `xyf_blobs` | `blob_id` | Declared foreign key |
| `xyf_files` | `xyf_principal_lookups` | `owner_principal_id`, `created_by` or `last_updated_by` = `internal_principal_id` | 100% matched |
| `xyf_entry_acls` | `xyf_principal_lookups` | `principal_id` = `internal_principal_id` | 100% matched |
| `xyf_properties` | `xyf_files` | `property_owner_id` = `file_id` | 100% matched (`property_owner_type` was always 0) |

`ref_count` in `xyf_blobs` equaled the number of `xyf_file_versions` rows per blob for all but a
handful of blobs. Blobs with no versions at all (1.5 GB on the site examined) are presumably
waiting for Content Collection's own cleanup.

**To the main Learn database:** there is no key in common beyond text. The course ID is the
third segment of a course path, and a Learn user's `pk1` is inside the principal ID. Join on
those across databases, either in two steps (run one query, paste its IDs into the other) or
through `dblink`.

## Values

### Path areas

The first folder of `full_path` says what the content belongs to.

| Path | Holds |
|---|---|
| `/courses/<course_id>/...` | Course files visible in the course's Content Collection folder |
| `/internal/courses/<course_id>/...` | Course files kept outside the visible folder. Not the same as deleted content |
| `/users/<username>/...` | Users' personal folders |
| `/institution/...` | Institution folders |
| `/orgs/<org_id>/...` | Organization files |
| `/library/...` | Library content |
| `/internal/autoArchive/...` | Automatic course archives. Often the largest area |
| `/internal/logs/...` | Learn system logs |
| `/internal/<other>/...` | System folders, for example `avatar`, `branding`, `locale`, `portfolio`, `evidence` |

To get the course ID from either course path, strip a leading `/internal` and take the third
segment:

```sql
SPLIT_PART(REGEXP_REPLACE(full_path, '^/internal', ''), '/', 3)
```

### Principal IDs

`xyf_principal_lookups.principal_id` is a text ID with a type prefix.

| Pattern | Represents |
|---|---|
| `BB:U:_<pk1>_1` | A Learn user. `<pk1>` is `users.pk1` in the main database |
| `G:CR:<course_id>:<ROLE>` | Everyone with a course role in a course, for example `G:CR:COURSE_101:INSTRUCTOR` |
| `G:SR:<role>` | A system role, for example `G:SR:ACCOUNT_ADMIN` |
| `G:IR:<role>` | An institution role |
| `G:CG:...`, `G:CGG:<course_id>:_<pk1>_1` | Course-related groups. Exact meaning not confirmed |
| `_DELETED_<n>_<original id>` | A principal whose Learn user or group was removed |
| `<NAME>@PUBLIC` | Built-in principals: `SYSTEM`, `ADMINISTRATOR`, `OWNER`, `AUTHENTICATED`, `ALL_PRINCIPALS`, `NOBODY`, `NO_USER` |

### Coded columns

| Column | Values |
|---|---|
| `xyf_files.file_type_code` | `F` file, `D` folder (directory) |
| `xyf_files.revisionable_flag` | `Y` versioning turned on for the file, `N` off. `Y` is rare (41 files on the site examined) |
| `xyf_files.trashcan_path` | Empty string for normal files. Set to the Recycle Bin's path (for example `/courses/<course_id>/Recycle Bin`) for files in a Recycle Bin |
| `xyf_files.lifecycle_state`, `xyf_file_versions.lifecycle_state`, `xyf_blobs.blob_state` | Empty on the site examined |
| `xyf_blobs.storage_location` | `0` stored in the database (`xyf_blob_storage`); `1001` stored outside the database. Nearly all storage is `1001` |
| `xyf_urls.virtual_server` | Always `1` on the site examined |
| `xyf_logs.log_action` | Seen: `READ`, `ACL_CHANGE` |

## Related scripts

| Script | Use |
|---|---|
| [`cc_storage_by_area.sql`](cc_storage_by_area.sql) | Logical, stored and area-only size for each path area |
| [`cc_storage_by_course.sql`](cc_storage_by_course.sql) | Storage per course, split into what only that course holds and what is shared |
| [`_BASE_course_purge_storage_impact.sql`](_BASE_course_purge_storage_impact.sql) | What purging a chosen set of courses would free |
| [`_BASE_orphaned_unlinked_content_collection.sql`](_BASE_orphaned_unlinked_content_collection.sql) | Files whose course is gone, or that no content item links to (uses `dblink`) |

---

This is a supplemental community resource. Content is the property of Blackboard, Inc. and is provided without official support or endorsement. Always refer to official Blackboard documentation and your institution's agreements.
