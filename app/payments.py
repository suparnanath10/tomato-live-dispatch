import os
import json
import time
import hmac
import hashlib

from fastapi import APIRouter, Request, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models import Order, PaymentEvent

router = APIRouter(prefix="/api/payments", tags=["Payments"])

PAYMENT_WEBHOOK_SECRET = os.getenv(
    "PAYMENT_WEBHOOK_SECRET",
    "whsec_aiopen_r2_test"
)


@router.post("/webhook")
async def payment_webhook(
    request: Request,
    db: Session = Depends(get_db),
):
    raw_body = await request.body()

    signature_header = request.headers.get("X-Signature", "")

    try:
        parts = dict(
            item.split("=", 1)
            for item in signature_header.split(",")
        )
        timestamp = int(parts["t"])
        received_signature = parts["v1"]
    except (ValueError, KeyError):
        raise HTTPException(
            status_code=401,
            detail="Invalid signature header",
        )

    if abs(time.time() - timestamp) > 300:
        raise HTTPException(
            status_code=401,
            detail="Webhook timestamp expired",
        )

    signed_payload = str(timestamp).encode() + b"." + raw_body

    expected_signature = hmac.new(
        PAYMENT_WEBHOOK_SECRET.encode(),
        signed_payload,
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(
        expected_signature,
        received_signature,
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid webhook signature",
        )

    try:
        payload = json.loads(raw_body)
        event_id = payload["id"]
        event_type = payload["type"]
        data = payload["data"]
        order_id = int(data["order_id"])
        amount = float(data["amount"])
    except (ValueError, TypeError, KeyError, json.JSONDecodeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid webhook payload",
        )

    if event_type != "payment.succeeded":
        raise HTTPException(
            status_code=400,
            detail="Unsupported payment event",
        )

    existing_event = db.query(PaymentEvent).filter(
        PaymentEvent.event_id == event_id
    ).first()

    if existing_event:
        return {"received": True, "duplicate": True}

    order = db.query(Order).filter(
        Order.id == order_id
    ).with_for_update().first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found",
        )

    if abs(order.total - amount) > 0.01:
        raise HTTPException(
            status_code=400,
            detail="Payment amount does not match order total",
        )

    if order.payment_status == "PAID":
        raise HTTPException(
            status_code=409,
            detail="Order is already paid",
        )

    try:
        event = PaymentEvent(
            event_id=event_id,
            order_id=order_id,
            event_type=event_type,
        )

        db.add(event)
        order.payment_status = "PAID"
        db.commit()

    except IntegrityError:
        db.rollback()
        return {"received": True, "duplicate": True}

    return {
        "received": True,
        "order_id": order.id,
        "payment_status": order.payment_status,
    }