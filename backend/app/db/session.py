from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings


def create_engine_and_sessionmaker(settings: Settings):
    connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
    engine_kwargs = {"future": True}
    if settings.database_url == "sqlite:///:memory:":
        engine_kwargs["connect_args"] = connect_args
        engine_kwargs["poolclass"] = StaticPool
    else:
        engine_kwargs["connect_args"] = connect_args
    engine = create_engine(settings.database_url, **engine_kwargs)
    session_local = sessionmaker(autocommit=False, autoflush=False, bind=engine, class_=Session)
    return engine, session_local


def get_db(request) -> Generator[Session, None, None]:
    db = request.app.state.SessionLocal()
    try:
        yield db
    finally:
        db.close()
