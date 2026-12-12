-- Content Collection storage by course: stored size and what purging each course alone would free
--
-- © 2026 Blackboard Inc. All rights reserved.
-- This software is provided "as is" without warranty or support
-- jeff.kelley@blackboard.com   2026-12-12
--
-- Run against the *_cms_doc database. No DBLINK.
--
-- WHAT IT ANSWERS: which courses hold the most Content Collection storage,
-- and how much of it is theirs alone. Use it to find where cleanup would
-- pay off, then size a chosen set of courses with
-- _BASE_course_purge_storage_impact.sql.
--
-- COLUMNS:
--   stored_gb       - each unique file (blob) counted once for the course.
--   only_course_gb  - blobs referenced by this course and nothing else:
--                     what purging this course ON ITS OWN would free.
--   shared_gb       - blobs also referenced elsewhere (copies, rollovers,
--                     shared templates). Purging this course alone frees
--                     none of it.
--   internal_gb     - the part of stored_gb under /internal/courses/<id>,
--                     course files kept outside the visible course folder.
--   recycle_bin_gb  - logical size of the course's Recycle Bin.
--   last_file_change - most recent file change in the course's folders.
--
-- IMPORTANT: only_course_gb values can't be added up to size a group of
-- courses. A file shared only between two courses in the group shows as
-- "shared" for both, but purging both frees it. For a group, run
-- _BASE_course_purge_storage_impact.sql with the group as its selection.
--
-- COURSE DETAILS WITHOUT DBLINK: the course ID here is read from the file
-- path. For course name, term, availability and dates, run the companion
-- query at the bottom against the MAIN database and join the two outputs on
-- course_id (for example in a spreadsheet).
--
-- PERFORMANCE: scans every path under /courses and /internal/courses. Use
-- the >>> SELECTION filter to narrow it on large sites.

WITH course_refs AS (
  SELECT
    SPLIT_PART(REGEXP_REPLACE(furl.full_path, '^/internal', ''), '/', 3) AS course_id,
    (furl.full_path LIKE '/internal/%')        AS is_internal,
    (ffile.trashcan_path <> '')                AS in_recycle_bin,
    ffile.last_update_date,
    blob.blob_id,
    blob.blob_size,
    blob.ref_count
  FROM xyf_urls furl
  JOIN xyf_files ffile        ON ffile.file_id = furl.file_id
  JOIN xyf_file_versions fver ON fver.file_id  = furl.file_id
  JOIN xyf_blobs blob         ON blob.blob_id  = fver.blob_id
  WHERE ffile.file_type_code = 'F'                                -- files only, not directories
    AND (furl.full_path LIKE '/courses/%' OR furl.full_path LIKE '/internal/courses/%')
    -- >>> SELECTION (optional): narrow by course ID pattern or list
    -- AND SPLIT_PART(REGEXP_REPLACE(furl.full_path, '^/internal', ''), '/', 3) ILIKE 'REPLACE_ME_TERM%'
    -- AND SPLIT_PART(REGEXP_REPLACE(furl.full_path, '^/internal', ''), '/', 3) IN ('COURSE_ID_1', 'COURSE_ID_2')
),

blob_by_course AS (
  SELECT
    course_id,
    blob_id,
    blob_size,
    ref_count,
    COUNT(*)          AS refs_in_course,
    BOOL_AND(is_internal) AS internal_only
  FROM course_refs
  GROUP BY course_id, blob_id, blob_size, ref_count
),

course_stored AS (
  SELECT
    course_id,
    COUNT(*)                                                  AS unique_files,
    SUM(blob_size)                                            AS stored_bytes,
    SUM(blob_size) FILTER (WHERE refs_in_course = ref_count)  AS only_course_bytes,
    SUM(blob_size) FILTER (WHERE refs_in_course < ref_count)  AS shared_bytes,
    SUM(blob_size) FILTER (WHERE internal_only)               AS internal_bytes
  FROM blob_by_course
  GROUP BY course_id
),

course_other AS (
  SELECT
    course_id,
    SUM(blob_size) FILTER (WHERE in_recycle_bin)  AS recycle_bin_bytes,
    MAX(last_update_date)                          AS last_file_change
  FROM course_refs
  GROUP BY course_id
)

SELECT
  cs.course_id,
  cs.unique_files,
  ROUND(cs.stored_bytes / 1e9, 3)                          AS stored_gb,
  ROUND(COALESCE(cs.only_course_bytes, 0) / 1e9, 3)        AS only_course_gb,
  ROUND(COALESCE(cs.shared_bytes, 0) / 1e9, 3)             AS shared_gb,
  ROUND(COALESCE(cs.internal_bytes, 0) / 1e9, 3)           AS internal_gb,
  ROUND(COALESCE(co.recycle_bin_bytes, 0) / 1e9, 3)        AS recycle_bin_gb,
  co.last_file_change
FROM course_stored cs
JOIN course_other co ON co.course_id = cs.course_id
ORDER BY cs.only_course_bytes DESC NULLS LAST
LIMIT 500;                                                       -- raise or remove for a full list

-- COMPANION QUERY: run against the MAIN database, then join on course_id.
-- Add the course IDs from the output above to the IN list, or drop that
-- line to list every course.
/*
SELECT
  cm.course_id,
  cm.course_name,
  cm.available_ind,
  cm.row_status,
  cm.ultra_status,
  cm.dtcreated,
  cm.start_date,
  cm.end_date,
  t.name      AS term_name,
  t.end_date  AS term_end_date
FROM course_main cm
LEFT JOIN course_term ct ON ct.crsmain_pk1 = cm.pk1
LEFT JOIN term t         ON t.pk1 = ct.term_pk1
-- WHERE cm.course_id IN ('COURSE_ID_1', 'COURSE_ID_2')
ORDER BY cm.course_id;
*/
