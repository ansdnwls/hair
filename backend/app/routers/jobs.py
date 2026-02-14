import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_identity
from ..models import ConsentLog, HairColor, Job, JobVariant, TelemetryEvent
from ..prompts import (
    KIDS_COLOR_SINGLE_OR_FEW_TEMPLATE,
    KIDS_HAIR_SINGLE_OR_FEW_TEMPLATE,
    PROMPT_COLOR_FULLDYE_12_TEMPLATE,
)
from ..schemas import ColorGridRequest, HairGridRequest
from ..services.billing import cap_reached, compute_billing_summary
from ..services.storage import presign_get
from ..tasks import run_job

router = APIRouter(prefix='/api/jobs', tags=['jobs'])
INPUT_URL_TTL_ADULT_SECONDS = 600
INPUT_URL_TTL_KIDS_SECONDS = 120
SHARE_URL_TTL_SECONDS = 1800


def _enqueue_job(db: Session, job: Job):
    db.add(job)
    db.commit()
    run_job.delay(str(job.id))


def _validate_customer_type(customer_type: str, guardian_consent: bool):
    if customer_type not in ('ADULT', 'KIDS'):
        raise HTTPException(status_code=400, detail='customer_type must be ADULT|KIDS')
    if customer_type == 'KIDS' and not guardian_consent:
        raise HTTPException(status_code=400, detail='guardian_consent_required')


@router.post('/hair-grid')
def create_hair_job(
    body: HairGridRequest,
    identity=Depends(get_current_identity),
    db: Session = Depends(get_db),
    x_idempotency_key: str | None = Header(default=None),
):
    if body.gender not in ('male', 'female'):
        raise HTTPException(status_code=400, detail='gender must be male|female')
    _validate_customer_type(body.customer_type, body.guardian_consent)

    summary = compute_billing_summary(db, identity['tenant_id'])
    if cap_reached(summary):
        raise HTTPException(status_code=402, detail='cap_reached')

    idem = x_idempotency_key or str(uuid.uuid4())
    existing = db.query(Job).filter(Job.idempotency_key == idem).first()
    if existing:
        return {'job_id': str(existing.id)}

    job = Job(
        tenant_id=identity['tenant_id'],
        created_by_user_id=identity['user_id'],
        type='HAIR_GRID',
        customer_type=body.customer_type,
        guardian_consent=body.guardian_consent,
        status='QUEUED',
        idempotency_key=idem,
        input_image_url=body.input_image_url,
        grid_rows=1 if body.customer_type == 'KIDS' else 5,
        grid_cols=3 if body.customer_type == 'KIDS' else 4,
        meta_json={
            'gender': body.gender,
            'customer_type': body.customer_type,
            'guardian_consent': body.guardian_consent,
            'kids_prompt': KIDS_HAIR_SINGLE_OR_FEW_TEMPLATE if body.customer_type == 'KIDS' else None,
        },
    )
    _enqueue_job(db, job)
    if body.customer_type == 'KIDS' and body.guardian_consent:
        db.add(
            ConsentLog(
                tenant_id=identity['tenant_id'],
                user_id=identity['user_id'],
                job_id=job.id,
                consent_text_version='kids_guardian_v1',
            )
        )
        db.commit()
    return {'job_id': str(job.id)}


@router.post('/color-grid')
def create_color_job(
    body: ColorGridRequest,
    identity=Depends(get_current_identity),
    db: Session = Depends(get_db),
    x_idempotency_key: str | None = Header(default=None),
):
    _validate_customer_type(body.customer_type, body.guardian_consent)
    summary = compute_billing_summary(db, identity['tenant_id'])
    if cap_reached(summary):
        raise HTTPException(status_code=402, detail='cap_reached')

    selected = (
        db.query(JobVariant)
        .join(Job, Job.id == JobVariant.job_id)
        .filter(Job.tenant_id == identity['tenant_id'], JobVariant.id == body.selected_variant_id)
        .first()
    )
    if not selected:
        raise HTTPException(status_code=404, detail='selected_variant_not_found')

    colors = (
        db.query(HairColor)
        .filter(HairColor.tenant_id == identity['tenant_id'], HairColor.is_active.is_(True))
        .order_by(HairColor.sort_order.asc())
        .all()
    )
    fragments = [c.prompt_fragment for c in colors]
    if not fragments:
        raise HTTPException(status_code=400, detail='no_active_hair_colors')
    while len(fragments) < 12:
        fragments.append(fragments[-1])
    fragments = fragments[:12]

    if body.customer_type == 'KIDS':
        kids_slots = fragments[:3] if len(fragments) >= 3 else (fragments + [fragments[-1]] * (3 - len(fragments)))
        prompt = f"{KIDS_COLOR_SINGLE_OR_FEW_TEMPLATE}\nColors: 1) {kids_slots[0]} 2) {kids_slots[1]} 3) {kids_slots[2]}"
        grid_rows, grid_cols = 1, 3
    else:
        prompt = PROMPT_COLOR_FULLDYE_12_TEMPLATE
        for i, fragment in enumerate(fragments, start=1):
            prompt = prompt.replace(f'{{{{COLOR_{i}}}}}', fragment)
        grid_rows, grid_cols = 4, 3

    idem = x_idempotency_key or str(uuid.uuid4())
    existing = db.query(Job).filter(Job.idempotency_key == idem).first()
    if existing:
        return {'job_id': str(existing.id)}

    job = Job(
        tenant_id=identity['tenant_id'],
        created_by_user_id=identity['user_id'],
        type='COLOR_GRID',
        customer_type=body.customer_type,
        guardian_consent=body.guardian_consent,
        status='QUEUED',
        idempotency_key=idem,
        input_image_url=body.input_image_url,
        grid_rows=grid_rows,
        grid_cols=grid_cols,
        meta_json={
            'selected_variant_id': body.selected_variant_id,
            'render_prompt': prompt,
            'customer_type': body.customer_type,
            'guardian_consent': body.guardian_consent,
        },
    )
    _enqueue_job(db, job)
    if body.customer_type == 'KIDS' and body.guardian_consent:
        db.add(
            ConsentLog(
                tenant_id=identity['tenant_id'],
                user_id=identity['user_id'],
                job_id=job.id,
                consent_text_version='kids_guardian_v1',
            )
        )
        db.commit()
    return {'job_id': str(job.id)}


@router.get('/{job_id}')
def get_job(job_id: str, identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id, Job.tenant_id == identity['tenant_id']).first()
    if not job:
        raise HTTPException(status_code=404, detail='job_not_found')

    variants = (
        db.query(JobVariant)
        .filter(JobVariant.job_id == job.id)
        .order_by(JobVariant.slot_index.asc())
        .all()
    )

    payload = {
        'id': str(job.id),
        'status': job.status,
        'type': job.type,
        'customer_type': job.customer_type,
        'guardian_consent': job.guardian_consent,
        'progress': int((job.meta_json or {}).get('progress', 0)),
        'result_sheet_url': presign_get(job.result_sheet_url) if job.result_sheet_url else None,
        'meta': job.meta_json or {},
        'variants': [
            {
                'id': str(v.id),
                'slot_index': v.slot_index,
                'image_url': presign_get(v.image_url),
                'label': v.label,
                'meta': v.meta_json or {},
            }
            for v in variants
        ],
    }

    if job.status == 'FAILED':
        payload['reason'] = (job.meta_json or {}).get('reason') or (job.meta_json or {}).get('error') or 'generation_failed'

    return payload


@router.get('/{job_id}/input-url')
def get_job_input_url(job_id: str, identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    if identity['role'] not in ('OWNER', 'STAFF'):
        raise HTTPException(status_code=403, detail='forbidden')

    job = db.query(Job).filter(Job.id == job_id, Job.tenant_id == identity['tenant_id']).first()
    if not job:
        raise HTTPException(status_code=404, detail='job_not_found')

    ttl = INPUT_URL_TTL_KIDS_SECONDS if job.customer_type == 'KIDS' else INPUT_URL_TTL_ADULT_SECONDS
    signed = presign_get(job.input_image_url, expires=ttl)
    db.add(
        TelemetryEvent(
            tenant_id=identity['tenant_id'],
            user_id=identity['user_id'],
            job_id=job.id,
            event='input_url_issued',
            payload={
                'customer_type': job.customer_type,
                'ttl_seconds': ttl,
                'issued_at': datetime.now(timezone.utc).isoformat(),
            },
        )
    )
    db.commit()
    return {'input_image_url': signed, 'ttl_seconds': ttl}


@router.post('/{job_id}/share-link')
def create_share_link(job_id: str, identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id, Job.tenant_id == identity['tenant_id']).first()
    if not job:
        raise HTTPException(status_code=404, detail='job_not_found')
    if job.customer_type == 'KIDS':
        raise HTTPException(status_code=403, detail='kids_share_blocked')
    if not job.result_sheet_url:
        raise HTTPException(status_code=400, detail='result_not_ready')
    return {'share_url': presign_get(job.result_sheet_url, expires=SHARE_URL_TTL_SECONDS)}
