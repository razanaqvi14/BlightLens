import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Label = Literal["early_blight", "late_blight", "healthy"]


class ClassProbability(BaseModel):
    label: Label
    display_name: str
    probability: float = Field(ge=0, le=1)


class Uncertainty(BaseModel):
    is_uncertain: bool
    threshold: float = Field(description="Chosen on validation data; see the model card.")
    message: str | None


class Warning(BaseModel):
    code: str
    message: str


class ModelRef(BaseModel):
    version: str
    runtime: str


class Timing(BaseModel):
    preprocessing_ms: float
    inference_ms: float
    total_ms: float


class ImageInfo(BaseModel):
    width: int
    height: int
    format: str
    analysed_size: int


class PredictionResponse(BaseModel):
    success: Literal[True] = True
    prediction_id: uuid.UUID
    created_at: datetime
    predicted_class: Label
    display_name: str
    confidence: float = Field(ge=0, le=1, description="Model score, not a diagnosis probability.")
    probabilities: list[ClassProbability]
    uncertainty: Uncertainty
    warnings: list[Warning]
    heatmap: str | None = Field(description="Grad-CAM overlay as a transparent PNG data URL.")
    model: ModelRef
    timing: Timing
    image: ImageInfo
