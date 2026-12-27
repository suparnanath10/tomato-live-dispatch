import redis

from app.config import REDIS_URL
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, RiderLocation, DispatchOffer, Order
from app.auth import require_roles

router = APIRouter(prefix="/api/riders", tags=["Riders"])


class LocationUpdate(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)



@router.post("/{rider_id}/location")
def update_rider_location(
    rider_id: int,
    payload: LocationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("rider")),
):
    if current_user.id != rider_id:
        raise HTTPException(
            status_code=403,
            detail="You can only update your own location"
        )

    location = db.query(RiderLocation).filter(
        RiderLocation.rider_id == rider_id
    ).first()

    now = datetime.now(timezone.utc)

    if location:
        location.latitude = payload.lat
        location.longitude = payload.lng
        location.updated_at = now
    else:
        location = RiderLocation(
            rider_id=rider_id,
            latitude=payload.lat,
            longitude=payload.lng,
            updated_at=now,
        )
        db.add(location)

    db.commit()

    # Store rider coordinates in Redis GEO.
    try:
        redis_client = redis.from_url(
            REDIS_URL,
            socket_connect_timeout=3,
            socket_timeout=3,
            decode_responses=True,
        )

        redis_client.geoadd(
            "riders:locations",
    [payload.lng, payload.lat, str(rider_id)]
)

        redis_client.hset(
            "riders:last_seen",
            str(rider_id),
            now.isoformat()
        )

        redis_client.close()

    except redis.RedisError:
        raise HTTPException(
            status_code=503,
            detail="Location saved in database but Redis update failed"
        )

    return {
        "message": "Rider location updated successfully",
        "rider_id": rider_id,
        "lat": payload.lat,
        "lng": payload.lng,
    }


from datetime import timedelta


def is_rider_online(location: RiderLocation) -> bool:
    if not location:
        return False

    now = datetime.now(timezone.utc)

    updated_at = location.updated_at

    if updated_at.tzinfo is None:
        updated_at = updated_at.replace(tzinfo=timezone.utc)

    return now - updated_at <= timedelta(seconds=60)

@router.get("/{rider_id}/online")
def check_rider_online(
    rider_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("rider", "admin")),
):
    if current_user.role == "rider" and current_user.id != rider_id:
        raise HTTPException(status_code=403, detail="Access denied")

    location = db.query(RiderLocation).filter(
        RiderLocation.rider_id == rider_id
    ).first()

    online = is_rider_online(location) if location else False

    return {
        "rider_id": rider_id,
        "online": online,
    }

@router.get("/{rider_id}/offers")
def get_rider_offers(
    rider_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("rider")),
):
    if current_user.id != rider_id:
        raise HTTPException(
            status_code=403,
            detail="You can only view your own offers",
        )

    now = datetime.now(timezone.utc)

    rider_offers = db.query(DispatchOffer).filter(
        DispatchOffer.rider_id == rider_id,
        DispatchOffer.status == "PENDING",
    ).all()

    active_offers = []

    for offer in rider_offers:
        expiry = offer.expires_at

        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)

        if expiry <= now:
            offer.status = "EXPIRED"
        else:
            active_offers.append({
                "offer_id": offer.id,
                "order_id": offer.order_id,
            })

    db.commit()

    return {"offers": active_offers}

@router.post("/{rider_id}/offers/{offer_id}/accept")
def accept_rider_offer(
    rider_id: int,
    offer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("rider")),
):
    if current_user.id != rider_id:
        raise HTTPException(
            status_code=403,
            detail="You can only accept your own offers",
        )

    now = datetime.now(timezone.utc)

    offer = db.query(DispatchOffer).filter(
        DispatchOffer.id == offer_id,
        DispatchOffer.rider_id == rider_id,
    ).first()

    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")

    expiry = offer.expires_at
    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    if offer.status != "PENDING" or expiry <= now:
        offer.status = "EXPIRED" if expiry <= now else offer.status
        db.commit()
        raise HTTPException(status_code=409, detail="Offer is no longer available")

    order = db.query(Order).filter(
        Order.id == offer.order_id
    ).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order.status != "READY" or order.assigned_rider_id is not None:
        raise HTTPException(status_code=409, detail="Order is already assigned")
    if order.payment_status != "PAID":
        raise HTTPException(
        status_code=409,
        detail="Cannot accept an unpaid order",
    )

    order.assigned_rider_id = rider_id
    order.status = "ACCEPTED"
    offer.status = "ACCEPTED"

    db.commit()

    return {
        "message": "Offer accepted successfully",
        "offer_id": offer.id,
        "order_id": order.id,
        "status": order.status,
    }