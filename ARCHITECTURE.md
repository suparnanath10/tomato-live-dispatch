# Tomato Live Architecture

## 1. System Overview

Tomato Live is a food delivery dispatch and tracking backend built with FastAPI, SQLAlchemy, Redis and Celery.

## 2. Architecture Diagram

```text
             Customer / Restaurant / Rider
                         |
                         v
                    FastAPI API
                         |
          +--------------+--------------+
          |              |              |
          v              v              v
      SQLAlchemy       Redis         JWT Auth
          |              |
          v              v
       SQLite       Redis GEO
          |              |
          |              v
          |        Rider Locations
          |
          v
      Order Data
          |
          v
      Celery Task Queue
          |
          v
    Celery Dispatch Worker
          |
          v
     Rider Dispatch Offers

Customer Tracking <--- SSE Endpoint
Payment Provider  ---> Signed Webhook
Customer Support   ---> Order Database
```

## 3. Technology Stack

- Backend: Python, FastAPI
- ORM: SQLAlchemy
- Database: SQLite for current deployment and local development
- Queue: Celery
- Broker and location storage: Redis
- Authentication: JWT
- Tracking: Server-Sent Events (SSE)
- Deployment: Render

## 4. Data Model

Main database models:

- User: customers, restaurants, riders and administrators.
- Order: order details, status, payment status and assigned rider.
- RiderLocation: rider coordinates and last update time.
- DispatchOffer: rider offers, status and expiration.
- PaymentEvent: payment webhook event records and duplicate-event protection.

## 5. Order Lifecycle

```text
PLACED
   |
   v
ACCEPTED
   |
   v
READY
   |
   v
PICKED_UP
   |
   v
DELIVERED
```

Orders can be cancelled where the state transition rules permit.

## 6. Dispatch Workflow

1. A restaurant marks an eligible paid order as READY.
2. FastAPI queues a Celery dispatch task.
3. Redis GEO helps locate nearby riders.
4. Dispatch logic checks rider availability and capacity.
5. A dispatch offer is created with an expiry time.
6. A rider can accept an available offer.

The dispatch worker has been tested locally. A separate production worker still needs deployment.

## 7. Tracking Workflow

Riders submit location updates through the location API. Coordinates are stored in Redis GEO and the database. The tracking endpoint provides order status and rider location through Server-Sent Events.

## 8. Payment Workflow

The payment webhook verifies an HMAC signature and timestamp, checks duplicate event IDs and validates the payment amount before marking an order as paid.

## 9. Design Trade-offs and Limitations

- SQLite simplifies development but is not suitable for high-concurrency production workloads.
- Redis GEO supports nearby rider lookup.
- Celery separates dispatch processing from HTTP requests.
- A production deployment should use PostgreSQL, a separately running Celery worker and stronger atomic assignment protection.
- Live automatic dispatch, production concurrency and end-to-end tracking require further verification.
