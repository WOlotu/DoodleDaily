import io
from datetime import datetime, timedelta, timezone

from PIL import Image

from app import config
from app.models import User
from app.users import today_for


def make_png(width=800, height=600, color=(59, 111, 216)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), color).save(buffer, "PNG")
    return buffer.getvalue()


def upload(client, data=None, filename="drawing.png", **fields):
    files = {"image": (filename, data if data is not None else make_png(), "image/png")}
    return client.post("/api/drawings", files=files, data=fields)


def test_upload_saves_image_and_thumbnail(client, upload_dir):
    response = upload(client, title="Blue square", minutes_spent="20")
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Blue square"
    assert body["minutes_spent"] == 20

    files = sorted(p.name for p in upload_dir.iterdir())
    assert len(files) == 2  # full image + thumbnail

    thumb = client.get(body["thumbnail_url"])
    assert thumb.status_code == 200
    assert Image.open(io.BytesIO(thumb.content)).width == config.THUMBNAIL_WIDTH


def test_upload_with_prompt_inherits_its_skills(client):
    prompt = client.get("/api/prompts").json()[0]
    body = upload(client, prompt_id=str(prompt["id"])).json()
    assert body["prompt_text"] == prompt["text"]
    assert body["skills"] == sorted(prompt["skills"])


def test_explicit_skills_override_prompt_skills(client):
    body = upload(client, prompt_id="1", skills=["Colour", "Gesture"]).json()
    assert body["skills"] == ["Colour", "Gesture"]


def test_fake_image_is_rejected(client, upload_dir):
    response = upload(client, data=b"this is not really a png", filename="sneaky.png")
    assert response.status_code == 400
    assert not upload_dir.exists() or not any(upload_dir.iterdir())  # nothing saved


def test_unsupported_format_is_rejected(client):
    buffer = io.BytesIO()
    Image.new("RGB", (10, 10)).save(buffer, "GIF")
    assert upload(client, data=buffer.getvalue(), filename="a.gif").status_code == 400


def test_too_large_is_rejected(client, monkeypatch):
    monkeypatch.setattr(config, "MAX_UPLOAD_BYTES", 100)
    assert upload(client).status_code == 413


def test_bad_fields_are_rejected(client):
    assert upload(client, prompt_id="999").status_code == 400
    assert upload(client, skills=["Juggling"]).status_code == 400
    assert upload(client, minutes_spent="-5").status_code == 422
    assert upload(client, drawn_on="2999-01-01").status_code == 400


def test_image_route_blocks_path_tricks(client):
    assert client.get("/api/images/..%2F..%2Fapp%2Fmain.py").status_code == 404
    assert client.get("/api/images/notours.webp").status_code == 404


def test_today_uses_the_users_time_zone():
    user = User(timezone="America/New_York")
    # 2am UTC on the 17th is still 9pm on the 16th in New York.
    now = datetime(2026, 12, 17, 2, 0, tzinfo=timezone.utc)
    assert today_for(user, now).isoformat() == "2026-12-16"
    assert today_for(User(timezone="Europe/Dublin"), now).isoformat() == "2026-12-17"
    assert today_for(user, now + timedelta(hours=5)).isoformat() == "2026-12-17"
