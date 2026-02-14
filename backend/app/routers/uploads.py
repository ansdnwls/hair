from fastapi import APIRouter, Depends

from ..deps import get_current_identity
from ..schemas import PresignRequest
from ..services.storage import presign_upload

router = APIRouter(prefix='/api/uploads', tags=['uploads'])


@router.post('/presign')
def create_presign(body: PresignRequest, identity=Depends(get_current_identity)):
    return presign_upload(body.content_type)
