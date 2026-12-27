
import math
from datetime import datetime, timedelta, timezone

import redis
from sqlalchemy.orm import Session

from app.config import REDIS_URL
from app.models import Order, User, DispatchOffer


def calculate_distance(lat1, lon1, lat2, lon2):
    earth_radius = 6371

    lat1, lon1, lat2, lon2 = map(
        math.radians, [lat1, lon1, lat2, lon2]
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return earth_radius * 2 * math.atan2(
        math.sqrt(a), math.sqrt(1 - a)
    )


def dispatch_order(db: Session, order_id: int, radius_km: float = 5):

    order = db.query(Order).filter(
        Order.id == order_id
    ).with_for_update().first()

    if not order or order.status != "READY":
        return None

    if order.assigned_rider_id is not None:
        return None

    now = datetime.now(timezone.utc)

    # Check for an existing active offer.
    existing_offer = db.query(DispatchOffer).filter(
        DispatchOffer.order_id == order.id,
        DispatchOffer.status == "PENDING",
        DispatchOffer.expires_at > now,
    ).first()

    if existing_offer:
        return existing_offer

    # Expire old offers.
    expired_offers = db.query(DispatchOffer).filter(
        DispatchOffer.order_id == order.id,
        DispatchOffer.status == "PENDING",
        DispatchOffer.expires_at <= now,
    ).all()

    for expired in expired_offers:
        expired.status = "EXPIRED"

    # Connect to Redis.
    if not REDIS_URL:
        raise RuntimeError("REDIS_URL is not configured")

    redis_client = redis.from_url(
        REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=5,
    )

    try:
        # Find nearby riders using Redis GEO.
        nearby_riders = redis_client.geosearch(
            "riders:locations",
            longitude=order.restaurant_lng,
            latitude=order.restaurant_lat,
            radius=radius_km,
            unit="km",
            sort="ASC",
        )

        rider_ids = [int(rider_id) for rider_id in nearby_riders]

        if not rider_ids:
            db.commit()
            return None

        # Get active riders from the database.
        riders = db.query(User).filter(
            User.id.in_(rider_ids),
            User.role == "rider",
            User.is_active == True,
        ).all()

        available_riders = []

        for rider in riders:

            # Check last-seen timestamp from Redis.
            last_seen = redis_client.hget(
                "riders:last_seen", str(rider.id)
            )

            if not last_seen:
                continue

            updated_at = datetime.fromisoformat(last_seen)

            if updated_at.tzinfo is None:
                updated_at = updated_at.replace(
                    tzinfo=timezone.utc
                )

            if now - updated_at > timedelta(seconds=60):
                continue

            # Check rider capacity.
            active_offers = db.query(DispatchOffer).filter(
                DispatchOffer.rider_id == rider.id,
                DispatchOffer.status == "ACCEPTED",
            ).count()

            pending_offers = db.query(DispatchOffer).filter(
                DispatchOffer.rider_id == rider.id,
                DispatchOffer.status == "PENDING",
                DispatchOffer.expires_at > now,
            ).count()

            if active_offers + pending_offers >= rider.capacity:
                continue

            # Calculate distance using Redis coordinates.
            coordinates = redis_client.geopos(
                "riders:locations", str(rider.id)
            )

            if not coordinates or not coordinates[0]:
                continue

            longitude, latitude = coordinates[0]

            distance = calculate_distance(
                order.restaurant_lat,
                order.restaurant_lng,
                latitude,
                longitude,
            )

            if distance <= radius_km:
                available_riders.append((distance, rider))

        if not available_riders:
            db.commit()
            return None

        # Select the nearest available rider.
        available_riders.sort(key=lambda item: item[0])

        nearest_rider = available_riders[0][1]

        # Create a 30-second dispatch offer.
        offer = DispatchOffer(
            order_id=order.id,
            rider_id=nearest_rider.id,
            status="PENDING",
            expires_at=now + timedelta(minutes=5),
        )

        db.add(offer)
        db.commit()
        db.refresh(offer)

        return offer

    finally:
        redis_client.close()
