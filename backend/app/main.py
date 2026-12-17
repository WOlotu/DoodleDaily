from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import Base, SessionLocal, engine, get_db
from .models import Prompt, Skill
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
