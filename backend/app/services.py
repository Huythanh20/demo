from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.security import create_access_token, create_refresh_token, decode_token, hash_password, verify_password
from app.models import CartItem, Course, Editorial, Order, OrderItem, Payment, RefreshToken, Review, Tutor, User, Wishlist
from app.schemas import (
    CancelOrderRequest,
    CartItemIn,
    CourseCreate,
    EditorialCreate,
    OrderCreate,
    PaymentIntentRequest,
    PaymentWebhookRequest,
    RefreshRequest,
    ReviewApproveRequest,
    ReviewCreate,
    SearchFilters,
    UserCreate,
    UserLogin,
)


def _to_user_out(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "account_type": user.account_type,
        "grade_level": user.grade_level,
        "preferred_subjects": user.preferred_subjects,
        "is_active": user.is_active,
        "created_at": user.created_at,
    }


def _create_token_pair(settings, user: User) -> tuple[str, str]:
    access_token = create_access_token(
        settings.secret_key,
        user.id,
        timedelta(minutes=settings.access_token_expire_minutes),
    )
    refresh_token = create_refresh_token(
        settings.secret_key,
        user.id,
        timedelta(days=settings.refresh_token_expire_days),
    )
    return access_token, refresh_token


def register_user(db: Session, settings, payload: UserCreate) -> dict:
    exists = db.scalar(select(User).where(User.email == payload.email))
    if exists:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        role=payload.role,
        account_type=payload.account_type,
        grade_level=payload.grade_level,
        preferred_subjects=payload.preferred_subjects,
    )
    db.add(user)
    db.flush()

    if payload.role == "tutor":
        db.add(Tutor(user_id=user.id, headline=f"Tutor {payload.full_name}", bio="New tutor profile"))

    access_token, refresh_token = _create_token_pair(settings, user)
    db.add(
        RefreshToken(
            user_id=user.id,
            jti=str(uuid4()),
            token_hash=sha256(refresh_token.encode()).hexdigest(),
            expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days),
        )
    )
    db.commit()
    db.refresh(user)
    return {"user": _to_user_out(user), "access_token": access_token, "refresh_token": refresh_token}


def login_user(db: Session, settings, payload: UserLogin) -> dict:
    user = db.scalar(select(User).where(User.email == payload.email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    access_token, refresh_token = _create_token_pair(settings, user)
    db.add(
        RefreshToken(
            user_id=user.id,
            jti=str(uuid4()),
            token_hash=sha256(refresh_token.encode()).hexdigest(),
            expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days),
        )
    )
    db.commit()
    return {"user": _to_user_out(user), "access_token": access_token, "refresh_token": refresh_token}


def refresh_tokens(db: Session, settings, payload: RefreshRequest) -> dict:
    claims = decode_token(payload.refresh_token, settings.secret_key)
    if claims.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid token type")

    user = db.get(User, claims["sub"])
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    stored = db.scalar(select(RefreshToken).where(RefreshToken.user_id == user.id))
    if not stored or stored.token_hash != sha256(payload.refresh_token.encode()).hexdigest() or stored.revoked_at:
        raise HTTPException(status_code=401, detail="Refresh token revoked")

    access_token, refresh_token = _create_token_pair(settings, user)
    stored.token_hash = sha256(refresh_token.encode()).hexdigest()
    stored.jti = str(uuid4())
    stored.expires_at = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
    db.commit()
    return {"user": _to_user_out(user), "access_token": access_token, "refresh_token": refresh_token}


def list_courses(db: Session, filters: SearchFilters) -> tuple[list[Course], int]:
    query = select(Course).where(Course.is_published.is_(True))
    count_query = select(func.count(Course.id)).where(Course.is_published.is_(True))

    if filters.subject:
        query = query.where(Course.subject.ilike(f"%{filters.subject}%"))
        count_query = count_query.where(Course.subject.ilike(f"%{filters.subject}%"))
    if filters.grade_level:
        query = query.where(Course.grade_level.ilike(f"%{filters.grade_level}%"))
        count_query = count_query.where(Course.grade_level.ilike(f"%{filters.grade_level}%"))
    if filters.tutor_id:
        query = query.where(Course.tutor_id == filters.tutor_id)
        count_query = count_query.where(Course.tutor_id == filters.tutor_id)
    if filters.q:
        text_filter = or_(Course.title.ilike(f"%{filters.q}%"), Course.description.ilike(f"%{filters.q}%"))
        query = query.where(text_filter)
        count_query = count_query.where(text_filter)
    if filters.min_price is not None:
        query = query.where(Course.price >= filters.min_price)
        count_query = count_query.where(Course.price >= filters.min_price)
    if filters.max_price is not None:
        query = query.where(Course.price <= filters.max_price)
        count_query = count_query.where(Course.price <= filters.max_price)

    query = query.order_by(Course.created_at.desc()).offset((filters.page - 1) * filters.page_size).limit(filters.page_size)
    items = db.scalars(query).all()
    total = db.scalar(count_query) or 0
    return items, total


def create_course(db: Session, payload: CourseCreate) -> Course:
    course = Course(**payload.model_dump())
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


def upsert_cart_item(db: Session, user_id: str, payload: CartItemIn) -> CartItem:
    course = db.get(Course, payload.course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    item = db.scalar(select(CartItem).where(and_(CartItem.user_id == user_id, CartItem.course_id == payload.course_id)))
    if item:
        item.quantity = payload.quantity
        item.unit_price = course.price
    else:
        item = CartItem(user_id=user_id, course_id=payload.course_id, quantity=payload.quantity, unit_price=course.price)
        db.add(item)
    db.commit()
    db.refresh(item)
    return item


def list_cart_items(db: Session, user_id: str) -> tuple[list[CartItem], float]:
    items = db.scalars(select(CartItem).where(CartItem.user_id == user_id)).all()
    total = sum(item.quantity * item.unit_price for item in items)
    return items, total


def delete_cart_item(db: Session, user_id: str, course_id: str) -> None:
    item = db.scalar(select(CartItem).where(and_(CartItem.user_id == user_id, CartItem.course_id == course_id)))
    if item:
        db.delete(item)
        db.commit()


def create_order(db: Session, user_id: str, payload: OrderCreate) -> Order:
    if not payload.items:
        raise HTTPException(status_code=400, detail="Order must contain at least one item")

    courses = {course.id: course for course in db.scalars(select(Course).where(Course.id.in_([item.course_id for item in payload.items]))).all()}
    if len(courses) != len(payload.items):
        raise HTTPException(status_code=404, detail="One or more courses not found")

    order = Order(user_id=user_id, status="pending", currency=payload.currency)
    db.add(order)
    db.flush()

    subtotal = 0.0
    for item in payload.items:
        course = courses[item.course_id]
        subtotal += course.price * item.quantity
        db.add(OrderItem(order_id=order.id, course_id=course.id, quantity=item.quantity, unit_price=course.price))

    order.subtotal = subtotal
    order.discount = 0
    order.total = subtotal
    db.commit()
    db.refresh(order)
    return order


def cancel_order(db: Session, order_id: str, user_id: str, payload: CancelOrderRequest) -> Order:
    order = db.scalar(select(Order).where(and_(Order.id == order_id, Order.user_id == user_id)))
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status in {"cancelled", "refunded"}:
        return order
    order.status = "cancelled"
    order.cancel_reason = payload.reason
    db.commit()
    db.refresh(order)
    return order


def create_payment_intent(db: Session, payload: PaymentIntentRequest) -> Payment:
    order = db.get(Order, payload.order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    existing = db.scalar(select(Payment).where(Payment.idempotency_key == payload.idempotency_key))
    if existing:
        return existing

    payment = Payment(
        order_id=order.id,
        provider=payload.provider,
        provider_ref=f"{payload.provider}-{uuid4().hex[:12]}",
        amount=order.total,
        currency=order.currency,
        status="pending",
        idempotency_key=payload.idempotency_key,
        raw_payload={"source": "intent"},
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return payment


def process_payment_webhook(db: Session, payload: PaymentWebhookRequest) -> Payment:
    payment = db.scalar(select(Payment).where(Payment.provider_ref == payload.provider_ref))
    if payment:
        payment.status = payload.status
        payment.amount = payload.amount
        payment.currency = payload.currency
        payment.raw_payload = payload.raw_payload
        db.commit()
        db.refresh(payment)
        return payment

    order = db.scalar(select(Order).where(Order.total == payload.amount).order_by(Order.created_at.desc()))
    if not order:
        raise HTTPException(status_code=404, detail="Order not found for webhook")

    payment = Payment(
        order_id=order.id,
        provider=payload.provider,
        provider_ref=payload.provider_ref,
        amount=payload.amount,
        currency=payload.currency,
        status=payload.status,
        idempotency_key=payload.idempotency_key,
        raw_payload=payload.raw_payload,
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return payment


def create_review(db: Session, user_id: str, payload: ReviewCreate) -> Review:
    review = Review(
        user_id=user_id,
        course_id=payload.course_id,
        tutor_id=payload.tutor_id,
        rating=payload.rating,
        title=payload.title,
        comment=payload.comment,
        status="pending",
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return review


def approve_review(db: Session, review_id: str, approver_id: str, payload: ReviewApproveRequest) -> Review:
    review = db.get(Review, review_id)
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    review.status = payload.status
    review.approved_by = approver_id
    review.approved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(review)
    return review


def create_editorial(db: Session, author_id: str, payload: EditorialCreate) -> Editorial:
    editorial = Editorial(author_id=author_id, **payload.model_dump())
    db.add(editorial)
    db.commit()
    db.refresh(editorial)
    return editorial


def list_editorials(db: Session) -> list[Editorial]:
    return db.scalars(select(Editorial).where(Editorial.status == "published").order_by(Editorial.created_at.desc())).all()


def upsert_wishlist(db: Session, user_id: str, course_id: str | None = None, tutor_id: str | None = None) -> Wishlist:
    item = Wishlist(user_id=user_id, course_id=course_id, tutor_id=tutor_id)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item

def list_wishlist(db: Session, user_id: str) -> list[Wishlist]:
    return db.scalars(select(Wishlist).where(Wishlist.user_id == user_id).order_by(Wishlist.created_at.desc())).all()


def delete_wishlist_item(db: Session, user_id: str, wishlist_id: str) -> None:
    item = db.scalar(select(Wishlist).where(and_(Wishlist.user_id == user_id, Wishlist.id == wishlist_id)))
    if item:
        db.delete(item)
        db.commit()


def create_wishlist_item(db: Session, user_id: str, course_id: str | None = None, tutor_id: str | None = None) -> Wishlist:
    return upsert_wishlist(db, user_id, course_id, tutor_id)


def list_tutors(db: Session) -> list[Tutor]:
    return db.scalars(select(Tutor).order_by(Tutor.created_at.desc())).all()


def get_course(db: Session, course_id: str) -> Course:
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return course


def list_orders(db: Session, user_id: str) -> list[Order]:
    return db.scalars(select(Order).where(Order.user_id == user_id).order_by(Order.created_at.desc())).all()


def get_order_items(db: Session, order_id: str) -> list[OrderItem]:
    return db.scalars(select(OrderItem).where(OrderItem.order_id == order_id)).all()


def list_reviews(db: Session) -> list[Review]:
    return db.scalars(select(Review).where(Review.status == "approved").order_by(Review.created_at.desc())).all()


def refund_order(db: Session, order_id: str, threshold_ratio: float = 0.25) -> Order:
    order = db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status not in {"paid", "activated"}:
        raise HTTPException(status_code=400, detail="Order is not refundable")
    order.status = "refunded"
    db.commit()
    db.refresh(order)
    return order


def build_catalog_xml(db: Session) -> str:
    courses = db.scalars(select(Course).where(Course.is_published.is_(True)).order_by(Course.created_at.desc()).limit(50)).all()
    lines = ["<catalog>"]
    for course in courses:
        tutor_name = course.tutor.user.full_name if course.tutor and course.tutor.user else ""
        lines.append("  <course>")
        lines.append(f"    <id>{course.id}</id>")
        lines.append(f"    <title>{course.title}</title>")
        lines.append(f"    <tutor>{tutor_name}</tutor>")
        lines.append(f"    <price>{course.price}</price>")
        lines.append("  </course>")
    lines.append("</catalog>")
    return "\n".join(lines)
