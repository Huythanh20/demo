# Architecture Notes

This platform is designed as a modular monolith that can be split into microservices later.

## Bounded contexts

- Identity and access: registration, login, refresh tokens, roles.
- Catalog: tutors, courses, schedules, search and partner import.
- Commerce: cart, orders, payment, refund, webhook idempotency.
- Learning delivery: sessions, meeting links, materials, CDN assets.
- Trust: wishlist, reviews, moderation.
- Content: editorials and partner embedding.

## Data strategy

- PostgreSQL is the source of truth.
- Redis is used for transient or high-churn data.
- S3-compatible object storage stores files and lesson materials.
- Queue workers can be attached later for emails, payments, and recommendations.
