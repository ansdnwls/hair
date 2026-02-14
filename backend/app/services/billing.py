from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from ..config import settings
from ..models import TenantSettings, UsageEvent


def compute_billing_summary(db: Session, tenant_id: str):
    conf = db.query(TenantSettings).filter(TenantSettings.tenant_id == tenant_id).first()
    if not conf:
        return {
            'base_fee': settings.MONTHLY_BASE_FEE,
            'cap': settings.MONTHLY_CAP_DEFAULT_AMOUNT,
            'usage_counts': {'hair': 0, 'color': 0},
            'unit_prices': {'hair': 0, 'color': 0},
            'estimated_amount': settings.MONTHLY_BASE_FEE,
        }

    month_start = date.today().replace(day=1)
    hair = (
        db.query(func.coalesce(func.sum(UsageEvent.units), 0))
        .filter(
            UsageEvent.tenant_id == tenant_id,
            UsageEvent.kind == 'HAIR',
            UsageEvent.created_at >= month_start,
        )
        .scalar()
    )
    color = (
        db.query(func.coalesce(func.sum(UsageEvent.units), 0))
        .filter(
            UsageEvent.tenant_id == tenant_id,
            UsageEvent.kind == 'COLOR',
            UsageEvent.created_at >= month_start,
        )
        .scalar()
    )

    estimated = settings.MONTHLY_BASE_FEE + hair * conf.unit_price_hair + color * conf.unit_price_color
    return {
        'base_fee': settings.MONTHLY_BASE_FEE,
        'cap': conf.monthly_cap_amount,
        'usage_counts': {'hair': int(hair), 'color': int(color)},
        'unit_prices': {'hair': conf.unit_price_hair, 'color': conf.unit_price_color},
        'estimated_amount': estimated,
    }


def cap_reached(summary: dict) -> bool:
    return summary['estimated_amount'] >= summary['cap']
