# Tomato Live

A food delivery order dispatch and live tracking backend built using Python, FastAPI, Redis, Celery and SQLAlchemy.

## Live Links

- API: https://tomato-live-dispatch-2.onrender.com
- API Documentation: https://tomato-live-dispatch-2.onrender.com/docs
- Health Check: https://tomato-live-dispatch-2.onrender.com/health

## Implemented Features

- FastAPI REST API with OpenAPI documentation.
- JWT authentication and role-based access.
- Order creation with Idempotency-Key support.
- Order status management and validation.
- Redis GEO-based rider location storage.
- Celery asynchronous dispatch task.
- Rider availability, offers and offer acceptance.
- Server-Sent Events (SSE) order tracking endpoint.
- HMAC-signed payment webhook verification.
- Customer support API using order data.
- Evaluation actor creation endpoint.

## Technology Stack

- Python and FastAPI
- SQLAlchemy and SQLite for local development
- Redis GEO
- Celery
- JWT authentication
- Server-Sent Events
- Render deployment

## Local Setup

1. Clone the repository.
2. Create and activate a Python virtual environment.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Create a `.env` file using `.env.example`.
5. Configure the database, JWT secret and Redis connection.
6. Start the API:

```bash
uvicorn app.main:app --reload
```

7. Open http://127.0.0.1:8000/docs

## Testing

The API has been tested locally for authentication, order creation, idempotency, rider location updates, dispatch offers, offer acceptance and support queries.

The deployed API health endpoint and Swagger documentation are available online.

## Current Limitations

- The deployed Render service does not yet have a separate Celery background worker.
- SQLite is used instead of production PostgreSQL.
- Live automatic dispatch and concurrent assignment handling need further deployment-level verification.
- SSE tracking and payment webhook need additional end-to-end verification.

## AI Usage Log

ChatGPT was used as a development assistant for debugging, understanding API integration, deployment guidance and documentation. The implementation and testing were performed by the project developer.

## Repository Structure

- `app/`: API application, routers, models and services.
- `app/tasks.py`: Celery background tasks.
- `app/services/`: Dispatch logic.
- `requirements.txt`: Python dependencies.
- `ARCHITECTURE.md`: System architecture and design decisions.
