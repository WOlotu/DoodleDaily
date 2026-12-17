from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import DailyPrompt, Drawing, DrawingColor, Prompt, User


def make_user(db, username="aoife"):
    user = User(username=username, email=f"{username}@example.com", password_hash="x")
    db.add(user)
    db.commit()
    return user


def make_drawing(db, user, **overrides):
    drawing = Drawing(user=user, drawn_on=date(2026, 12, 16),
                      image_path="a.webp", thumbnail_path="a_thumb.webp", **overrides)
    db.add(drawing)
    db.commit()
    return drawing


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_seed_data_loads(client):
    assert "Anatomy" in client.get("/api/skills").json()
    prompts = client.get("/api/prompts").json()
    assert len(prompts) == 11
    assert all(p["skills"] for p in prompts)


def test_one_daily_prompt_per_user_per_day(db):
    user = make_user(db)
    prompt = db.query(Prompt).first()
    db.add(DailyPrompt(user_id=user.id, prompt_id=prompt.id, date=date(2026, 12, 16)))
    db.commit()

    db.add(DailyPrompt(user_id=user.id, prompt_id=prompt.id, date=date(2026, 12, 16)))
    with pytest.raises(IntegrityError):
        db.commit()


def test_negative_minutes_rejected(db):
    user = make_user(db)
    with pytest.raises(IntegrityError):
        make_drawing(db, user, minutes_spent=-5)


def test_deleting_drawing_deletes_its_colours(db):
    user = make_user(db)
    drawing = make_drawing(db, user)
    drawing.colors.append(DrawingColor(hex="#3b6fd8", percentage=60.0))
    db.commit()

    db.delete(drawing)
    db.commit()
    assert db.query(DrawingColor).count() == 0


def test_free_drawing_without_prompt_is_allowed(db):
    user = make_user(db)
    drawing = make_drawing(db, user)
    assert drawing.prompt is None
