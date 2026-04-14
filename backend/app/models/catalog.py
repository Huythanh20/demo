from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.commerce import OrderItem
    from app.models.content import Review, Wishlist
    from app.models.user import User


class Tutor(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "tutors"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    headline: Mapped[str | None] = mapped_column(String(255), nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    hourly_rate: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    rating_avg: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    verification_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)

    user: Mapped["User"] = relationship(back_populates="tutor_profile")
    courses: Mapped[list["Course"]] = relationship(back_populates="tutor")


class Course(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "courses"

    tutor_id: Mapped[str | None] = mapped_column(ForeignKey("tutors.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[str] = mapped_column(String(120), nullable=False)
    grade_level: Mapped[str] = mapped_column(String(32), nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    schedule: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    syllabus: Mapped[str | None] = mapped_column(Text, nullable=True)
    prerequisites: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_type: Mapped[str] = mapped_column(String(32), default="local", nullable=False)
    is_published: Mapped[bool] = mapped_column(default=True, nullable=False)

    tutor: Mapped["Tutor"] = relationship(back_populates="courses")
    sessions: Mapped[list["SessionSlot"]] = relationship(back_populates="course")
    order_items: Mapped[list["OrderItem"]] = relationship(back_populates="course")
    reviews: Mapped[list["Review"]] = relationship(back_populates="course")
    wishlist_items: Mapped[list["Wishlist"]] = relationship(back_populates="course")


class SessionSlot(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "sessions"

    course_id: Mapped[str] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    meeting_provider: Mapped[str] = mapped_column(String(32), default="zoom", nullable=False)
    meeting_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="scheduled", nullable=False)

    course: Mapped["Course"] = relationship(back_populates="sessions")
