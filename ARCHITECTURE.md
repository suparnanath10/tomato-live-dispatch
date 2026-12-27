# Tomato Live Architecture

## Starter architecture
Client -> FastAPI -> SQLAlchemy -> SQLite (local development)

## Planned production architecture
Client -> FastAPI API -> PostgreSQL
                    -> Redis queue -> Celery dispatch worker
Rider location pings -> Redis GEO
Customer tracking -> SSE gateway
Payment provider -> signed webhook -> payment event store
AI support -> application tools -> authoritative order and tracking data

## Concurrency strategy to implement
Use PostgreSQL transactions, row-level locks, unique constraints for active order
assignments, and atomic rider-capacity reservations. Redis can help locate nearby
riders, but PostgreSQL must remain the authority for assignment correctness.

## Trade-offs
SQLite is used only to make the first local milestone easy to run. It is not the
target database for the concurrency evaluation.
