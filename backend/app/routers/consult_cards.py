from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_identity
from ..models import ConsultCard, Job, JobVariant
from ..schemas import ConsultCardCreateRequest
from ..services.storage import presign_get

router = APIRouter(prefix='/api/consult-cards', tags=['consult-cards'])


@router.post('')
def create_consult_card(body: ConsultCardCreateRequest, identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == body.job_id, Job.tenant_id == identity['tenant_id']).first()
    if not job:
        raise HTTPException(status_code=404, detail='job_not_found')

    variant = (
        db.query(JobVariant)
        .join(Job, Job.id == JobVariant.job_id)
        .filter(JobVariant.id == body.variant_id, Job.tenant_id == identity['tenant_id'])
        .first()
    )
    if not variant:
        raise HTTPException(status_code=404, detail='variant_not_found')

    row = ConsultCard(
        tenant_id=identity['tenant_id'],
        user_id=identity['user_id'],
        job_id=body.job_id,
        variant_id=body.variant_id,
        note=body.note,
    )
    db.add(row)
    db.commit()
    return {'ok': True, 'id': str(row.id)}


@router.get('')
def list_consult_cards(
    limit: int = Query(default=20, ge=1, le=100),
    cursor: str | None = Query(default=None),
    identity=Depends(get_current_identity),
    db: Session = Depends(get_db),
):
    q = db.query(ConsultCard).filter(ConsultCard.tenant_id == identity['tenant_id']).order_by(ConsultCard.created_at.desc())
    if cursor:
        cursor_row = (
            db.query(ConsultCard)
            .filter(ConsultCard.id == cursor, ConsultCard.tenant_id == identity['tenant_id'])
            .first()
        )
        if cursor_row:
            q = q.filter(ConsultCard.created_at < cursor_row.created_at)

    rows = q.limit(limit).all()
    next_cursor = str(rows[-1].id) if rows else None
    return {
        'items': [
            {
                'id': str(row.id),
                'created_at': row.created_at.isoformat(),
                'job_id': str(row.job_id),
                'variant_id': str(row.variant_id),
                'note_preview': (row.note or '')[:80],
            }
            for row in rows
        ],
        'next_cursor': next_cursor,
    }


@router.get('/{card_id}')
def get_consult_card(card_id: str, identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    row = db.query(ConsultCard).filter(ConsultCard.id == card_id, ConsultCard.tenant_id == identity['tenant_id']).first()
    if not row:
        raise HTTPException(status_code=404, detail='consult_card_not_found')

    variant = (
        db.query(JobVariant)
        .join(Job, Job.id == JobVariant.job_id)
        .filter(JobVariant.id == row.variant_id, Job.tenant_id == identity['tenant_id'])
        .first()
    )
    if not variant:
        raise HTTPException(status_code=404, detail='variant_not_found')

    return {
        'id': str(row.id),
        'created_at': row.created_at.isoformat(),
        'job_id': str(row.job_id),
        'variant_id': str(row.variant_id),
        'note': row.note,
        'variant': {
            'id': str(variant.id),
            'slot_index': variant.slot_index,
            'label': variant.label,
            'image_url': presign_get(variant.image_url),
        },
    }
