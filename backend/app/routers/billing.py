from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_current_identity
from ..models import Invoice
from ..services.billing import compute_billing_summary

router = APIRouter(prefix='/api/billing', tags=['billing'])


@router.get('/summary')
def billing_summary(identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    return compute_billing_summary(db, identity['tenant_id'])


@router.get('/invoices')
def invoices(identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    rows = db.query(Invoice).filter(Invoice.tenant_id == identity['tenant_id']).order_by(Invoice.month.desc()).all()
    return [
        {
            'month': str(row.month),
            'signup_fee': row.signup_fee,
            'base_fee': row.base_fee,
            'usage_fee': row.usage_fee,
            'total': row.total,
            'status': row.status,
        }
        for row in rows
    ]
