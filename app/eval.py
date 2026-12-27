
import uuid

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import EVAL_MODE
from app.database import get_db
from app.models import User, RiderLocation
from app.auth import hash_password, create_access_token

router = APIRouter(prefix="/api/eval", tags=["Evaluation"])


@router.post("/actors")
def create_test_actors(
    payload: dict = Body(...),
    db: Session = Depends(get_db),
):
    if not EVAL_MODE:
        raise HTTPException(
            status_code=403,
            detail="Evaluation mode is disabled",
        )

    riders_count = payload.get("riders", 0)
    restaurants_count = payload.get("restaurants", 0)
    customers_count = payload.get("customers", 0)
    rider_capacity = payload.get("rider_capacity", 2)

    near = payload.get("near", {})
    lat = near.get("lat") if isinstance(near, dict) else None
    lng = near.get("lng") if isinstance(near, dict) else None

    for value in (riders_count, restaurants_count, customers_count):
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise HTTPException(status_code=400, detail="Invalid actor count")

    if (
        not isinstance(rider_capacity, int)
        or isinstance(rider_capacity, bool)
        or rider_capacity < 1
    ):
        raise HTTPException(status_code=400, detail="Invalid rider capacity")

    if riders_count > 0:
        if (
            not isinstance(lat, (int, float))
            or isinstance(lat, bool)
            or not isinstance(lng, (int, float))
            or isinstance(lng, bool)
            or not -90 <= lat <= 90
            or not -180 <= lng <= 180
        ):
            raise HTTPException(
                status_code=400,
                detail="Valid near lat/lng required",
            )

    actors = {
        "riders": [],
        "restaurants": [],
        "customers": [],
    }

    try:
        for role, count in (
            ("rider", riders_count),
            ("restaurant", restaurants_count),
            ("customer", customers_count),
        ):
            for _ in range(count):
                unique_id = uuid.uuid4().hex

                user = User(
                    name=f"Test {role.title()}",
                    email=f"{role}_{unique_id}@tomato.test",
                    password_hash=hash_password(uuid.uuid4().hex),
                    role=role,
                    capacity=rider_capacity if role == "rider" else 2,
                )

                db.add(user)
                db.flush()

                if role == "rider":
                    location = RiderLocation(
                        rider_id=user.id,
                        latitude=lat,
                        longitude=lng,
                    )
                    db.add(location)

                actor = {
                    "id": user.id,
                    "token": create_access_token(user),
                }

                if role == "rider":
                    actor["capacity"] = rider_capacity

                actors[f"{role}s"].append(actor)

        db.commit()

    except Exception:
        db.rollback()
        raise

    return actors
