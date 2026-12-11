"""Producer-facing QR pickup verification endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_producer
from app.models.user import User
from app.schemas.producer import (
    PickupTokenVerifyRequest,
    PickupVerifyRequest,
    PickupVerifyResponse,
)
from app.services import producer_service

router = APIRouter(prefix="/pickup", tags=["Pickup"])


@router.post("/verify", response_model=PickupVerifyResponse, summary="Verify a scanned pickup QR token")
def verify_scanned_pickup(
    payload: PickupTokenVerifyRequest,
    current_user: User = Depends(require_producer),
    db: Session = Depends(get_db),
) -> PickupVerifyResponse:
    """Validate a camera-scanned token for the authenticated producer's store."""
    return producer_service.verify_producer_pickup(
        db,
        current_user,
        PickupVerifyRequest(pickup_code=payload.token),
    )
