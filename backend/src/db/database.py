"""SQLite database engine, session factory, and schema initialization."""

import os
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, Session
from src.db.models import Base


def get_database_path() -> str:
    return os.getenv("DATABASE_PATH", "game_master.db")


def create_db_engine(db_path: str | None = None) -> Engine:
    path = db_path if db_path is not None else get_database_path()
    url = f"sqlite:///{path}" if not path.startswith("sqlite:") else path
    engine = create_engine(
        url,
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)


def init_db(engine: Engine) -> None:
    Base.metadata.create_all(bind=engine)
