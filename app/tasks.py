
from app.celery_app import celery_app
from app.database import SessionLocal
from app.services.dispatch import dispatch_order


@celery_app.task(name="dispatch_order_task")
def dispatch_order_task(order_id: str):
    db = SessionLocal()

    try:
        dispatch_order(db, order_id)
        return {"order_id": order_id, "message": "Dispatch processed"}
    finally:
        db.close()
