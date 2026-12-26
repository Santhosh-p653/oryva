"""Loads curated passages and questions from content/curated/ into the database.

The JSON file is the source of truth. Word and letter counts are computed here,
never taken from the file.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.orm import Session

from .config import project_root
from .models import Passage, Question
from .schemas import Language
from .text_metrics import grapheme_count, normalize, tamil_letter_count, word_count

CONTENT_FILE = project_root() / "content" / "curated" / "passages.json"
QUESTIONS_FILE = project_root() / "content" / "curated" / "questions.json"


class PassageIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9-]{3,64}$")
    language: Language
    title: str = Field(min_length=1, max_length=200)
    text: str = Field(min_length=1)
    source_title: str = Field(min_length=1, max_length=300)
    source_author: str = Field(min_length=1, max_length=200)
    source_url: str = Field(pattern=r"^https://", max_length=500)
    license: str = Field(min_length=1, max_length=500)
    review_status: Literal["reviewed", "UNREVIEWED"]


def load_passages(path: Path = CONTENT_FILE) -> list[PassageIn]:
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    items = [PassageIn(**item) for item in data["passages"]]
    ids = [p.id for p in items]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate passage id in content file")
    return items


def passage_values(p: PassageIn) -> dict:
    values = p.model_dump()
    values["text"] = normalize(p.text)
    values["word_count"] = word_count(values["text"])
    if p.language == "ta":
        values["letter_count"] = tamil_letter_count(values["text"])
    elif p.language == "en":
        values["letter_count"] = None
    else:
        values["letter_count"] = grapheme_count(values["text"])
    return values


class QuestionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9-]{3,80}$")
    passage_id: str = Field(pattern=r"^[a-z0-9-]{3,64}$")
    prompt: str = Field(min_length=1, max_length=500)
    options: list[str] = Field(min_length=2, max_length=6)
    answer_index: int = Field(ge=0)
    review_status: Literal["reviewed", "draft", "UNREVIEWED"]

    @model_validator(mode="after")
    def _check(self) -> "QuestionIn":
        if self.answer_index >= len(self.options):
            raise ValueError(f"{self.id}: answer_index is outside the options")
        cleaned = [normalize(o).strip() for o in self.options]
        if any(not o for o in cleaned) or len(set(cleaned)) != len(cleaned):
            raise ValueError(f"{self.id}: options must be non-empty and different")
        return self


def load_questions(path: Path = QUESTIONS_FILE, passage_ids: set[str] | None = None) -> list[QuestionIn]:
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    items = [QuestionIn(**item) for item in data["questions"]]
    ids = [q.id for q in items]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate question id in content file")
    if passage_ids is not None:
        unknown = {q.passage_id for q in items} - passage_ids
        if unknown:
            raise ValueError(f"Questions refer to unknown passages: {sorted(unknown)}")
    return items


def sync_questions(db: Session, questions: list[QuestionIn]) -> None:
    """Insert or update questions. Position is the order within each passage in the file."""
    positions: dict[str, int] = {}
    for q in questions:
        positions[q.passage_id] = positions.get(q.passage_id, 0) + 1
        values = {
            "id": q.id,
            "passage_id": q.passage_id,
            "position": positions[q.passage_id],
            "prompt": normalize(q.prompt),
            "options": [normalize(o) for o in q.options],
            "answer_index": q.answer_index,
            "review_status": q.review_status,
        }
        row = db.get(Question, q.id)
        if row is None:
            db.add(Question(**values))
        else:
            for key, value in values.items():
                setattr(row, key, value)
    db.commit()


def sync_passages(db: Session, passages: list[PassageIn]) -> None:
    """Insert new passages and update changed ones. Never deletes (sessions refer to them)."""
    for p in passages:
        values = passage_values(p)
        row = db.get(Passage, p.id)
        if row is None:
            db.add(Passage(**values))
        else:
            for key, value in values.items():
                setattr(row, key, value)
    db.commit()
