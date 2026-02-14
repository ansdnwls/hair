-- Index Audit SQL (PostgreSQL)
-- Usage:
--   psql -U <user> -d <db> -f docs/sql/index-audit.sql

-- 1) Table sizes and index sizes
SELECT
  n.nspname AS schema_name,
  c.relname AS table_name,
  pg_size_pretty(pg_total_relation_size(c.oid)) AS total_size,
  pg_size_pretty(pg_relation_size(c.oid)) AS table_size,
  pg_size_pretty(pg_indexes_size(c.oid)) AS index_size
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE c.relkind = 'r'
  AND n.nspname = 'public'
ORDER BY pg_total_relation_size(c.oid) DESC;

-- 2) Index definition + usage stats
SELECT
  t.relname AS table_name,
  i.relname AS index_name,
  pg_get_indexdef(i.oid) AS index_def,
  COALESCE(s.idx_scan, 0) AS idx_scan,
  COALESCE(s.idx_tup_read, 0) AS idx_tup_read,
  COALESCE(s.idx_tup_fetch, 0) AS idx_tup_fetch,
  pg_size_pretty(pg_relation_size(i.oid)) AS index_size
FROM pg_class t
JOIN pg_index x ON t.oid = x.indrelid
JOIN pg_class i ON i.oid = x.indexrelid
LEFT JOIN pg_stat_user_indexes s ON s.indexrelid = i.oid
JOIN pg_namespace n ON n.oid = t.relnamespace
WHERE n.nspname = 'public'
ORDER BY table_name, idx_scan ASC, index_size DESC;

-- 3) Candidate unused indexes (exclude PK/UNIQUE)
SELECT
  t.relname AS table_name,
  i.relname AS index_name,
  COALESCE(s.idx_scan, 0) AS idx_scan,
  pg_size_pretty(pg_relation_size(i.oid)) AS index_size
FROM pg_class t
JOIN pg_index x ON t.oid = x.indrelid
JOIN pg_class i ON i.oid = x.indexrelid
LEFT JOIN pg_stat_user_indexes s ON s.indexrelid = i.oid
JOIN pg_namespace n ON n.oid = t.relnamespace
WHERE n.nspname = 'public'
  AND x.indisprimary = FALSE
  AND x.indisunique = FALSE
  AND COALESCE(s.idx_scan, 0) = 0
ORDER BY pg_relation_size(i.oid) DESC;

-- 4) Duplicate / overlapping indexes (manual review)
WITH idx_cols AS (
  SELECT
    t.relname AS table_name,
    i.relname AS index_name,
    string_agg(a.attname, ',' ORDER BY ord.n) AS cols
  FROM pg_class t
  JOIN pg_index x ON t.oid = x.indrelid
  JOIN pg_class i ON i.oid = x.indexrelid
  JOIN LATERAL unnest(x.indkey) WITH ORDINALITY AS ord(attnum, n) ON TRUE
  JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = ord.attnum
  JOIN pg_namespace n ON n.oid = t.relnamespace
  WHERE n.nspname = 'public'
  GROUP BY t.relname, i.relname
)
SELECT a.table_name, a.index_name AS idx_a, b.index_name AS idx_b, a.cols
FROM idx_cols a
JOIN idx_cols b
  ON a.table_name = b.table_name
 AND a.index_name < b.index_name
 AND a.cols = b.cols
ORDER BY a.table_name, a.cols;

-- 5) Expected key indexes check for this project
-- Review if any row is missing from output.
SELECT * FROM (
  VALUES
    ('jobs', 'tenant_id'),
    ('jobs', 'status'),
    ('jobs', 'created_at'),
    ('job_variants', 'job_id'),
    ('usage_events', 'tenant_id'),
    ('usage_events', 'job_id'),
    ('invoices', 'tenant_id'),
    ('telemetry_events', 'tenant_id'),
    ('telemetry_events', 'job_id'),
    ('consult_cards', 'tenant_id'),
    ('bug_reports', 'tenant_id')
) AS expected(table_name, column_name)
LEFT JOIN (
  SELECT
    t.relname AS table_name,
    a.attname AS column_name
  FROM pg_class t
  JOIN pg_index x ON t.oid = x.indrelid
  JOIN LATERAL unnest(x.indkey) AS k(attnum) ON TRUE
  JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = k.attnum
  JOIN pg_namespace n ON n.oid = t.relnamespace
  WHERE n.nspname = 'public'
) actual
ON expected.table_name = actual.table_name
AND expected.column_name = actual.column_name
WHERE actual.column_name IS NULL
ORDER BY expected.table_name, expected.column_name;

-- 6) Slow query aid (run manually per query)
-- EXPLAIN (ANALYZE, BUFFERS) SELECT ... FROM jobs WHERE tenant_id = '<uuid>' ORDER BY created_at DESC LIMIT 50;
