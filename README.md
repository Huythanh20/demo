# Tutor Marketplace Platform

Nền tảng đặt lớp học / gia sư trực tuyến theo hướng backend-first, clean architecture, và sẵn sàng tách microservices khi cần scale.

## 1) System Architecture

```text
Clients
  - Web: React + Vite
  - Mobile: React Native / Flutter
  - Desktop: Electron
  - Partners: Public REST API / XML catalog embed
          |
          v
API Gateway / BFF layer
  - JWT auth + refresh token
  - Rate limit
  - Request validation
          |
          v
FastAPI Backend
  - Auth service
  - Catalog service
  - Cart service
  - Order service
  - Payment service
  - Review service
  - Editorial service
  - Embed/XML export
          |
          +--> PostgreSQL: system of record + full-text search fallback
          +--> Redis: cart cache, token/session helpers, rate limit state
          +--> MinIO/S3: documents, media, lesson materials
          +--> RabbitMQ/Kafka-ready queue adapter for async jobs
          +--> Stripe / MoMo / ZaloPay mock payment providers
          +--> Cloudflare / CloudFront CDN for media delivery
```

### Key design choices

- Clean Architecture boundaries: `api -> services -> repositories -> models`.
- One deployable backend for now, but modules are isolated so they can be split later.
- PostgreSQL is the primary database. Search uses SQL filtering and can be upgraded to Elasticsearch without changing the API contract.
- Redis stores cart state and can also support refresh token blacklisting and rate limiting.
- Payments are idempotent by design using `idempotency_key` and provider references.

## 2) Folder Structure

```text
.
├── backend
│   ├── app
│   │   ├── api
│   │   ├── core
│   │   ├── db
│   │   ├── models
│   │   ├── schemas
│   │   ├── services
│   │   └── main.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── tests
├── frontend
│   ├── src
│   ├── package.json
│   ├── vite.config.ts
│   └── Dockerfile
├── db
│   └── schema.sql
├── docs
│   ├── api-examples.md
│   ├── architecture.md
│   └── mini-catalog.xml
├── docker-compose.yml
└── .github
    └── workflows
        └── ci.yml
```

## 3) Database Schema

The canonical DDL is in [db/schema.sql](db/schema.sql). It covers:

- `users`
- `tutors`
- `courses`
- `sessions`
- `orders`
- `order_items`
- `payments`
- `reviews`
- `wishlist`
- `editorials`
- `refresh_tokens`

### ERD summary

```text
users 1---1 tutors
users 1---* orders
users 1---* wishlist
users 1---* reviews
users 1---* editorials
tutors 1---* courses
courses 1---* sessions
orders 1---* order_items
orders 1---* payments
courses 1---* reviews
courses 1---* wishlist
```

## 4) API Design

Base URL: `/api/v1`

### Auth

- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/refresh`
- `GET /auth/me`

### Catalog

- `GET /catalog/courses`
- `GET /catalog/courses/{course_id}`
- `POST /catalog/courses`
- `GET /catalog/tutors`

### Cart

- `GET /cart`
- `POST /cart/items`
- `DELETE /cart/items/{course_id}`

### Orders

- `POST /orders`
- `GET /orders`
- `POST /orders/{order_id}/cancel`

### Payments

- `POST /payments/stripe/intent`
- `POST /payments/webhook/stripe`
- `POST /payments/mock/momo`
- `POST /payments/mock/zalopay`

### Reviews

- `POST /reviews`
- `GET /reviews`
- `POST /reviews/{review_id}/approve`

## 5) Sample XML Mini-Catalog

See [docs/mini-catalog.xml](docs/mini-catalog.xml).

## 6) Mock Payment Flow

1. User creates an order.
2. Backend creates a payment record with status `pending`.
3. The client calls the Stripe or mock wallet intent endpoint.
4. Webhook or mock callback updates payment status idempotently.
5. Paid orders move to `paid`, then can be activated by delivery logic.

## 7) Scale and Monetization Ideas

- SaaS scaling: split auth/catalog/orders/payments into services once traffic and teams justify the boundary.
- Monetization: subscription for tutors, commission per booking, featured listing ads, partner API tiers.
- AI features: tutor recommendation, learner outcome prediction, review summarization, dynamic pricing guidance.

## 8) Run Locally

```bash
cp .env.example backend/.env
docker compose up --build
```

Backend: `http://localhost:8000`

Frontend: `http://localhost:3000`
