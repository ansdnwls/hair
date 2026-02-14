# Index Audit Report

Date: 2026-02-14  
Database: `hairproject` (local docker postgres)

## Summary

- Index audit SQL executed against running database.
- Duplicate index candidates: none.
- Unused indexes: many currently show `idx_scan=0` due to low local traffic (expected in fresh/local environment).
- Missing expected key indexes found:
  - `jobs.status`
  - `jobs.created_at`

## Action Taken

- Added Alembic migration to create missing indexes:
  - `ix_jobs_status` on `jobs(status)`
  - `ix_jobs_created_at` on `jobs(created_at)`
- Migration uses `IF NOT EXISTS` semantics for safe execution even if index already exists in some environments.

## Notes

- Because current initial revision builds schema from runtime ORM metadata (`Base.metadata.create_all`), index shape may drift between revisions if models change over time.
- Operationally, rely on explicit Alembic revisions for all future schema/index evolution.

## Next Recommended Checks

1. Run `EXPLAIN (ANALYZE, BUFFERS)` for top dashboard queries using:
   - `jobs` by `tenant_id + status + created_at desc`
   - `job_variants` by `job_id + slot_index`
2. If workload increases, consider composite index:
   - `(tenant_id, status, created_at desc)` on `jobs`
