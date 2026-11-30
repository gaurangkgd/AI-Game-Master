"""SQLAlchemy ORM models for persistent game sessions and turn logs."""

from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    Text,
    DateTime,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class SessionModel(Base):
    __tablename__ = "sessions"

    session_id = Column(String, primary_key=True, index=True)
    game_state = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    turn_logs = relationship(
        "TurnLogModel",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="TurnLogModel.id",
    )


class TurnLogModel(Base):
    __tablename__ = "turn_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String, ForeignKey("sessions.session_id"), nullable=False, index=True)
    player_input = Column(Text, nullable=True)
    parsed_actions = Column(JSON, nullable=False, default=list)
    execution_results = Column(JSON, nullable=False, default=list)
    narration = Column(Text, nullable=False)
    success = Column(Boolean, nullable=False)
    timestamp = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    processing_time_ms = Column(Float, nullable=False)

    session = relationship("SessionModel", back_populates="turn_logs")
