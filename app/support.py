from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Order, RiderLocation, User
from app.auth import get_current_user

router = APIRouter(prefix="/api/support", tags=["Customer Support"])


class SupportRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    order_id: int


@router.post("/ask")
def ask_support(
    payload: SupportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = db.query(Order).filter(
        Order.id == payload.order_id
    ).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if current_user.role == "customer" and order.customer_id != str(current_user.id):
        raise HTTPException(status_code=403, detail="Access denied")

    question = payload.question.lower()

    location = None

    if order.assigned_rider_id:
        location = db.query(RiderLocation).filter(
            RiderLocation.rider_id == order.assigned_rider_id
        ).first()

    rider_location = None

    if location:
        rider_location = {
            "lat": location.latitude,
            "lng": location.longitude,
        }

    if "where" in question or "location" in question or "track" in question:
        answer = f"Your order is currently {order.status}."

        if rider_location:
            answer += (
                f" Rider's latest location is "
                f"latitude {location.latitude}, longitude {location.longitude}."
            )
        else:
            answer += " Rider location is not available yet."

        return {
            "order_id": order.id,
            "answer": answer,
            "status": order.status,
            "rider_location": rider_location,
        }

    if "late" in question or "delay" in question:
        if order.status == "PLACED":
            reason = "The order is awaiting restaurant confirmation."
        elif order.status == "ACCEPTED":
            reason = "The restaurant is preparing the order."
        elif order.status == "READY":
            reason = "The order is waiting for rider pickup."
        elif order.status == "PICKED_UP":
            reason = "The rider is on the way."
        elif order.status == "DELIVERED":
            reason = "The order has already been delivered."
        else:
            reason = "The order is cancelled."

        return {
            "order_id": order.id,
            "answer": reason,
            "status": order.status,
        }

    return {
        "order_id": order.id,
        "answer": f"Your order status is {order.status}. Please ask about its location or delay.",
        "status": order.status,
    }