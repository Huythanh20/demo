from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, Query, Response
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings as load_settings
from app.db import create_engine_and_sessionmaker, get_db, init_db, seed_demo_data
from app.deps import get_current_user, get_settings as dep_get_settings, require_roles
from app.models import Course, Editorial, Order, OrderItem, Payment, Review, Tutor, User, Wishlist
from app.schemas import (
    AuthResponse,
    CancelOrderRequest,
    CartItemIn,
    CartItemOut,
    CartResponse,
    CourseCreate,
    CourseOut,
    EditorialCreate,
    EditorialOut,
    OrderCreate,
    OrderItemOut,
    OrderOut,
    PaginationMeta,
    PaymentIntentRequest,
    PaymentOut,
    PaymentWebhookRequest,
    RefreshRequest,
    ReviewApproveRequest,
    ReviewCreate,
    ReviewOut,
    SearchFilters,
    TutorOut,
    UserCreate,
    UserLogin,
    UserOut,
    WishlistCreate,
    WishlistOut,
)
from app.services import (
    approve_review,
    build_catalog_xml,
    cancel_order,
    create_course,
    create_editorial,
    create_order,
    create_payment_intent,
    create_review,
    create_wishlist_item,
    delete_cart_item,
    delete_wishlist_item,
    get_course,
    get_order_items,
    list_cart_items,
    list_courses,
    list_editorials,
    list_orders,
    list_reviews,
    list_tutors,
    list_wishlist,
    login_user,
    process_payment_webhook,
    refresh_tokens,
    register_user,
    refund_order,
    upsert_cart_item,
)


def course_to_dict(course: Course) -> dict:
    return CourseOut.model_validate(course, from_attributes=True).model_dump()


def tutor_to_dict(tutor: Tutor) -> dict:
    return TutorOut.model_validate(tutor, from_attributes=True).model_dump()


def review_to_dict(review: Review) -> dict:
    return ReviewOut.model_validate(review, from_attributes=True).model_dump()


def order_to_dict(db, order: Order) -> dict:
    items = get_order_items(db, order.id)
    return OrderOut(
        id=order.id,
        user_id=order.user_id,
        status=order.status,
        subtotal=order.subtotal,
        discount=order.discount,
        total=order.total,
        currency=order.currency,
        items=[OrderItemOut(id=item.id, course_id=item.course_id, quantity=item.quantity, unit_price=item.unit_price) for item in items],
        created_at=order.created_at,
    ).model_dump()


def payment_to_dict(payment: Payment) -> dict:
    return PaymentOut.model_validate(payment, from_attributes=True).model_dump()


def wishlist_to_dict(item) -> dict:
    return WishlistOut.model_validate(item, from_attributes=True).model_dump()


class RateLimitMiddleware:
    def __init__(self, app, limit: int = 240, window_seconds: int = 60):
        self.app = app
        self.limit = limit
        self.window_seconds = window_seconds
        self._hits: dict[str, list[datetime]] = {}

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        client = scope.get("client")
        client_ip = client[0] if client else "anonymous"
        now = datetime.now(timezone.utc)
        window_start = now - timedelta(seconds=self.window_seconds)
        hits = self._hits.setdefault(client_ip, [])
        self._hits[client_ip] = [hit for hit in hits if hit >= window_start]
        if len(self._hits[client_ip]) >= self.limit:
            response = Response(content='{"detail":"Rate limit exceeded"}', media_type="application/json", status_code=429)
            await response(scope, receive, send)
            return
        self._hits[client_ip].append(now)
        await self.app(scope, receive, send)


def create_app() -> FastAPI:
    settings = load_settings()
    engine, session_local = create_engine_and_sessionmaker(settings.database_url)
    init_db(engine)
    with session_local() as session:
        seed_demo_data(session)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.settings = settings
        app.state.engine = engine
        app.state.SessionLocal = session_local
        with session_local() as session:
            seed_demo_data(session)
        yield

    app = FastAPI(title=settings.app_name, debug=settings.app_debug, lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = engine
    app.state.SessionLocal = session_local

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin, "http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RateLimitMiddleware, limit=240, window_seconds=60)

    @app.get("/")
    def root():
        return {"name": settings.app_name, "status": "ok"}

    @app.get("/health")
    def health():
        return {"status": "healthy"}

    @app.post("/api/v1/auth/register", response_model=AuthResponse)
    def register(payload: UserCreate, db=Depends(get_db), _settings=Depends(dep_get_settings)):
        return register_user(db, _settings, payload)

    @app.post("/api/v1/auth/login", response_model=AuthResponse)
    def login(payload: UserLogin, db=Depends(get_db), _settings=Depends(dep_get_settings)):
        return login_user(db, _settings, payload)

    @app.post("/api/v1/auth/refresh", response_model=AuthResponse)
    def refresh(payload: RefreshRequest, db=Depends(get_db), _settings=Depends(dep_get_settings)):
        return refresh_tokens(db, _settings, payload)

    @app.get("/api/v1/auth/me", response_model=UserOut)
    def me(current_user=Depends(get_current_user)):
        return UserOut.model_validate(current_user, from_attributes=True)

    @app.get("/api/v1/catalog/courses")
    def courses(
        subject: str | None = None,
        grade_level: str | None = None,
        tutor_id: str | None = None,
        q: str | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        page: int = Query(default=1, ge=1),
        page_size: int = Query(default=20, ge=1, le=100),
        db=Depends(get_db),
    ):
        filters = SearchFilters(subject=subject, grade_level=grade_level, tutor_id=tutor_id, q=q, min_price=min_price, max_price=max_price, page=page, page_size=page_size)
        items, total = list_courses(db, filters)
        return {"items": [course_to_dict(course) for course in items], "meta": PaginationMeta(page=page, page_size=page_size, total=total).model_dump()}

    @app.get("/api/v1/catalog/courses/{course_id}", response_model=CourseOut)
    def course_detail(course_id: str, db=Depends(get_db)):
        course = get_course(db, course_id)
        return CourseOut.model_validate(course, from_attributes=True)

    @app.post("/api/v1/catalog/courses", response_model=CourseOut)
    def course_create(payload: CourseCreate, db=Depends(get_db), _=Depends(require_roles("tutor", "admin"))):
        return CourseOut.model_validate(create_course(db, payload), from_attributes=True)

    @app.get("/api/v1/catalog/tutors")
    def tutors(db=Depends(get_db)):
        return [tutor_to_dict(row) for row in list_tutors(db)]

    @app.get("/api/v1/cart", response_model=CartResponse)
    def cart(db=Depends(get_db), current_user=Depends(get_current_user)):
        items, total = list_cart_items(db, current_user.id)
        payload = []
        for item in items:
            course = db.get(Course, item.course_id)
            payload.append(
                CartItemOut(
                    course_id=item.course_id,
                    title=course.title if course else item.course_id,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                    subtotal=item.quantity * item.unit_price,
                )
            )
        return CartResponse(items=payload, total=total)

    @app.post("/api/v1/cart/items", response_model=CartItemOut)
    def cart_upsert(payload: CartItemIn, db=Depends(get_db), current_user=Depends(get_current_user)):
        item = upsert_cart_item(db, current_user.id, payload)
        course = db.get(Course, item.course_id)
        return CartItemOut(course_id=item.course_id, title=course.title if course else item.course_id, quantity=item.quantity, unit_price=item.unit_price, subtotal=item.quantity * item.unit_price)

    @app.delete("/api/v1/cart/items/{course_id}")
    def cart_delete(course_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
        delete_cart_item(db, current_user.id, course_id)
        return {"detail": "Removed from cart"}

    @app.get("/api/v1/wishlist")
    def wishlist(db=Depends(get_db), current_user=Depends(get_current_user)):
        return [wishlist_to_dict(item) for item in list_wishlist(db, current_user.id)]

    @app.post("/api/v1/wishlist", response_model=WishlistOut)
    def wishlist_add(payload: WishlistCreate, db=Depends(get_db), current_user=Depends(get_current_user)):
        return WishlistOut.model_validate(create_wishlist_item(db, current_user.id, payload.course_id, payload.tutor_id), from_attributes=True)

    @app.delete("/api/v1/wishlist/{wishlist_id}")
    def wishlist_delete(wishlist_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
        delete_wishlist_item(db, current_user.id, wishlist_id)
        return {"detail": "Removed from wishlist"}

    @app.post("/api/v1/orders", response_model=OrderOut)
    def order_create(payload: OrderCreate, db=Depends(get_db), current_user=Depends(get_current_user)):
        return OrderOut.model_validate(create_order(db, current_user.id, payload), from_attributes=True)

    @app.get("/api/v1/orders")
    def order_list(db=Depends(get_db), current_user=Depends(get_current_user)):
        return [order_to_dict(db, order) for order in list_orders(db, current_user.id)]

    @app.post("/api/v1/orders/{order_id}/cancel")
    def order_cancel(order_id: str, payload: CancelOrderRequest, db=Depends(get_db), current_user=Depends(get_current_user)):
        order = cancel_order(db, order_id, current_user.id, payload)
        return {"id": order.id, "status": order.status, "cancel_reason": order.cancel_reason}

    @app.post("/api/v1/orders/{order_id}/refund")
    def order_refund(order_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
        return {"id": refund_order(db, order_id).id, "status": "refunded"}

    @app.post("/api/v1/payments/stripe/intent", response_model=PaymentOut)
    def stripe_intent(payload: PaymentIntentRequest, db=Depends(get_db)):
        return PaymentOut.model_validate(create_payment_intent(db, payload), from_attributes=True)

    @app.post("/api/v1/payments/mock/momo", response_model=PaymentOut)
    def momo_intent(payload: PaymentIntentRequest, db=Depends(get_db)):
        return PaymentOut.model_validate(create_payment_intent(db, payload.model_copy(update={"provider": "momo"})), from_attributes=True)

    @app.post("/api/v1/payments/mock/zalopay", response_model=PaymentOut)
    def zalopay_intent(payload: PaymentIntentRequest, db=Depends(get_db)):
        return PaymentOut.model_validate(create_payment_intent(db, payload.model_copy(update={"provider": "zalopay"})), from_attributes=True)

    @app.post("/api/v1/payments/webhook/stripe", response_model=PaymentOut)
    def stripe_webhook(payload: PaymentWebhookRequest, db=Depends(get_db)):
        return PaymentOut.model_validate(process_payment_webhook(db, payload), from_attributes=True)

    @app.post("/api/v1/reviews", response_model=ReviewOut)
    def review_create(payload: ReviewCreate, db=Depends(get_db), current_user=Depends(get_current_user)):
        return ReviewOut.model_validate(create_review(db, current_user.id, payload), from_attributes=True)

    @app.get("/api/v1/reviews")
    def review_list(db=Depends(get_db)):
        return [review_to_dict(review) for review in list_reviews(db)]

    @app.post("/api/v1/reviews/{review_id}/approve", response_model=ReviewOut)
    def review_approve(review_id: str, payload: ReviewApproveRequest, db=Depends(get_db), current_user=Depends(require_roles("admin"))):
        return ReviewOut.model_validate(approve_review(db, review_id, current_user.id, payload), from_attributes=True)

    @app.post("/api/v1/editorials", response_model=EditorialOut)
    def editorial_create(payload: EditorialCreate, db=Depends(get_db), current_user=Depends(require_roles("editor", "admin"))):
        return EditorialOut.model_validate(create_editorial(db, current_user.id, payload), from_attributes=True)

    @app.get("/api/v1/editorials")
    def editorial_list(db=Depends(get_db)):
        return [EditorialOut.model_validate(item, from_attributes=True).model_dump() for item in list_editorials(db)]

    @app.get("/api/v1/embed/catalog.xml")
    def catalog_xml(db=Depends(get_db)):
        return Response(content=build_catalog_xml(db), media_type="application/xml")

    @app.get("/api/v1/delivery/meeting-link/{course_id}")
    def meeting_link(course_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
        course = get_course(db, course_id)
        slug = course.title.lower().replace(" ", "-")
        return {
            "course_id": course.id,
            "provider": "zoom",
            "meeting_url": f"https://meet.mock/{slug}-{course.id[:8]}",
            "status": "scheduled",
        }

    return app


app = create_app()
