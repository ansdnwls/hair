import os
from datetime import datetime, timedelta, timezone

from celery import Celery
from sqlalchemy.orm import Session

from .config import settings
from .database import SessionLocal
from .models import BugReport, Job, JobVariant, TelemetryEvent, TenantSettings, UsageEvent
from .prompts import PROMPT_HAIR_FEMALE_20, PROMPT_HAIR_MALE_20
from .services.grid import split_grid
from .services.bug_reports import purge_bug_report_attachment
from .services.provider import generate_color_grid, generate_hair_grid
from .services.storage import delete_object_url_with_retry, upload_bytes

celery_app = Celery('hairproject_worker', broker=os.getenv('REDIS_URL', 'redis://redis:6379/0'))
celery_app.conf.update(result_backend=os.getenv('REDIS_URL', 'redis://redis:6379/0'))


def _sanitize_error_text(raw: str) -> str:
    text = raw or ''
    secret = settings.get_ai_provider_api_key()
    if secret:
        text = text.replace(secret, '[REDACTED]')
    return text[:500]


@celery_app.task(name='run_job', bind=True, max_retries=1)
def run_job(self, job_id: str):
    db: Session = SessionLocal()
    try:
        def set_progress(job_obj: Job, progress: int):
            job_obj.meta_json = {**(job_obj.meta_json or {}), 'progress': progress}
            db.commit()

        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return

        job.status = 'RUNNING'
        db.commit()
        set_progress(job, 10)

        if job.type == 'HAIR_GRID':
            if job.customer_type == 'KIDS' and job.meta_json.get('kids_prompt'):
                prompt = job.meta_json.get('kids_prompt')
            else:
                prompt = PROMPT_HAIR_MALE_20 if job.meta_json.get('gender') == 'male' else PROMPT_HAIR_FEMALE_20
            image_bytes = generate_hair_grid(prompt, job.input_image_url)
            usage_kind = 'HAIR'
        else:
            prompt = job.meta_json.get('render_prompt', '')
            selected_variant_id = (job.meta_json or {}).get('selected_variant_id')
            selected_variant = db.query(JobVariant).filter(JobVariant.id == selected_variant_id).first() if selected_variant_id else None
            image_bytes = generate_color_grid(prompt, job.input_image_url, selected_variant.image_url if selected_variant else None)
            usage_kind = 'COLOR'
        set_progress(job, 40)

        sheet_key = f"results/{job.id}/sheet.png"
        sheet_url = upload_bytes(sheet_key, image_bytes)
        job.result_sheet_url = sheet_url
        set_progress(job, 70)

        tiles = split_grid(image_bytes, job.grid_rows, job.grid_cols)
        if job.customer_type == 'KIDS' and len(tiles) < 2:
            job.status = 'FAILED'
            job.meta_json = {**(job.meta_json or {}), 'reason': 'variant_crop_failed', 'progress': 100}
            db.commit()
            return
        for i, tile in enumerate(tiles, start=1):
            variant_url = upload_bytes(f"results/{job.id}/variants/{i}.png", tile)
            db.add(
                JobVariant(
                    job_id=job.id,
                    slot_index=i,
                    image_url=variant_url,
                    label=f'Slot {i}',
                    meta_json={},
                )
            )
        set_progress(job, 90)

        job.status = 'SUCCEEDED'
        job.meta_json = {**(job.meta_json or {}), 'progress': 100}
        db.add(
            UsageEvent(
                tenant_id=job.tenant_id,
                job_id=job.id,
                units=1,
                kind=usage_kind,
                model='mock-provider',
                prompt_version='v1',
            )
        )
        db.commit()
    except Exception as exc:
        job = db.query(Job).filter(Job.id == job_id).first()
        if job:
            job.status = 'FAILED'
            job.meta_json = {**(job.meta_json or {}), 'error': _sanitize_error_text(str(exc)), 'progress': 100}
            db.commit()
        raise self.retry(exc=exc)
    finally:
        close_fn = getattr(db, 'close', None)
        if callable(close_fn):
            close_fn()


@celery_app.task(name='run_retention_cleanup')
def run_retention_cleanup():
    db: Session = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        jobs = db.query(Job).all()
        for job in jobs:
            settings = db.query(TenantSettings).filter(TenantSettings.tenant_id == job.tenant_id).first()
            if not settings:
                continue

            selfie_hours = settings.retention_selfie_hours
            result_hours = settings.retention_result_hours
            if job.customer_type == 'KIDS':
                selfie_hours = settings.kids_retention_selfie_hours
                result_hours = settings.kids_retention_result_hours

            selfie_expired = job.created_at.replace(tzinfo=timezone.utc) < now - timedelta(hours=selfie_hours)
            result_expired = job.created_at.replace(tzinfo=timezone.utc) < now - timedelta(hours=result_hours)

            if selfie_expired and job.input_image_url:
                ok = delete_object_url_with_retry(job.input_image_url, retries=3, delay_seconds=1)
                if not ok:
                    db.add(
                        TelemetryEvent(
                            tenant_id=job.tenant_id,
                            user_id=None,
                            job_id=job.id,
                            event='retention_delete_failed',
                            payload={'target': 'input_image_url'},
                        )
                    )
                job.input_image_url = ''

            if result_expired:
                if job.result_sheet_url:
                    ok = delete_object_url_with_retry(job.result_sheet_url, retries=3, delay_seconds=1)
                    if not ok:
                        db.add(
                            TelemetryEvent(
                                tenant_id=job.tenant_id,
                                user_id=None,
                                job_id=job.id,
                                event='retention_delete_failed',
                                payload={'target': 'result_sheet_url'},
                            )
                        )
                    job.result_sheet_url = None
                variants = db.query(JobVariant).filter(JobVariant.job_id == job.id).all()
                for variant in variants:
                    if variant.image_url:
                        ok = delete_object_url_with_retry(variant.image_url, retries=3, delay_seconds=1)
                        if not ok:
                            db.add(
                                TelemetryEvent(
                                    tenant_id=job.tenant_id,
                                    user_id=None,
                                    job_id=job.id,
                                    event='retention_delete_failed',
                                    payload={'target': 'variant_image_url', 'variant_id': str(variant.id)},
                                )
                            )
                    variant.image_url = ''

        bug_reports = db.query(BugReport).all()
        for report in bug_reports:
            if not report.ttl_expires_at:
                continue
            expires_at = report.ttl_expires_at
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            if expires_at <= now and report.purge_status != 'PURGED':
                purge_bug_report_attachment(db, report, reason='retention_cleanup')

        db.commit()
    finally:
        close_fn = getattr(db, 'close', None)
        if callable(close_fn):
            close_fn()
