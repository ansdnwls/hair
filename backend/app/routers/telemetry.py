from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
import uuid

from ..database import get_db
from ..deps import get_current_identity
from ..models import TelemetryEvent
from ..schemas import TelemetryRequest

router = APIRouter(prefix='/api/telemetry', tags=['telemetry'])


@router.post('')
def create_telemetry(body: TelemetryRequest, identity=Depends(get_current_identity), db: Session = Depends(get_db)):
    payload_job_id = body.payload.get('job_id') if isinstance(body.payload, dict) else None
    job_id_raw = body.job_id or payload_job_id
    parsed_job_id = None
    if job_id_raw:
        try:
            parsed_job_id = uuid.UUID(str(job_id_raw))
        except ValueError:
            parsed_job_id = None

    row = TelemetryEvent(
        tenant_id=identity['tenant_id'],
        user_id=identity['user_id'],
        job_id=parsed_job_id,
        event=body.event,
        payload=body.payload,
    )
    db.add(row)
    db.commit()
    return {'ok': True, 'id': str(row.id)}
