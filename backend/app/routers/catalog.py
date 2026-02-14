from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_identity
from ..models import HairColor, HairStyle
from ..schemas import HairColorCreate, HairColorPatch, HairStyleCreate, HairStylePatch, ReorderRequest

router = APIRouter(prefix='/api/tenant', tags=['catalog'])


def _tenant_filter(model, db: Session, tenant_id: str):
    return db.query(model).filter(model.tenant_id == tenant_id)


@router.get('/hair-styles')
def list_hair_styles(identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    rows = _tenant_filter(HairStyle, db, identity['tenant_id']).order_by(HairStyle.sort_order.asc()).all()
    return rows


@router.post('/hair-styles')
def create_hair_style(body: HairStyleCreate, identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    row = HairStyle(tenant_id=identity['tenant_id'], **body.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.patch('/hair-styles/{item_id}')
def patch_hair_style(item_id: str, body: HairStylePatch, identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    row = _tenant_filter(HairStyle, db, identity['tenant_id']).filter(HairStyle.id == item_id).first()
    if not row:
        raise HTTPException(status_code=404, detail='Not found')
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(row, k, v)
    db.commit()
    db.refresh(row)
    return row


@router.post('/hair-styles/reorder')
def reorder_hair_styles(body: ReorderRequest, identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    for idx, item_id in enumerate(body.ordered_ids):
        row = _tenant_filter(HairStyle, db, identity['tenant_id']).filter(HairStyle.id == item_id).first()
        if row:
            row.sort_order = idx
    db.commit()
    return {'ok': True}


@router.get('/hair-colors')
def list_hair_colors(identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    rows = _tenant_filter(HairColor, db, identity['tenant_id']).order_by(HairColor.sort_order.asc()).all()
    return rows


@router.post('/hair-colors')
def create_hair_color(body: HairColorCreate, identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    row = HairColor(tenant_id=identity['tenant_id'], **body.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.patch('/hair-colors/{item_id}')
def patch_hair_color(item_id: str, body: HairColorPatch, identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    row = _tenant_filter(HairColor, db, identity['tenant_id']).filter(HairColor.id == item_id).first()
    if not row:
        raise HTTPException(status_code=404, detail='Not found')
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(row, k, v)
    db.commit()
    db.refresh(row)
    return row


@router.post('/hair-colors/reorder')
def reorder_hair_colors(body: ReorderRequest, identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    for idx, item_id in enumerate(body.ordered_ids):
        row = _tenant_filter(HairColor, db, identity['tenant_id']).filter(HairColor.id == item_id).first()
        if row:
            row.sort_order = idx
    db.commit()
    return {'ok': True}
