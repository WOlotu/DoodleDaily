from datetime import date, datetime
from zoneinfo import ZoneInfo

from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import get_db
from .models import User


def get_current_user(db: Session = Depends(get_db)) -> User:
    """TEMPORARY: always returns the demo user.

    On Day 10 this is replaced by real login (reading a JWT token), and because every
    endpoint already asks for the current user through this one function, nothing else
    has to change.
    """
    user = db.scalar(select(User).order_by(User.id))
    if user is None:
        raise HTTPException(500, "Demo user missing: restart the server to run the seed")
    return user


def today_for(user: User, now: datetime | None = None) -> date:
    """Today's date where the user lives (11pm in Dublin is still 'today', not UTC 'tomorrow')."""
    now = now or datetime.now(ZoneInfo("UTC"))
    return now.astimezone(ZoneInfo(user.timezone)).date()
