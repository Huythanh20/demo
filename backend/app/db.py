from collections.abc import Generator
from datetime import datetime, timezone
from typing import Callable
from uuid import uuid4

from fastapi import Request
from sqlalchemy import create_engine, func
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.models import Base, Course, Editorial, Order, OrderItem, Payment, RefreshToken, Review, SessionSlot, Tutor, User
from app.security import hash_password


def create_engine_and_sessionmaker(database_url: str):
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    engine_kwargs = {"future": True, "connect_args": connect_args}
    if database_url == "sqlite:///:memory:":
        engine_kwargs["poolclass"] = StaticPool
    engine = create_engine(database_url, **engine_kwargs)
    session_local = sessionmaker(bind=engine, autocommit=False, autoflush=False, class_=Session)
    return engine, session_local


def init_db(engine) -> None:
    Base.metadata.create_all(bind=engine)


def get_db(request: Request) -> Generator[Session, None, None]:
    session = request.app.state.SessionLocal()
    try:
        yield session
    finally:
        session.close()


def seed_demo_data(session: Session) -> None:
    base_users = [
        {
            "email": "admin@example.com",
            "password": "Admin123!",
            "full_name": "Platform Admin",
            "role": "admin",
            "account_type": "parent",
            "grade_level": None,
            "preferred_subjects": ["Math", "English"],
        },
        {
            "email": "tutor@example.com",
            "password": "Tutor123!",
            "full_name": "Nguyen An",
            "role": "tutor",
            "account_type": "teacher",
            "grade_level": None,
            "preferred_subjects": ["Math"],
        },
        {
            "email": "editor@example.com",
            "password": "Editor123!",
            "full_name": "Tran Bich",
            "role": "editor",
            "account_type": "teacher",
            "grade_level": None,
            "preferred_subjects": ["Literature"],
        },
        {
            "email": "user@example.com",
            "password": "User123!",
            "full_name": "Demo User",
            "role": "user",
            "account_type": "student",
            "grade_level": "10",
            "preferred_subjects": ["Math", "Physics"],
        },
    ]

    for item in base_users:
        existing = session.query(User).filter(User.email == item["email"]).first()
        if existing:
            continue
        session.add(
            User(
                email=item["email"],
                password_hash=hash_password(item["password"]),
                full_name=item["full_name"],
                role=item["role"],
                account_type=item["account_type"],
                grade_level=item["grade_level"],
                preferred_subjects=item["preferred_subjects"],
            )
        )

    session.flush()

    tutor_user = session.query(User).filter(User.email == "tutor@example.com").first()
    if not tutor_user:
        session.commit()
        return

    tutor = session.query(Tutor).filter(Tutor.user_id == tutor_user.id).first()
    if not tutor:
        tutor = Tutor(
            user_id=tutor_user.id,
            headline="Math tutor for grade 10-12",
            bio="Experienced tutor",
            hourly_rate=250000,
        )
        session.add(tutor)
        session.flush()

    course_1 = session.query(Course).filter(Course.title == "Toan lop 10 co ban").first()
    if not course_1:
        session.add(
            Course(
                tutor_id=tutor.id,
                title="Toan lop 10 co ban",
                subject="Math",
                grade_level="10",
                price=450000,
                description="Course focusing on algebra fundamentals.",
                schedule=[{"day": "Saturday", "time": "19:00"}],
                syllabus="Week 1: equations",
                prerequisites="Basic arithmetic",
                source_type="local",
            )
        )

    course_2 = session.query(Course).filter(Course.title == "Vatly lop 11 nang cao").first()
    if not course_2:
        session.add(
            Course(
                tutor_id=tutor.id,
                title="Vatly lop 11 nang cao",
                subject="Physics",
                grade_level="11",
                price=550000,
                description="Advanced physics preparation.",
                schedule=[{"day": "Sunday", "time": "09:00"}],
                syllabus="Week 1: motion",
                prerequisites="Grade 10 physics",
                source_type="partner",
            )
        )

    session.commit()
