from datetime import date

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..images import InvalidImageError, delete_files, open_image, save_image
from ..models import Drawing, Prompt, Skill, User
from ..schemas import DrawingOut
from ..users import get_current_user, today_for

router = APIRouter(prefix="/api/drawings", tags=["drawings"])


@router.post("", response_model=DrawingOut, status_code=201)
async def upload_drawing(
    image: UploadFile,
    title: str | None = Form(None, max_length=100),
    notes: str | None = Form(None, max_length=2000),
    minutes_spent: int | None = Form(None, ge=0, le=24 * 60),
    prompt_id: int | None = Form(None),
    skills: list[str] = Form([]),
    drawn_on: date | None = Form(None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # 1. Check everything that doesn't need the image first (cheap checks before expensive ones).
    today = today_for(user)
    if drawn_on and drawn_on > today:
        raise HTTPException(400, "drawn_on can't be in the future")

    prompt = None
    if prompt_id is not None:
        prompt = db.get(Prompt, prompt_id)
        if prompt is None:
            raise HTTPException(400, f"Prompt {prompt_id} doesn't exist")

    skill_rows = list(db.scalars(select(Skill).where(Skill.name.in_(skills)))) if skills else []
    unknown = set(skills) - {s.name for s in skill_rows}
    if unknown:
        raise HTTPException(400, f"Unknown skills: {', '.join(sorted(unknown))}")

    # 2. Read and check the image. Read one byte past the limit so we know if it's too big
    #    without loading a huge file into memory.
    data = await image.read(config.MAX_UPLOAD_BYTES + 1)
    try:
        picture = open_image(data)
    except InvalidImageError as exc:
        status = 413 if "too large" in str(exc) else 400
        raise HTTPException(status, str(exc))

    # 3. Save files, then the database row. If the database part fails, remove the files
    #    so we never leave images on disk that nothing points to.
    saved = save_image(picture)
    try:
        drawing = Drawing(
            user=user,
            prompt=prompt,
            title=title,
            notes=notes,
            minutes_spent=minutes_spent,
            drawn_on=drawn_on or today,
            image_path=saved.image_name,
            thumbnail_path=saved.thumbnail_name,
            skills=skill_rows or (list(prompt.skills) if prompt else []),
        )
        db.add(drawing)
        db.commit()
    except Exception:
        db.rollback()
        delete_files(saved.image_name, saved.thumbnail_name)
        raise

    db.refresh(drawing)
    return DrawingOut.from_model(drawing)


@router.get("/{drawing_id}", response_model=DrawingOut)
def get_drawing(drawing_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    drawing = db.get(Drawing, drawing_id)
    if drawing is None or drawing.user_id != user.id:
        raise HTTPException(404, "Drawing not found")
    return DrawingOut.from_model(drawing)
