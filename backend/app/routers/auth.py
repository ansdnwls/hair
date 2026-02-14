from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import create_access_token, hash_password, verify_password
from ..database import get_db
from ..deps import get_current_identity
from ..models import Tenant, TenantUser, User
from ..schemas import LoginRequest, SignupTenantRequest
from ..services.seed import seed_tenant_catalog

router = APIRouter(prefix='/api/auth', tags=['auth'])


def slugify(name: str) -> str:
    return name.strip().lower().replace(' ', '-')


@router.post('/signup-tenant')
def signup_tenant(body: SignupTenantRequest, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == body.owner_email).first():
        raise HTTPException(status_code=400, detail='Email already exists')

    base_slug = slugify(body.tenant_name)
    slug = base_slug
    i = 1
    while db.query(Tenant).filter(Tenant.slug == slug).first():
        i += 1
        slug = f'{base_slug}-{i}'

    tenant = Tenant(name=body.tenant_name, slug=slug)
    user = User(email=body.owner_email, password_hash=hash_password(body.password))
    db.add_all([tenant, user])
    db.flush()
    db.add(TenantUser(tenant_id=tenant.id, user_id=user.id, role='OWNER', status='ACTIVE'))
    db.commit()

    seed_tenant_catalog(db, str(tenant.id))

    jwt = create_access_token(str(user.id), str(tenant.id), 'OWNER')
    return {'jwt': jwt, 'tenant': {'id': str(tenant.id), 'name': tenant.name, 'slug': tenant.slug}}


@router.post('/login')
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail='Invalid credentials')

    tu = db.query(TenantUser).filter(TenantUser.user_id == user.id, TenantUser.status == 'ACTIVE').first()
    if not tu:
        raise HTTPException(status_code=403, detail='No active tenant role')

    jwt = create_access_token(str(user.id), str(tu.tenant_id), tu.role)
    return {'jwt': jwt, 'tenant': {'id': str(tu.tenant_id)}, 'role': tu.role}


@router.get('/me')
def me(identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    tenant = db.query(Tenant).filter(Tenant.id == identity['tenant_id']).first()
    return {
        'user': {'id': identity['user_id'], 'email': identity['email']},
        'tenant': {'id': identity['tenant_id'], 'name': tenant.name if tenant else None},
        'role': identity['role'],
    }
