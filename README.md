# Salon AI Style Sheet (B2B) MVP

Monorepo output:
- `frontend/` Next.js (App Router + Tailwind)
- `backend/` FastAPI
- `worker/` Celery
- `infra/` docker-compose (postgres, redis, minio)

## Run locally

1. Copy env template:
```bash
cp .env.example .env
```

2. Start services:
```bash
docker compose -f infra/docker-compose.yml up --build
```

3. Open:
- Frontend: `http://localhost:3000`
- Backend health: `http://localhost:8000/health`
- MinIO console: `http://localhost:9001` (`minioadmin` / `minioadmin`)

## Seed account

On backend startup, a seed tenant and owner are auto-created:
- tenant: `Seed Salon`
- email: `owner@seed.salon`
- password: `Passw0rd!`

You can override these with env vars:
- `SEED_TENANT_NAME`
- `SEED_OWNER_EMAIL`
- `SEED_OWNER_PASSWORD`

## API surface

Implemented endpoints:
- Auth: `/api/auth/signup-tenant`, `/api/auth/login`, `/api/auth/me`
- Catalog: `/api/tenant/hair-styles*`, `/api/tenant/hair-colors*`
- Settings: `/api/tenant/settings`
- Uploads: `/api/uploads/presign`
- Jobs: `/api/jobs/hair-grid`, `/api/jobs/color-grid`, `/api/jobs/{job_id}`, `/api/jobs/{job_id}/input-url`
- Billing: `/api/billing/summary`, `/api/billing/invoices`
- Consult cards: `/api/consult-cards`, `/api/consult-cards/{id}`
- Telemetry: `/api/telemetry`

## Database migrations (Alembic)

- Alembic config path: `backend/alembic.ini`
- Migration scripts path: `backend/alembic/versions`
- Initial revision: `0001_initial_schema`

Common commands:
```bash
cd backend
alembic -c alembic.ini upgrade head
alembic -c alembic.ini downgrade -1
alembic -c alembic.ini revision -m "your_change"
```

Notes:
- FastAPI startup no longer calls `Base.metadata.create_all`.
- Backend container runs `alembic upgrade head` before starting API.
- Maintenance guide: `docs/database-maintenance.md`
- Index audit SQL: `docs/sql/index-audit.sql`
- Migration writing template: `docs/migrations/migration-template.md`
- Alembic revision stub: `backend/alembic/templates/revision_template.py`

## Result page route

- Result route is unified to: `/tablet/jobs/[jobId]`
- Required API calls from result page:
  - `GET /api/auth/me`
  - `GET /api/jobs/{jobId}`
  - `GET /api/tenant/settings`
  - `GET /api/billing/summary`
- Polling behavior:
  - While `status` is `QUEUED`/`RUNNING` or `variants` are empty, page polls every 2 seconds.
  - `progress` is exposed from `GET /api/jobs/{jobId}` and shown in loading state.

## Kids mode policy

- Tablet capture supports customer type:
  - `ADULT`
  - `KIDS` (guardian consent required)
- For `KIDS` jobs:
  - `guardian_consent` must be true, otherwise job create API returns 400.
  - Default generation mode is reduced to `1x3` (few recommendations), not full 20-grid.
  - Share link UI is hidden by default.
  - Retention overrides apply:
    - selfie: 6h
    - result: 24h
- Input selfie URL protection:
  - `GET /api/jobs/{jobId}` does not expose input URL.
  - `GET /api/jobs/{jobId}/input-url` issues short-lived URL for staff comparison only.
- Input URL TTL:
  - ADULT: 600s
  - KIDS: 120s
- Every input URL issuance writes an audit event (`input_url_issued`) with:
  - `tenant_id`, `user_id`, `job_id`, `customer_type`, `issued_at`, `ttl_seconds`
- Share restriction:
  - `POST /api/jobs/{jobId}/share-link` is blocked with `403` for KIDS jobs.

## Retention hard delete

- Retention cleanup removes expired URLs from DB and also deletes underlying objects in storage.
- Deletion failures are retried and recorded as telemetry event `retention_delete_failed`.
- KIDS retention is always shorter than ADULT:
  - selfie 6h, result 24h

## Bug report attachment TTL

- `POST /api/bug-reports` returns `ttl_expires_at` for attachment purge time.
- KIDS attachment TTL is always clamped to 6h maximum.
- ADULT attachment TTL uses tenant setting (`bug_report_retention_hours`, default 24h).
- Auto-cleanup and manual delete-now both use the same purge function:
  - storage object delete
  - DB URL null + `PURGED` status
  - telemetry event: `bug_report_attachment_purged`
- On deletion failure:
  - retry is attempted
  - event `bug_report_attachment_delete_failed` is written
- `GET /api/bug-reports/{id}` exposes attachment status (`PURGED` -> "ì²¨ë? ?ë™ ?? œ?? semantics).

## Logging and signature safety

- Backend container runs `uvicorn` with `--no-access-log` to avoid logging signed query parameters.
- Audit/telemetry payloads do not store full presigned query strings.
- Provider API key is server-side only and is never sent to frontend.
- Live provider errors are sanitized to avoid leaking provider response bodies or secrets.

## API key security checklist

- Never put provider API keys in frontend env (`NEXT_PUBLIC_*`).
- Store keys only in backend/worker runtime secret manager or environment.
- Prefer file-mounted secret (`AI_PROVIDER_API_KEY_FILE`) over plain env in production.
- Rotate API keys periodically and immediately after suspected exposure.
- Restrict provider key scope/IP/referrer in provider console when available.

## Notes

- Hair prompts (`PROMPT_HAIR_MALE_20`, `PROMPT_HAIR_FEMALE_20`) are stored verbatim in `backend/app/prompts.py` and passed unchanged to hair generation.
- Current provider mode defaults to `AI_PROVIDER_MODE=mock` and returns deterministic mock grids.
- To run real image generation (`live` adapter already wired), set:
  - `AI_PROVIDER_MODE=live`
  - `AI_PROVIDER_API_KEY_FILE=/run/secrets/ai_provider_api_key` (recommended)
  - `AI_PROVIDER_API_KEY=...` (fallback)
  - `AI_PROVIDER_BASE_URL=...`
  - `AI_PROVIDER_HEALTH_ENDPOINT=/health` (used by "?°ê²° ?ŒìŠ¤??)
  - `AI_PROVIDER_HAIR_ENDPOINT` / `AI_PROVIDER_COLOR_ENDPOINT`
  - optional: `AI_PROVIDER_AUTH_HEADER`, `AI_PROVIDER_AUTH_PREFIX`, `AI_PROVIDER_TIMEOUT_SECONDS`
- The adapter accepts provider responses with image URL or base64 image fields.
- `usage_events` are created only when job status becomes `SUCCEEDED`.
- Job creation is blocked when `estimated_amount >= monthly_cap_amount`.
- Job result and variants are returned as pre-signed GET URLs.
- Original input image URL is not returned from `GET /api/jobs/{jobId}`.
- Original comparison uses `GET /api/jobs/{jobId}/input-url` with short TTL.
- This policy reduces exposure of selfie URLs in logs/screenshots/shares.
- New tenant signup auto-seeds 12 default full-dye colors.

## Local validation commands

- Backend syntax check:
```bash
python -m py_compile backend/app/*.py
```
- Frontend typecheck:
```bash
npm --prefix frontend run typecheck
```
- Backend tests:
```bash
pytest backend/tests -q
```

## Retention/Billing batch (MVP status)

Data model is present for retention and monthly invoice snapshots, but scheduled cron/beat jobs are left as follow-up.
## Tablet capture real-data flow

- Route: `/tablet/capture`
- Runtime flow:
  1. Reads `customer_type` and `guardian_consent` from `sessionStorage`.
  2. Calls `POST /api/uploads/presign`.
  3. Uploads image with `PUT` to `upload_url`.
  4. Calls `POST /api/jobs/hair-grid` with `input_image_url`, `gender`, `customer_type`, `guardian_consent`.
  5. Redirects to `/tablet/jobs/{job_id}`.
- If JWT is missing, redirects to `/login?returnUrl=/tablet/capture`.
- `Start New Customer` resets session-scoped customer type and consent state.

## Preflight (release check)

Run all release checks in one command:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/preflight.ps1 -SkipDocker
```

Include Docker availability check:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/preflight.ps1
```

## Runtime smoke (server up)

After backend is running, execute policy-focused API smoke checks:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/runtime-smoke.ps1
```

Optional parameters:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/runtime-smoke.ps1 -ApiBase http://localhost:8000 -Email owner@seed.salon -Password Passw0rd!
```

## Live generation quick test

1. Set provider env in `.env` (or docker env):
   - `AI_PROVIDER_MODE=live`
   - `AI_PROVIDER_API_KEY_FILE=/run/secrets/ai_provider_api_key` (recommended)
   - `AI_PROVIDER_API_KEY=...` (fallback)
   - `AI_PROVIDER_BASE_URL=...`
2. Restart backend/worker:
```powershell
docker compose -f infra/docker-compose.yml up -d --build backend worker
```
3. Test flow:
   - Login -> `/tablet/capture`
   - Upload selfie -> generate hair grid
   - If provider integration fails, job detail `reason`/`error` in `GET /api/jobs/{jobId}` will include adapter error.

## Tenant branding header

- After login, the top header shows tenant branding on all pages.
- Configure branding in `/console/settings`:
  - Enter an image URL (`http/https`) in `logo_url` to render logo image.
  - Enter plain text in `logo_url` to render text branding (no image).

## Release gate (one command)

Run static checks + runtime smoke in sequence:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/release-gate.ps1
```

If docker compose is already running:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/release-gate.ps1 -SkipDockerComposeUp
```

