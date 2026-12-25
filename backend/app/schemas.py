"""Request and response schemas. Responses never include hashes or secrets."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD = 10
MAX_PASSWORD = 128

FontFamily = Literal["system", "serif", "sans", "mono", "dyslexia"]
Language = Literal["en", "ta"]
Goal = Literal["general", "study", "work", "research"]
Orientation = Literal["auto", "portrait", "landscape"]
Theme = Literal["system", "light", "dark"]
Mode = Literal["paragraph", "rsvp"]


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(max_length=320)
    password: str = Field(min_length=MIN_PASSWORD, max_length=MAX_PASSWORD)

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        value = value.strip().lower()
        if not EMAIL_RE.match(value):
            raise ValueError("Enter a valid email address.")
        return value


class LoginRequest(BaseModel):
    """Login does not enforce the length rule, so errors stay generic."""

    model_config = ConfigDict(extra="forbid")

    email: str = Field(max_length=320)
    password: str = Field(max_length=MAX_PASSWORD)


class UserOut(BaseModel):
    id: str
    email: str


class SettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language_preference: Language
    goal: Goal
    font_family: FontFamily
    font_size: int = Field(ge=14, le=36)
    line_height: float = Field(ge=1.2, le=2.4)
    letter_spacing: float = Field(ge=-0.05, le=0.3)
    orientation: Orientation
    theme: Theme
    default_mode: Mode
    target_wpm: int = Field(ge=50, le=1500)
    onboarding_completed: bool


class SettingsOut(SettingsIn):
    model_config = ConfigDict(from_attributes=True, extra="ignore")
