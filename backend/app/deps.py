from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .auth import decode_token
from .database import get_db
from .models import TenantUser, User

security = HTTPBearer()


def get_current_identity(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
):
    payload = decode_token(credentials.credentials)
    user = db.query(User).filter(User.id == payload['sub']).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='User not found')

    tu = (
        db.query(TenantUser)
        .filter(
            TenantUser.tenant_id == payload['tenant_id'],
            TenantUser.user_id == payload['sub'],
            TenantUser.status == 'ACTIVE',
        )
        .first()
    )
    if not tu:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Inactive tenant user')

    return {
        'user_id': payload['sub'],
        'tenant_id': payload['tenant_id'],
        'role': payload['role'],
        'email': user.email,
    }


def require_owner(identity=Depends(get_current_identity)):
    if identity['role'] != 'OWNER':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Owner only')
    return identity
