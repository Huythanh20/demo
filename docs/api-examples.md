# API Examples

## Register

Request:

```json
{
  "email": "student@example.com",
  "password": "StrongPass123!",
  "full_name": "Nguyen Minh Anh",
  "role": "user",
  "account_type": "student",
  "grade_level": "10",
  "preferred_subjects": ["Math", "Physics"]
}
```

Response:

```json
{
  "access_token": "eyJhbGciOi...",
  "refresh_token": "eyJhbGciOi...",
  "token_type": "bearer",
  "user": {
    "id": "7a8d...",
    "email": "student@example.com",
    "full_name": "Nguyen Minh Anh",
    "role": "user"
  }
}
```

## Search

`GET /api/v1/catalog/courses?subject=Math&grade_level=10&min_price=100000&max_price=1000000&q=algebra`

## Payment webhook

`POST /api/v1/payments/webhook/stripe`

The webhook is idempotent by `provider_ref` and `idempotency_key`.
