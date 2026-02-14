import uuid
from datetime import datetime

from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, Index, Integer, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class Tenant(Base):
    __tablename__ = 'tenants'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    slug: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class User(Base):
    __tablename__ = 'users'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class TenantUser(Base):
    __tablename__ = 'tenant_users'

    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('tenants.id'), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('users.id'), primary_key=True)
    role: Mapped[str] = mapped_column(Enum('OWNER', 'STAFF', name='role_enum'), nullable=False)
    status: Mapped[str] = mapped_column(Enum('ACTIVE', 'DISABLED', name='tenant_user_status_enum'), default='ACTIVE')


class TenantSettings(Base):
    __tablename__ = 'tenant_settings'

    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('tenants.id'), primary_key=True)
    logo_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    cta_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    cta_label: Mapped[str] = mapped_column(Text, default='예약/상담')
    retention_selfie_hours: Mapped[int] = mapped_column(Integer, default=24)
    retention_result_hours: Mapped[int] = mapped_column(Integer, default=72)
    kids_retention_selfie_hours: Mapped[int] = mapped_column(Integer, default=6)
    kids_retention_result_hours: Mapped[int] = mapped_column(Integer, default=24)
    bug_report_retention_hours: Mapped[int] = mapped_column(Integer, default=24)
    monthly_cap_amount: Mapped[int] = mapped_column(Integer, default=300000)
    unit_price_hair: Mapped[int] = mapped_column(Integer, default=0)
    unit_price_color: Mapped[int] = mapped_column(Integer, default=0)


class HairStyle(Base):
    __tablename__ = 'hair_styles'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('tenants.id'), index=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str | None] = mapped_column(Text, nullable=True)
    prompt_fragment: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class HairColor(Base):
    __tablename__ = 'hair_colors'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('tenants.id'), index=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    tone: Mapped[str | None] = mapped_column(Text, nullable=True)
    prompt_fragment: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class Job(Base):
    __tablename__ = 'jobs'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('tenants.id'), index=True)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('users.id'))
    type: Mapped[str] = mapped_column(Enum('HAIR_GRID', 'COLOR_GRID', name='job_type_enum'), nullable=False)
    customer_type: Mapped[str] = mapped_column(Enum('ADULT', 'KIDS', name='customer_type_enum'), default='ADULT')
    guardian_consent: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(Enum('QUEUED', 'RUNNING', 'SUCCEEDED', 'FAILED', name='job_status_enum'), default='QUEUED')
    idempotency_key: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    input_image_url: Mapped[str] = mapped_column(Text, nullable=False)
    result_sheet_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    grid_rows: Mapped[int] = mapped_column(Integer, nullable=False)
    grid_cols: Mapped[int] = mapped_column(Integer, nullable=False)
    meta_json: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class JobVariant(Base):
    __tablename__ = 'job_variants'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('jobs.id'), index=True)
    slot_index: Mapped[int] = mapped_column(Integer, nullable=False)
    image_url: Mapped[str] = mapped_column(Text, nullable=False)
    label: Mapped[str | None] = mapped_column(Text, nullable=True)
    meta_json: Mapped[dict] = mapped_column(JSONB, default=dict)


class UsageEvent(Base):
    __tablename__ = 'usage_events'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('tenants.id'), index=True)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('jobs.id'), index=True)
    units: Mapped[int] = mapped_column(Integer, default=1)
    kind: Mapped[str] = mapped_column(Enum('HAIR', 'COLOR', name='usage_kind_enum'), nullable=False)
    model: Mapped[str] = mapped_column(Text, default='mock')
    prompt_version: Mapped[str] = mapped_column(Text, default='v1')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class Invoice(Base):
    __tablename__ = 'invoices'
    __table_args__ = (UniqueConstraint('tenant_id', 'month', name='uq_invoice_tenant_month'),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('tenants.id'), index=True)
    month: Mapped[datetime] = mapped_column(Date, nullable=False)
    signup_fee: Mapped[int] = mapped_column(Integer, default=0)
    base_fee: Mapped[int] = mapped_column(Integer, default=30000)
    usage_fee: Mapped[int] = mapped_column(Integer, default=0)
    total: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(Enum('DRAFT', 'ISSUED', 'PAID', 'OVERDUE', name='invoice_status_enum'), default='DRAFT')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class TelemetryEvent(Base):
    __tablename__ = 'telemetry_events'
    __table_args__ = (
        Index('idx_telemetry_tenant_event_created', 'tenant_id', 'event', 'created_at'),
        Index('idx_telemetry_job', 'job_id'),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('tenants.id'), index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=True)
    job_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('jobs.id'), nullable=True)
    event: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class ConsultCard(Base):
    __tablename__ = 'consult_cards'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('tenants.id'), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('users.id'), index=True)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('jobs.id'), index=True)
    variant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('job_variants.id'), index=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class BugReport(Base):
    __tablename__ = 'bug_reports'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('tenants.id'), index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=True)
    customer_type: Mapped[str] = mapped_column(Enum('ADULT', 'KIDS', name='bug_report_customer_type_enum'), default='ADULT')
    guardian_consent: Mapped[bool] = mapped_column(Boolean, default=False)
    attachment_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    ttl_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    purge_status: Mapped[str] = mapped_column(Enum('PENDING', 'PURGED', 'DELETE_FAILED', name='bug_report_purge_status_enum'), default='PENDING')
    purged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delete_retry_count: Mapped[int] = mapped_column(Integer, default=0)
    payload: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class ConsentLog(Base):
    __tablename__ = 'consent_logs'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('tenants.id'), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('users.id'), index=True)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('jobs.id'), index=True)
    consent_text_version: Mapped[str] = mapped_column(Text, default='kids_guardian_v1')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
