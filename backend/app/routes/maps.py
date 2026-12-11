"""Google Maps producer discovery endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_consumer
from app.models.user import User
from app.services import consumer_service

router = APIRouter(prefix="/maps", tags=["Maps"])


@router.get("/producers/nearby", summary="Get nearby verified producers and active listings")
def get_nearby_producers(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(default=10, gt=0, le=500),
    current_user: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> dict:
    """Aggregate real PostgreSQL producer coordinates and active listings by distance."""
    marketplace = consumer_service.list_consumer_marketplace_listings(
        db,
        current_user,
        max_distance_km=radius_km,
        sort="distance",
        lat=lat,
        lng=lng,
    )

    producers: dict[int, dict] = {}
    for item in marketplace.listings:
        producer = item.producer
        if producer.id not in producers:
            producers[producer.id] = {
                "producer_id": producer.id,
                "business_name": producer.business_name,
                "business_type": producer.business_type,
                "address": producer.address,
                "latitude": float(producer.latitude),
                "longitude": float(producer.longitude),
                "verification_status": producer.verification_status,
                "distance_km": item.distance_km,
                "listings": [],
            }
        producers[producer.id]["listings"].append(
            {
                "id": item.id,
                "food_name": item.food_name,
                "category": item.category,
                "category_label": item.category_label,
                "discounted_price": item.discounted_price,
                "original_price": item.original_price,
                "discount_percent": item.discount_percent,
                "available_quantity": item.available_quantity,
                "quantity_unit": item.quantity_unit,
                "pickup_start": item.pickup_start,
                "pickup_end": item.pickup_end,
                "distance_km": item.distance_km,
                "image_url": item.image_url,
            }
        )

    result = sorted(
        producers.values(),
        key=lambda producer: producer["distance_km"]
        if producer["distance_km"] is not None
        else float("inf"),
    )
    return {
        "latitude": lat,
        "longitude": lng,
        "radius_km": radius_km,
        "total": len(result),
        "producers": result,
    }
