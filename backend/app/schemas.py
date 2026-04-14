from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class PaginationMeta(BaseModel):
    page: int
    page_size: int
    total: int


class PaginatedResponse(BaseModel):
    items: list
    meta: PaginationMeta


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: str = "user"
    account_type: str = "student"
    grade_level: str | None = None
    preferred_subjects: list[str] = Field(default_factory=list)


class UserCreate(UserBase):
    password: str = Field(min_length=8)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(UserBase):
    id: str
    is_active: bool
    created_at: datetime


class RefreshRequest(BaseModel):
    refresh_token: str


class AuthResponse(BaseModel):
    user: UserOut
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TutorOut(BaseModel):
    id: str
    user_id: str
    headline: str | None = None
    bio: str | None = None
    hourly_rate: float
    rating_avg: float
    verification_status: str


class CourseBase(BaseModel):
    title: str
    subject: str
    grade_level: str
    price: float
    description: str
    schedule: list[dict] = Field(default_factory=list)
    syllabus: str | None = None
    prerequisites: str | None = None
    source_type: str = "local"
    is_published: bool = True
    tutor_id: str | None = None


class CourseCreate(CourseBase):
    pass


class CourseUpdate(BaseModel):
    title: str | None = None
    subject: str | None = None
    grade_level: str | None = None
    price: float | None = None
    description: str | None = None
    schedule: list[dict] | None = None
    syllabus: str | None = None
    prerequisites: str | None = None
    source_type: str | None = None
    is_published: bool | None = None


class CourseOut(CourseBase):
    id: str
    created_at: datetime
    updated_at: datetime


class CartItemIn(BaseModel):
    course_id: str
    quantity: int = Field(default=1, ge=1, le=100)


class CartItemOut(BaseModel):
    course_id: str
    title: str
    quantity: int
    unit_price: float
    subtotal: float


class CartResponse(BaseModel):
    items: list[CartItemOut]
    total: float


class WishlistCreate(BaseModel):
    course_id: str | None = None
    tutor_id: str | None = None


class WishlistOut(WishlistCreate):
    id: str
    user_id: str
    created_at: datetime


class OrderItemIn(BaseModel):
    course_id: str
    quantity: int = Field(default=1, ge=1, le=100)


class OrderCreate(BaseModel):
    items: list[OrderItemIn]
    currency: str = "VND"


class OrderItemOut(BaseModel):
    id: str
    course_id: str
    quantity: int
    unit_price: float


class OrderOut(BaseModel):
    id: str
    user_id: str
    status: str
    subtotal: float
    discount: float
    total: float
    currency: str
    items: list[OrderItemOut]
    created_at: datetime


class CancelOrderRequest(BaseModel):
    reason: str | None = None


class PaymentIntentRequest(BaseModel):
    order_id: str
    provider: str = Field(default="stripe", pattern="^(stripe|momo|zalopay|mock)$")
    idempotency_key: str


class PaymentWebhookRequest(BaseModel):
    provider: str
    provider_ref: str
    status: str = Field(pattern="^(pending|succeeded|failed|refunded)$")
    amount: float
    currency: str = "VND"
    idempotency_key: str
    raw_payload: dict = Field(default_factory=dict)


class PaymentOut(BaseModel):
    id: str
    order_id: str
    provider: str
    provider_ref: str
    amount: float
    currency: str
    status: str
    idempotency_key: str
    raw_payload: dict
    created_at: datetime


class ReviewCreate(BaseModel):
    course_id: str | None = None
    tutor_id: str | None = None
    rating: int = Field(ge=1, le=5)
    title: str = Field(min_length=3, max_length=255)
    comment: str = Field(min_length=10)


class ReviewOut(BaseModel):
    id: str
    user_id: str
    course_id: str | None = None
    tutor_id: str | None = None
    rating: int
    title: str
    comment: str
    status: str
    approved_by: str | None = None
    approved_at: datetime | None = None
    created_at: datetime


class ReviewApproveRequest(BaseModel):
    status: str = Field(default="approved", pattern="^(approved|rejected)$")


class EditorialCreate(BaseModel):
    title: str
    slug: str
    body: str
    content_type: str = "analysis"
    status: str = "draft"


class EditorialOut(EditorialCreate):
    id: str
    author_id: str
    created_at: datetime
    updated_at: datetime


class SearchFilters(BaseModel):
    subject: str | None = None
    grade_level: str | None = None
    tutor_id: str | None = None
    q: str | None = None
    min_price: float | None = None
    max_price: float | None = None
    start_after: datetime | None = None
    start_before: datetime | None = None
    page: int = 1
    page_size: int = 20
