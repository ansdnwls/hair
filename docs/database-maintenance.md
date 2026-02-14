# Database Maintenance Guide

This document defines the current data model responsibilities and migration rules for maintainable growth.

## 1) Core Domain Map

### Tenant & Auth
- `tenants`: tenant master.
- `users`: global user identity.
- `tenant_users`: tenant membership and role (`OWNER`, `STAFF`).
- `tenant_settings`: tenant-level operational settings (branding, retention, cap, pricing).

### Catalog
- `hair_styles`: tenant style catalog (MVP: display/recommendation only).
- `hair_colors`: tenant color catalog used for color-slot rendering.

### Job Pipeline
- `jobs`: async generation requests and top-level status.
- `job_variants`: per-slot cropped results for compare UX.

### Billing
- `usage_events`: usage metering events (success only).
- `invoices`: monthly billing snapshot by tenant.

### Operations / CS / Compliance
- `telemetry_events`: product/ops event stream.
- `consult_cards`: staff consultation save points.
- `bug_reports`: support reports with attachment TTL/purge lifecycle.
- `consent_logs`: kids consent audit trail.

## 2) Tenant Isolation Rules

- Every business table must remain scoped by `tenant_id`.
- Server trusts `tenant_id` from JWT only; never from request body.
- Queries and writes must enforce tenant filters before returning data.
- New tables for tenant data must include `tenant_id` + index.

## 3) State Machines (Must Stay Explicit)

### Jobs
- `QUEUED -> RUNNING -> SUCCEEDED | FAILED`
- Billing and usage metering occur on `SUCCEEDED` only.

### Bug report attachment purge
- `PENDING -> PURGED | DELETE_FAILED`
- Purge path must delete storage object first, then clear DB references.

## 4) JSONB Usage Policy

JSONB is allowed for experimental/low-frequency fields only.

### Current JSONB fields
- `jobs.meta_json`
- `job_variants.meta_json`
- `telemetry_events.payload`
- `bug_reports.payload`

### Promote JSONB -> typed column when:
- field is filtered/sorted in production queries,
- field is needed for dashboards/reporting,
- field is part of domain invariants or validation rules.

Promotion procedure:
1. Add nullable typed column.
2. Backfill from JSONB.
3. Read-path fallback (column first, JSON fallback).
4. Write-path dual write briefly.
5. Remove JSON dependency in a later migration.

## 5) Index Baseline

Keep these query paths fast:
- tenant + recent time: `(tenant_id, created_at)`
- job lookup: `jobs(id)`, `jobs(tenant_id, status, created_at)`
- variants: `job_variants(job_id, slot_index)`
- telemetry drill-down: existing indexes
  - `idx_telemetry_tenant_event_created`
  - `idx_telemetry_job`
- billing: `invoices(tenant_id, month)` unique

Add indexes only with clear query evidence; verify with `EXPLAIN ANALYZE`.

## 6) Migration Rules (Alembic)

- All schema changes go through Alembic revisions.
- Prefer additive changes first:
  - add columns/tables/indexes,
  - backfill safely,
  - then tighten constraints.
- Avoid destructive changes in a single release.
- Never use app startup `create_all` for production schema evolution.
- Each migration should include:
  - purpose,
  - rollback plan,
  - data backfill strategy (if any).

## 7) Data Retention / Privacy Coupling

- Retention must clear both DB references and storage objects.
- Input URLs should never be returned in normal job detail APIs.
- Presigned URL issuance should remain short-lived and audited.
- Kids data path must preserve shorter TTL and consent audit guarantees.

## 8) Pre-release DB Checklist

1. `alembic upgrade head` clean on empty DB.
2. `alembic upgrade head` clean on existing DB snapshot.
3. App starts without schema drift.
4. Retention cleanup and billing jobs run with expected transitions.
5. Slow query review for tenant dashboard and result pages.

