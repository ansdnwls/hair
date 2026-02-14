from typing import Any

from pydantic import BaseModel, EmailStr


class SignupTenantRequest(BaseModel):
    tenant_name: str
    owner_email: EmailStr
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ReorderRequest(BaseModel):
    ordered_ids: list[str]


class HairStyleCreate(BaseModel):
    name: str
    category: str | None = None
    prompt_fragment: str
    is_active: bool = True
    sort_order: int = 0


class HairStylePatch(BaseModel):
    name: str | None = None
    category: str | None = None
    prompt_fragment: str | None = None
    is_active: bool | None = None
    sort_order: int | None = None


class HairColorCreate(BaseModel):
    name: str
    tone: str | None = None
    prompt_fragment: str
    is_active: bool = True
    sort_order: int = 0


class HairColorPatch(BaseModel):
    name: str | None = None
    tone: str | None = None
    prompt_fragment: str | None = None
    is_active: bool | None = None
    sort_order: int | None = None


class StaffCreateRequest(BaseModel):
    email: EmailStr
    password: str


class PresignRequest(BaseModel):
    content_type: str


class HairGridRequest(BaseModel):
    input_image_url: str
    gender: str
    customer_type: str = 'ADULT'
    guardian_consent: bool = False


class ColorGridRequest(BaseModel):
    input_image_url: str
    selected_variant_id: str
    customer_type: str = 'ADULT'
    guardian_consent: bool = False


class TelemetryRequest(BaseModel):
    event: str
    payload: dict[str, Any] = {}
    job_id: str | None = None


class ConsultCardCreateRequest(BaseModel):
    job_id: str
    variant_id: str
    note: str | None = None


class BugReportCreateRequest(BaseModel):
    customer_type: str = 'ADULT'
    guardian_consent: bool = False
    description: str
    input_image_url: str | None = None


class APIResponse(BaseModel):
    data: Any


class TenantSettingsPatchRequest(BaseModel):
    logo_url: str | None = None
    cta_url: str | None = None
    cta_label: str | None = None
    retention_selfie_hours: int | None = None
    retention_result_hours: int | None = None
    kids_retention_selfie_hours: int | None = None
    kids_retention_result_hours: int | None = None
    bug_report_retention_hours: int | None = None
    monthly_cap_amount: int | None = None
