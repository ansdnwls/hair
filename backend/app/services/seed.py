from sqlalchemy.orm import Session

from ..auth import hash_password
from ..config import settings
from ..models import HairColor, HairStyle, Tenant, TenantSettings, TenantUser, User
from ..prompts import PROMPT_COLOR_FULLDYE_12_DEFAULT_COLORS


def seed_tenant_catalog(db: Session, tenant_id: str):
    if not db.query(TenantSettings).filter(TenantSettings.tenant_id == tenant_id).first():
        db.add(
            TenantSettings(
                tenant_id=tenant_id,
                monthly_cap_amount=settings.MONTHLY_CAP_DEFAULT_AMOUNT,
                unit_price_hair=0,
                unit_price_color=0,
                kids_retention_selfie_hours=6,
                kids_retention_result_hours=24,
                bug_report_retention_hours=24,
            )
        )

    if not db.query(HairColor).filter(HairColor.tenant_id == tenant_id).first():
        for i, c in enumerate(PROMPT_COLOR_FULLDYE_12_DEFAULT_COLORS):
            db.add(
                HairColor(
                    tenant_id=tenant_id,
                    name=c,
                    prompt_fragment=c,
                    sort_order=i,
                    is_active=True,
                )
            )

    if not db.query(HairStyle).filter(HairStyle.tenant_id == tenant_id).first():
        db.add(
            HairStyle(
                tenant_id=tenant_id,
                name='Default style catalog item',
                category='MVP',
                prompt_fragment='Catalog-only item (generation preset fixed in MVP)',
                sort_order=0,
                is_active=True,
            )
        )
    db.commit()


def seed_default_tenant_user(db: Session):
    owner = db.query(User).filter(User.email == settings.SEED_OWNER_EMAIL).first()
    if owner:
        return

    tenant = Tenant(name=settings.SEED_TENANT_NAME, slug='seed-salon')
    owner = User(email=settings.SEED_OWNER_EMAIL, password_hash=hash_password(settings.SEED_OWNER_PASSWORD))
    db.add_all([tenant, owner])
    db.flush()
    db.add(TenantUser(tenant_id=tenant.id, user_id=owner.id, role='OWNER', status='ACTIVE'))
    db.commit()
    seed_tenant_catalog(db, str(tenant.id))
