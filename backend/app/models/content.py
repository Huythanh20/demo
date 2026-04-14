from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.catalog import Course, Tutor
    from app.models.user import User


class Review(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "reviews"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    course_id: Mapped[str | None] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), nullable=True)
    tutor_id: Mapped[str | None] = mapped_column(ForeignKey("tutors.id", ondelete="CASCADE"), nullable=True)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    approved_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    approved_at: Mapped[str | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship(back_populates="reviews", foreign_keys=[user_id])
    course: Mapped["Course"] = relationship(back_populates="reviews")


class Wishlist(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "wishlist"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    course_id: Mapped[str | None] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), nullable=True)
    tutor_id: Mapped[str | None] = mapped_column(ForeignKey("tutors.id", ondelete="CASCADE"), nullable=True)

    user: Mapped["User"] = relationship(back_populates="wishlist_items")
    course: Mapped["Course"] = relationship(back_populates="wishlist_items")


class Editorial(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "editorials"

    author_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    content_type: Mapped[str] = mapped_column(String(64), default="analysis", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False)

    author: Mapped["User"] = relationship(back_populates="editorials")
