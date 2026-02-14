# Migration Template (Alembic)

Use this template when creating a new schema change.

## 1) Metadata

- Revision ID:
- Down revision:
- Author:
- Date:
- Scope: (schema-only / schema+backfill / data-only)

## 2) Purpose

- Problem being solved:
- Why schema change is required:
- Affected runtime paths (API/jobs/billing/etc):

## 3) Change Summary

- Added:
- Modified:
- Deprecated:
- Removed: (avoid in same release if possible)

## 4) Upgrade Plan

1. Additive schema first (new nullable columns/tables/indexes).
2. Backfill strategy (if needed).
3. App read-path compatibility during rollout.
4. Constraint tightening only after data is valid.

SQL snippets / ORM operations:
- `op.add_column(...)`
- `op.create_index(...)`
- `op.execute(...)` (backfill)

## 5) Downgrade Plan

- Exact rollback operations:
- Data loss risk on downgrade:
- Is rollback fully safe? (yes/no + reason)

## 6) Data Safety Checklist

- [ ] Multi-tenant isolation preserved (`tenant_id` scope).
- [ ] No secret/PII expansion without retention policy.
- [ ] Existing data remains readable during rollout.
- [ ] JSONB promotion path defined when introducing new typed fields.

## 7) Performance Checklist

- [ ] Added indexes for new hot query paths.
- [ ] `EXPLAIN ANALYZE` captured for changed query paths.
- [ ] Lock impact considered for large tables.

## 8) Verification Checklist

- [ ] `alembic upgrade head` on empty DB.
- [ ] `alembic upgrade head` on seeded DB.
- [ ] Critical API smoke passes.
- [ ] `alembic downgrade -1` validated where supported.

## 9) Release Notes

- Operational impact:
- Required env changes:
- Manual ops steps:
- Post-release monitoring points:
