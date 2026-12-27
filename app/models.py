from sqlalchemy import (
    Column, Float, Integer, String, UniqueConstraint,
    Boolean, DateTime, ForeignKey, func
)
from app.database import Base


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (UniqueConstraint("idempotency_key", name="uq_order_idempotency_key"),)

    id = Column(Integer, primary_key=True, index=True)
    idempotency_key = Column(String(128), nullable=False, index=True)
    customer_id = Column(String(64), nullable=False)
    restaurant_id = Column(String(64), nullable=False)
    status = Column(String(32), nullable=False, default="PLACED")
    total = Column(Float, nullable=False)
    restaurant_lat = Column(Float, nullable=False, default=22.5726)
    restaurant_lng = Column(Float, nullable=False, default=88.3639)
    assigned_rider_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    payment_status = Column(String(20), nullable=False, default="PENDING")

    
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="customer")
    is_active = Column(Boolean, default=True)
    capacity = Column(Integer, nullable=False, default=2)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class RiderLocation(Base):
    __tablename__ = "rider_locations"

    id = Column(Integer, primary_key=True, index=True)
    rider_id = Column(Integer, nullable=False, unique=True, index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class DispatchOffer(Base):
    __tablename__ = "dispatch_offers"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False, index=True)
    rider_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    status = Column(String(20), nullable=False, default="PENDING")
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class PaymentEvent(Base):
    __tablename__ = "payment_events"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String(128), unique=True, nullable=False, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    event_type = Column(String(50), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

