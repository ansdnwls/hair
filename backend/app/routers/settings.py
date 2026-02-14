from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..config import settings as app_settings
from ..database import get_db
from ..deps import get_current_identity
from ..models import TenantSettings
from ..schemas import TenantSettingsPatchRequest
from ..services.provider import test_provider_connection

router = APIRouter(prefix='/api/tenant', tags=['tenant-settings'])


def serialize_settings(row: TenantSettings | None):
    provider_connected = bool(app_settings.get_ai_provider_api_key())
    provider_mode = app_settings.AI_PROVIDER_MODE

    if not row:
        return {
            'logo_url': None,
            'cta_label': '예약/상담',
            'cta_url': None,
            'retention_selfie_hours': 24,
            'retention_result_hours': 72,
            'kids_retention_selfie_hours': 6,
            'kids_retention_result_hours': 24,
            'bug_report_retention_hours': 24,
            'monthly_cap_amount': 300000,
            'ai_provider_mode': provider_mode,
            'ai_provider_connected': provider_connected,
        }

    return {
        'logo_url': row.logo_url,
        'cta_label': row.cta_label,
        'cta_url': row.cta_url,
        'retention_selfie_hours': row.retention_selfie_hours,
        'retention_result_hours': row.retention_result_hours,
        'kids_retention_selfie_hours': row.kids_retention_selfie_hours,
        'kids_retention_result_hours': row.kids_retention_result_hours,
        'bug_report_retention_hours': row.bug_report_retention_hours,
        'monthly_cap_amount': row.monthly_cap_amount,
        'ai_provider_mode': provider_mode,
        'ai_provider_connected': provider_connected,
    }


@router.get('/settings')
def get_settings(identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    row = db.query(TenantSettings).filter(TenantSettings.tenant_id == identity['tenant_id']).first()
    return serialize_settings(row)


@router.patch('/settings')
def patch_settings(body: TenantSettingsPatchRequest, identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    row = db.query(TenantSettings).filter(TenantSettings.tenant_id == identity['tenant_id']).first()
    if not row:
        row = TenantSettings(tenant_id=identity['tenant_id'])
        db.add(row)
        db.flush()

    patch = body.model_dump(exclude_unset=True)
    for key, value in patch.items():
        setattr(row, key, value)

    db.commit()
    db.refresh(row)
    return serialize_settings(row)


@router.post('/settings/test-provider')
def test_provider(identity=Depends(get_current_identity)):
    _ = identity
    return test_provider_connection()
