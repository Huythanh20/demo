from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum, String
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.catalog import Tutor
    from app.models.commerce import Order, RefreshToken
    from app.models.content import Editorial, Review, Wishlist


class User(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="user", nullable=False)
    account_type: Mapped[str] = mapped_column(String(32), default="student", nullable=False)
    grade_level: Mapped[str | None] = mapped_column(String(32), nullable=True)
    preferred_subjects: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    tutor_profile: Mapped["Tutor | None"] = relationship(back_populates="user", uselist=False)
    orders: Mapped[list["Order"]] = relationship(back_populates="user")
    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(back_populates="user")
    reviews: Mapped[list["Review"]] = relationship(back_populates="user", foreign_keys="Review.user_id")
    wishlist_items: Mapped[list["Wishlist"]] = relationship(back_populates="user")
    editorials: Mapped[list["Editorial"]] = relationship(back_populates="author")
