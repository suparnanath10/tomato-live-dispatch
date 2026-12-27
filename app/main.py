from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app import models
from app.routers import orders, auth
from app import payments
from app import riders
from app import tracking
from app import support
from app import eval as eval_routes

# Starter convenience: creates tables automatically.
# For production, replace this with Alembic migrations.
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Tomato Live API",
    description="Order management and delivery dispatch backend",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict this to your frontend domain before production.
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(orders.router)
app.include_router(auth.router)
app.include_router(payments.router)
app.include_router(tracking.router)
app.include_router(support.router)
app.include_router(eval_routes.router)
app.include_router(riders.router)


@app.get("/", tags=["Health"])
def root():
    return {"message": "Tomato Live API is running", "docs": "/docs"}


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}
