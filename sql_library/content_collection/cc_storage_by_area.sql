-- Content Collection storage by top-level area: logical, stored and area-only sizes
--
-- © 2026 Blackboard Inc. All rights reserved.
-- This software is provided "as is" without warranty or support
-- jeff.kelley@blackboard.com   2026-12-12
--
-- Run against the *_cms_doc database. No DBLINK.
--
-- WHAT IT ANSWERS: where Content Collection storage sits (course files,
-- course archives, logs, user folders and so on) and how much of each area
-- would actually be freed if that area's content went away.
--
-- WHY THERE ARE THREE SIZES: Content Collection stores each unique file once
-- (a "blob") and lets many file paths point at it. Copying a course adds
-- paths, not storage. So:
--
--   logical_gb    - every path counted at full size: what the folders
--                   "look like" they hold. Adding areas together
--                   double-counts shared files.
--   stored_gb     - each blob counted once within the area: the disk the
--                   area actually uses, some of it shared with other areas.
--   area_only_gb  - blobs referenced only from this area: what removing all
--                   of the area's content would free.
--
-- The last two rows are not areas:
--   (unreferenced) - blobs no path points at any more, presumably waiting
--                    for the system's own cleanup. Not actionable.
--   (all stored)   - every blob once: the physical total.
--
-- HOW THIS RELATES TO THE INSIGHT REPORT: the entitlement measure in
-- ../FileStorage_Insight_summary_20250610.sql excludes deleted content and
-- course archives (/internal/autoArchive). Clearing archives therefore frees
-- disk but does not lower the number measured against entitlement. The
-- totals here are a point-in-time scan and won't match the daily metric to
-- the byte.
--
-- AREA NAMES: '/internal/<x>' areas are system folders not shown in the
-- Content Collection interface. '/internal/courses' holds course files kept
-- outside the visible course folder; it is not the same as "deleted".
--
-- COLUMNS ALSO SHOWN: recycle_bin_gb (paths in a "Recycle Bin", logical) and
-- old_versions_gb (versions other than the latest, logical).
--
-- PERFORMANCE: scans every file path once. About 530,000 paths took well
-- under a minute on a demo site; a large production site may take several
-- minutes.

WITH refs AS (
  SELECT
    CASE
      WHEN SPLIT_PART(furl.full_path, '/', 2) = 'internal'
        THEN '/internal/' || SPLIT_PART(furl.full_path, '/', 3)
      ELSE '/' || SPLIT_PART(furl.full_path, '/', 2)
    END                                        AS area,
    blob.blob_id,
    blob.blob_size,
    blob.ref_count,
    (ffile.trashcan_path <> '')                AS in_recycle_bin,
    (fver.version <> ffile.latest_version)     AS is_old_version
  FROM xyf_urls furl
  JOIN xyf_files ffile        ON ffile.file_id = furl.file_id
  JOIN xyf_file_versions fver ON fver.file_id  = furl.file_id
  JOIN xyf_blobs blob         ON blob.blob_id  = fver.blob_id
  WHERE ffile.file_type_code = 'F'                                -- files only, not directories
),

blob_by_area AS (
  SELECT
    area,
    blob_id,
    blob_size,
    ref_count,
    COUNT(*) AS refs_in_area
  FROM refs
  GROUP BY area, blob_id, blob_size, ref_count
),

area_logical AS (
  SELECT
    area,
    COUNT(*)                                          AS file_versions,
    SUM(blob_size)                                    AS logical_bytes,
    SUM(blob_size) FILTER (WHERE in_recycle_bin)      AS recycle_bin_bytes,
    SUM(blob_size) FILTER (WHERE is_old_version)      AS old_version_bytes
  FROM refs
  GROUP BY area
),

area_stored AS (
  SELECT
    area,
    SUM(blob_size)                                          AS stored_bytes,
    SUM(blob_size) FILTER (WHERE refs_in_area = ref_count)  AS area_only_bytes
  FROM blob_by_area
  GROUP BY area
)

SELECT
  al.area,
  al.file_versions,
  ROUND(al.logical_bytes / 1e9, 2)                       AS logical_gb,
  ROUND(ast.stored_bytes / 1e9, 2)                       AS stored_gb,
  ROUND(COALESCE(ast.area_only_bytes, 0) / 1e9, 2)       AS area_only_gb,
  ROUND(COALESCE(al.recycle_bin_bytes, 0) / 1e9, 2)      AS recycle_bin_gb,
  ROUND(COALESCE(al.old_version_bytes, 0) / 1e9, 2)      AS old_versions_gb
FROM area_logical al
JOIN area_stored ast ON ast.area = al.area

UNION ALL

SELECT
  '(unreferenced)',
  COUNT(*),
  NULL,
  ROUND(SUM(blob.blob_size) / 1e9, 2),
  ROUND(SUM(blob.blob_size) / 1e9, 2),
  NULL,
  NULL
FROM xyf_blobs blob
WHERE NOT EXISTS (SELECT 1 FROM xyf_file_versions fver WHERE fver.blob_id = blob.blob_id)

UNION ALL

SELECT
  '(all stored)',
  COUNT(*),
  NULL,
  ROUND(SUM(blob.blob_size) / 1e9, 2),
  NULL,
  NULL,
  NULL
FROM xyf_blobs blob

ORDER BY stored_gb DESC NULLS LAST;
