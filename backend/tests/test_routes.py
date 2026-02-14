from datetime import datetime, timedelta, timezone
import pathlib
import sys
import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKEND_ROOT = ROOT / 'backend'
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.database import get_db  # noqa: E402
from app.deps import get_current_identity  # noqa: E402
from app.models import BugReport, Job, JobVariant, TenantSettings  # noqa: E402
from app.routers import bug_reports, jobs  # noqa: E402
from app.tasks import run_retention_cleanup  # noqa: E402


class FakeQuery:
    def __init__(self, rows):
        self.rows = rows
        self._limit = None

    def join(self, *_args, **_kwargs):
        return self

    def filter(self, *_args, **_kwargs):
        return self

    def order_by(self, *_args, **_kwargs):
        return self

    def limit(self, value):
        self._limit = value
        return self

    def all(self):
        return self.rows if self._limit is None else self.rows[: self._limit]

    def first(self):
        return self.rows[0] if self.rows else None


class FakeDB:
    def __init__(self):
        self.saved = []
        self.job_rows = []
        self.variant_rows = []
        self.settings_rows = []
        self.bug_rows = []

    def query(self, model):
        if model is Job:
            return FakeQuery(self.job_rows)
        if model is JobVariant:
            return FakeQuery(self.variant_rows)
        if model is TenantSettings:
            return FakeQuery(self.settings_rows)
        if model is BugReport:
            return FakeQuery(self.bug_rows)
        return FakeQuery([])

    def add(self, row):
        self.saved.append(row)

    def commit(self):
        return None


def make_client(router, db):
    app = FastAPI()
    app.include_router(router)
    tenant_id = str(uuid.uuid4())
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_identity] = lambda: {
        'user_id': str(uuid.uuid4()),
        'tenant_id': tenant_id,
        'role': 'OWNER',
        'email': 'owner@test.local',
    }
    return TestClient(app)


def test_kids_job_requires_consent_hair():
    db = FakeDB()
    client = make_client(jobs.router, db)
    res = client.post(
        '/api/jobs/hair-grid',
        json={
            'input_image_url': 'http://example.com/u.png',
            'gender': 'male',
            'customer_type': 'KIDS',
            'guardian_consent': False,
        },
    )
    assert res.status_code == 400
    assert 'guardian_consent_required' in res.text


def test_kids_job_requires_consent_color():
    db = FakeDB()
    db.variant_rows = [
        JobVariant(
            id=uuid.uuid4(),
            job_id=uuid.uuid4(),
            slot_index=1,
            image_url='http://example.com/v.png',
            label='v1',
            meta_json={},
        )
    ]
    client = make_client(jobs.router, db)
    res = client.post(
        '/api/jobs/color-grid',
        json={
            'input_image_url': 'http://example.com/u.png',
            'selected_variant_id': str(db.variant_rows[0].id),
            'customer_type': 'KIDS',
            'guardian_consent': False,
        },
    )
    assert res.status_code == 400
    assert 'guardian_consent_required' in res.text


def test_input_url_ttl_differs_for_kids(monkeypatch):
    db = FakeDB()
    adult_job = Job(
        id=uuid.uuid4(),
        tenant_id=uuid.uuid4(),
        created_by_user_id=uuid.uuid4(),
        type='HAIR_GRID',
        customer_type='ADULT',
        guardian_consent=False,
        status='SUCCEEDED',
        idempotency_key='k-adult',
        input_image_url='http://storage.local/adult.png',
        grid_rows=5,
        grid_cols=4,
        meta_json={},
    )
    kids_job = Job(
        id=uuid.uuid4(),
        tenant_id=uuid.uuid4(),
        created_by_user_id=uuid.uuid4(),
        type='HAIR_GRID',
        customer_type='KIDS',
        guardian_consent=True,
        status='SUCCEEDED',
        idempotency_key='k-kids',
        input_image_url='http://storage.local/kids.png',
        grid_rows=1,
        grid_cols=3,
        meta_json={},
    )
    db.job_rows = [adult_job, kids_job]
    monkeypatch.setattr(jobs, 'presign_get', lambda _url, expires=120: f'https://signed.local/url?exp={expires}')
    client = make_client(jobs.router, db)

    adult_res = client.get(f'/api/jobs/{adult_job.id}/input-url')
    kids_res = client.get(f'/api/jobs/{kids_job.id}/input-url')
    assert adult_res.status_code == 200
    assert kids_res.status_code == 200
    assert adult_res.json()['ttl_seconds'] >= kids_res.json()['ttl_seconds']


def test_bug_report_expired_attachment_is_purged(monkeypatch):
    db = FakeDB()
    expired = datetime.now(timezone.utc) - timedelta(hours=7)
    report = BugReport(
        id=uuid.uuid4(),
        tenant_id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        customer_type='KIDS',
        guardian_consent=True,
        attachment_url='http://storage.local/bucket/bug-input.png',
        ttl_expires_at=expired,
        purge_status='PENDING',
        payload={'input_image_url': 'http://storage.local/bucket/bug-input.png'},
    )
    db.bug_rows = [report]

    monkeypatch.setattr('app.tasks.SessionLocal', lambda: db)
    monkeypatch.setattr('app.services.bug_reports.delete_object_url_with_retry', lambda *_args, **_kwargs: True)

    run_retention_cleanup()

    assert report.attachment_url is None
    assert report.purge_status == 'PURGED'
    assert report.payload.get('input_image_url') is None


def test_kids_share_is_blocked(monkeypatch):
    db = FakeDB()
    kids_job = Job(
        id=uuid.uuid4(),
        tenant_id=uuid.uuid4(),
        created_by_user_id=uuid.uuid4(),
        type='HAIR_GRID',
        customer_type='KIDS',
        guardian_consent=True,
        status='SUCCEEDED',
        idempotency_key='k-share',
        input_image_url='http://storage.local/kids.png',
        result_sheet_url='http://storage.local/result.png',
        grid_rows=1,
        grid_cols=3,
        meta_json={},
    )
    db.job_rows = [kids_job]
    monkeypatch.setattr(jobs, 'presign_get', lambda _url, expires=120: f'https://signed.local/url?exp={expires}')
    client = make_client(jobs.router, db)
    res = client.post(f'/api/jobs/{kids_job.id}/share-link')
    assert res.status_code == 403


def test_bug_report_post_returns_ttl():
    db = FakeDB()
    db.settings_rows = [
        TenantSettings(
            tenant_id=uuid.uuid4(),
            cta_label='예약/상담',
            retention_selfie_hours=24,
            retention_result_hours=72,
            kids_retention_selfie_hours=6,
            kids_retention_result_hours=24,
            bug_report_retention_hours=36,
            monthly_cap_amount=300000,
            unit_price_hair=0,
            unit_price_color=0,
        )
    ]
    client = make_client(bug_reports.router, db)
    res = client.post(
        '/api/bug-reports',
        json={
            'customer_type': 'KIDS',
            'guardian_consent': True,
            'description': 'preview bug',
            'input_image_url': 'http://storage.local/bucket/kids.png',
        },
    )
    assert res.status_code == 200
    assert res.json()['ttl_expires_at'] is not None
