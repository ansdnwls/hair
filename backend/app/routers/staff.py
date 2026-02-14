from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import hash_password
from ..database import get_db
from ..deps import require_owner
from ..models import TenantUser, User
from ..schemas import StaffCreateRequest

router = APIRouter(prefix='/api/tenant/staff', tags=['staff'])


@router.get('')
def list_staff(identity=Depends(require_owner), db: Session = Depends(get_db)):
    rows = (
        db.query(TenantUser, User)
        .join(User, User.id == TenantUser.user_id)
        .filter(TenantUser.tenant_id == identity['tenant_id'])
        .all()
    )
    return [
        {
            'user_id': str(tu.user_id),
            'email': user.email,
            'role': tu.role,
            'status': tu.status,
        }
        for tu, user in rows
    ]


@router.post('')
def create_staff(body: StaffCreateRequest, identity=Depends(require_owner), db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == body.email).first()
    if existing_user:
        linked = (
            db.query(TenantUser)
            .filter(TenantUser.tenant_id == identity['tenant_id'], TenantUser.user_id == existing_user.id)
            .first()
        )
        if linked:
            raise HTTPException(status_code=400, detail='already_linked')
        tu = TenantUser(tenant_id=identity['tenant_id'], user_id=existing_user.id, role='STAFF', status='ACTIVE')
        db.add(tu)
        db.commit()
        return {'ok': True, 'user_id': str(existing_user.id)}

    user = User(email=body.email, password_hash=hash_password(body.password))
    db.add(user)
    db.flush()
    db.add(TenantUser(tenant_id=identity['tenant_id'], user_id=user.id, role='STAFF', status='ACTIVE'))
    db.commit()
    return {'ok': True, 'user_id': str(user.id)}


@router.post('/{user_id}/disable')
def disable_staff(user_id: str, identity=Depends(require_owner), db: Session = Depends(get_db)):
    tu = (
        db.query(TenantUser)
        .filter(TenantUser.tenant_id == identity['tenant_id'], TenantUser.user_id == user_id)
        .first()
    )
    if not tu:
        raise HTTPException(status_code=404, detail='not_found')
    if tu.role == 'OWNER':
        raise HTTPException(status_code=400, detail='cannot_disable_owner')
    tu.status = 'DISABLED'
    db.commit()
    return {'ok': True}
