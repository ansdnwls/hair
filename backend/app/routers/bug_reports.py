from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_identity
from ..models import BugReport, TenantSettings
from ..schemas import BugReportCreateRequest
from ..services.bug_reports import purge_bug_report_attachment

router = APIRouter(prefix='/api/bug-reports', tags=['bug-reports'])


@router.post('')
def create_bug_report(body: BugReportCreateRequest, identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    if body.customer_type not in ('ADULT', 'KIDS'):
        raise HTTPException(status_code=400, detail='customer_type must be ADULT|KIDS')
    if body.customer_type == 'KIDS' and body.input_image_url and not body.guardian_consent:
        raise HTTPException(status_code=400, detail='kids_input_attachment_requires_consent')

    settings = db.query(TenantSettings).filter(TenantSettings.tenant_id == identity['tenant_id']).first()
    adult_ttl = settings.bug_report_retention_hours if settings else 24
    ttl_hours = min(adult_ttl, 6) if body.customer_type == 'KIDS' else adult_ttl
    ttl_expires_at = None
    if body.input_image_url:
        ttl_expires_at = datetime.now(timezone.utc) + timedelta(hours=ttl_hours)

    payload = {
        'description': body.description,
        'input_image_url': body.input_image_url,
        'attachment_ttl_hours': ttl_hours if body.input_image_url else None,
    }
    row = BugReport(
        tenant_id=identity['tenant_id'],
        user_id=identity['user_id'],
        customer_type=body.customer_type,
        guardian_consent=body.guardian_consent,
        attachment_url=body.input_image_url,
        ttl_expires_at=ttl_expires_at,
        purge_status='PENDING',
        payload=payload,
    )
    db.add(row)
    db.commit()
    return {'ok': True, 'id': str(row.id), 'ttl_expires_at': row.ttl_expires_at.isoformat() if row.ttl_expires_at else None}


@router.get('/{report_id}')
def get_bug_report(report_id: str, identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    row = db.query(BugReport).filter(BugReport.id == report_id, BugReport.tenant_id == identity['tenant_id']).first()
    if not row:
        raise HTTPException(status_code=404, detail='bug_report_not_found')
    status_text = '첨부 자동 삭제됨' if row.purge_status == 'PURGED' else row.purge_status
    return {
        'id': str(row.id),
        'customer_type': row.customer_type,
        'guardian_consent': row.guardian_consent,
        'status': status_text,
        'ttl_expires_at': row.ttl_expires_at.isoformat() if row.ttl_expires_at else None,
        'attachment_exists': bool(row.attachment_url),
        'payload': row.payload,
    }


@router.post('/{report_id}/delete-now')
def delete_bug_attachment_now(report_id: str, identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    row = db.query(BugReport).filter(BugReport.id == report_id, BugReport.tenant_id == identity['tenant_id']).first()
    if not row:
        raise HTTPException(status_code=404, detail='bug_report_not_found')
    purge_bug_report_attachment(db, row, reason='manual_delete_now')
    return {'ok': True}
