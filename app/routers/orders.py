from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.services.dispatch import dispatch_order
from app.database import get_db
from app.models import Order
from app.schemas import OrderCreate, OrderResponse, StatusUpdate
from app.auth import get_current_user, require_roles
from app.models import User
from app.tasks import dispatch_order_task

router = APIRouter(prefix="/api/orders", tags=["Orders"])

ALLOWED_TRANSITIONS = {
    "PLACED": {"ACCEPTED", "CANCELLED"},
    "ACCEPTED": {"READY", "CANCELLED"},
    "READY": {"PICKED_UP", "CANCELLED"},
    "PICKED_UP": {"DELIVERED"},
    "DELIVERED": set(),
    "CANCELLED": set(),
}


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(
    payload: OrderCreate,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("customer")),
):
    if not idempotency_key.strip():
        raise HTTPException(status_code=400, detail="Idempotency-Key cannot be empty")

    existing = db.query(Order).filter(Order.idempotency_key == idempotency_key).first()
    if existing:
        return existing

    order = Order(
    idempotency_key=idempotency_key,
    customer_id=payload.customer_id,
    restaurant_id=payload.restaurant_id,
    total=payload.total,
    restaurant_lat=payload.restaurant_lat,
    restaurant_lng=payload.restaurant_lng,
    status="PLACED",
)
    db.add(order)
    try:
        db.commit()
        db.refresh(order)
    except IntegrityError:
        db.rollback()
        # Handles a simultaneous request using the same key.
        existing = db.query(Order).filter(Order.idempotency_key == idempotency_key).first()
        if existing:
            return existing
        raise HTTPException(status_code=409, detail="Could not create order")
    return order


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.post("/{order_id}/status", response_model=OrderResponse)
def update_order_status(
    order_id: int,
    payload: StatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("restaurant", "rider", "admin")),
):
    order = db.query(Order).filter(Order.id == order_id).with_for_update().first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    next_status = payload.status.upper()

    if next_status == "ACCEPTED" and order.payment_status != "PAID":
        raise HTTPException(
        status_code=409,
        detail="Order cannot be accepted before payment is completed",
    )
    if next_status not in ALLOWED_TRANSITIONS.get(order.status, set()):
        raise HTTPException(
            status_code=409,
            detail=f"Illegal order status transition: {order.status} -> {next_status}",
        )

    order.status = next_status
    db.commit()
    db.refresh(order)

    if next_status == "READY":
        dispatch_order_task.delay(order.id)

    return order