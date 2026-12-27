import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db, SessionLocal
from app.models import Order, RiderLocation
from app.auth import get_current_user
from app.models import User

router = APIRouter(prefix="/api/orders", tags=["Live Tracking"])


@router.get("/{order_id}/track")
async def track_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if current_user.role == "customer" and order.customer_id != str(current_user.id):
        raise HTTPException(status_code=403, detail="Access denied")

    async def event_stream():
        try:
            while True:
                session = SessionLocal()

                try:
                    current_order = session.query(Order).filter(
                        Order.id == order_id
                    ).first()

                    if not current_order:
                        break

                    rider_location = None

                    if current_order.assigned_rider_id:
                        rider_location = session.query(RiderLocation).filter(
                            RiderLocation.rider_id == current_order.assigned_rider_id
                        ).first()

                    data = {
                        "order_id": current_order.id,
                        "status": current_order.status,
                        "payment_status": current_order.payment_status,
                        "rider_location": None,
                    }

                    if rider_location:
                        data["rider_location"] = {
                            "lat": rider_location.latitude,
                            "lng": rider_location.longitude,
                        }

                    yield f"data: {json.dumps(data)}\n\n"

                    if current_order.status in ["DELIVERED", "CANCELLED"]:
                        break

                finally:
                    session.close()

                await asyncio.sleep(5)

        except asyncio.CancelledError:
            return

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )