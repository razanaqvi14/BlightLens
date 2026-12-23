import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.prediction import Label


class FeedbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    prediction_id: uuid.UUID
    rating: Literal["correct", "incorrect", "unsure"]
    reported_class: Label | Literal["other"] | None = None
    comment: str | None = Field(default=None, max_length=500)
    consent: Literal[True] = Field(description="The sender agrees that this feedback is stored.")

    @field_validator("comment")
    @classmethod
    def clean_comment(cls, value: str | None) -> str | None:
        # PostgreSQL text cannot hold NUL, and other control characters have no use here.
        cleaned = "".join(c for c in value or "" if c.isprintable() or c == "\n").strip()
        return cleaned or None


class FeedbackResponse(BaseModel):
    success: Literal[True] = True
    feedback_id: uuid.UUID
