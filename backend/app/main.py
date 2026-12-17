import re
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import config
from .database import Base, SessionLocal, engine, get_db
from .models import Prompt, Skill
from .routers import drawings
from .seed import seed


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once when the server starts: create tables and add starter data.
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed(db)
    yield


app = FastAPI(title="DoodleDaily API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(drawings.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/skills")
def list_skills(db: Session = Depends(get_db)):
    return [s.name for s in db.scalars(select(Skill).order_by(Skill.name))]


@app.get("/api/prompts")
def list_prompts(db: Session = Depends(get_db)):
    prompts = db.scalars(select(Prompt).order_by(Prompt.id))
    return [
        {"id": p.id, "text": p.text, "difficulty": p.difficulty, "skills": [s.name for s in p.skills]}
        for p in prompts
    ]


# Only names we generated ourselves are allowed, e.g. "3f9c...e1.webp" or "3f9c...e1_thumb.webp".
# This blocks tricks like "../../secret.txt" that try to read files outside the uploads folder.
IMAGE_NAME = re.compile(r"^[0-9a-f]{32}(_thumb)?\.webp$")


@app.get("/api/images/{filename}")
def get_image(filename: str):
    path = config.UPLOAD_DIR / filename
    if not IMAGE_NAME.match(filename) or not path.is_file():
        raise HTTPException(404, "Image not found")
    return FileResponse(path, media_type="image/webp")
