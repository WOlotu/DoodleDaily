from datetime import date, datetime, timezone

from sqlalchemy import (
    CheckConstraint, Column, Date, DateTime, Float, ForeignKey,
    Index, Integer, String, Table, Text, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


# ---------- Link tables (many-to-many) ----------
# These have no class of their own: they only connect two other tables.

prompt_skills = Table(
    "prompt_skills",
    Base.metadata,
    Column("prompt_id", ForeignKey("prompts.id", ondelete="CASCADE"), primary_key=True),
    Column("skill_id", ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True),
)

drawing_skills = Table(
    "drawing_skills",
    Base.metadata,
    Column("drawing_id", ForeignKey("drawings.id", ondelete="CASCADE"), primary_key=True),
    Column("skill_id", ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True),
)


# ---------- Main tables ----------

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    timezone: Mapped[str] = mapped_column(String(50), default="Europe/Dublin")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    drawings: Mapped[list["Drawing"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)


class Prompt(Base):
    __tablename__ = "prompts"
    __table_args__ = (CheckConstraint("difficulty BETWEEN 1 AND 3", name="ck_prompt_difficulty"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    text: Mapped[str] = mapped_column(String(255))
    difficulty: Mapped[int] = mapped_column(Integer, default=1)

    skills: Mapped[list[Skill]] = relationship(secondary=prompt_skills)


class DailyPrompt(Base):
    """Which prompt a user was given on which day (one per user per day)."""
    __tablename__ = "daily_prompts"
    __table_args__ = (UniqueConstraint("user_id", "date", name="uq_daily_prompt_user_date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    prompt_id: Mapped[int] = mapped_column(ForeignKey("prompts.id"))
    date: Mapped[date] = mapped_column(Date)

    prompt: Mapped[Prompt] = relationship()


class Drawing(Base):
    __tablename__ = "drawings"
    __table_args__ = (
        CheckConstraint("minutes_spent IS NULL OR minutes_spent >= 0", name="ck_drawing_minutes"),
        # Almost every streak/calendar/stats query filters on these two columns.
        Index("ix_drawings_user_drawn_on", "user_id", "drawn_on"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    prompt_id: Mapped[int | None] = mapped_column(ForeignKey("prompts.id", ondelete="SET NULL"))
    drawn_on: Mapped[date] = mapped_column(Date)  # the day it counts for, in the user's time zone
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)  # exact moment, UTC
    image_path: Mapped[str] = mapped_column(String(255))
    thumbnail_path: Mapped[str] = mapped_column(String(255))
    title: Mapped[str | None] = mapped_column(String(100))
    notes: Mapped[str | None] = mapped_column(Text)
    minutes_spent: Mapped[int | None] = mapped_column(Integer)

    user: Mapped[User] = relationship(back_populates="drawings")
    prompt: Mapped[Prompt | None] = relationship()
    skills: Mapped[list[Skill]] = relationship(secondary=drawing_skills)
    colors: Mapped[list["DrawingColor"]] = relationship(cascade="all, delete-orphan", order_by="DrawingColor.percentage.desc()")


class DrawingColor(Base):
    __tablename__ = "drawing_colors"

    id: Mapped[int] = mapped_column(primary_key=True)
    drawing_id: Mapped[int] = mapped_column(ForeignKey("drawings.id", ondelete="CASCADE"))
    hex: Mapped[str] = mapped_column(String(7))  # e.g. "#3b6fd8"
    percentage: Mapped[float] = mapped_column(Float)  # share of the image, 0–100
