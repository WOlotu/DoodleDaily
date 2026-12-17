from datetime import date, datetime, timezone

from pydantic import BaseModel, ConfigDict


class DrawingOut(BaseModel):
    """What the API sends back for a drawing."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str | None
    notes: str | None
    minutes_spent: int | None
    drawn_on: date
    uploaded_at: datetime
    prompt_id: int | None
    prompt_text: str | None
    skills: list[str]
    image_url: str
    thumbnail_url: str

    @classmethod
    def from_model(cls, drawing) -> "DrawingOut":
        return cls(
            id=drawing.id,
            title=drawing.title,
            notes=drawing.notes,
            minutes_spent=drawing.minutes_spent,
            drawn_on=drawing.drawn_on,
            # SQLite forgets time zones; we always store UTC, so put it back.
            uploaded_at=drawing.uploaded_at if drawing.uploaded_at.tzinfo
            else drawing.uploaded_at.replace(tzinfo=timezone.utc),
            prompt_id=drawing.prompt_id,
            prompt_text=drawing.prompt.text if drawing.prompt else None,
            skills=sorted(s.name for s in drawing.skills),
            image_url=f"/api/images/{drawing.image_path}",
            thumbnail_url=f"/api/images/{drawing.thumbnail_path}",
        )
