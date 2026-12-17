"""Starter data: the fixed list of skills and a handful of prompts.

Safe to run more than once: it only adds what is missing.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Prompt, Skill

SKILLS = ["Anatomy", "Perspective", "Colour", "Composition", "Gesture", "Environment", "Character design"]

# (prompt text, difficulty 1-3, skills it practises)
PROMPTS = [
    ("Draw your hand from three different angles", 2, ["Anatomy", "Perspective"]),
    ("A dragon curled up in a teacup", 1, ["Character design", "Composition"]),
    ("Ten 30-second gesture sketches of people walking", 1, ["Gesture", "Anatomy"]),
    ("A street corner in one-point perspective", 2, ["Perspective", "Environment"]),
    ("A landscape using only three colours", 2, ["Colour", "Environment"]),
    ("A creature from Irish mythology", 2, ["Character design"]),
    ("Your favourite game character in a new outfit", 1, ["Character design", "Anatomy"]),
    ("A cosy room lit by a single lamp", 3, ["Colour", "Environment", "Composition"]),
]


def seed(db: Session) -> None:
    existing_skills = {s.name: s for s in db.scalars(select(Skill))}
    for name in SKILLS:
        if name not in existing_skills:
            existing_skills[name] = Skill(name=name)
            db.add(existing_skills[name])

    existing_prompts = set(db.scalars(select(Prompt.text)))
    for text, difficulty, skill_names in PROMPTS:
        if text not in existing_prompts:
            db.add(Prompt(text=text, difficulty=difficulty,
                          skills=[existing_skills[n] for n in skill_names]))
    db.commit()
