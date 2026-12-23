from datetime import date
from typing import Literal

from pydantic import BaseModel


class ModelUsage(BaseModel):
    version: str
    predictions: int
    median_ms: float
    p95_ms: float


class DailyCount(BaseModel):
    day: date
    predictions: int


class FeedbackStats(BaseModel):
    total: int
    by_rating: dict[str, int]


class AnalyticsResponse(BaseModel):
    success: Literal[True] = True
    window_days: int
    total_predictions: int
    uncertain_predictions: int
    predictions_by_class: dict[str, int]
    models: list[ModelUsage]
    daily: list[DailyCount]
    feedback: FeedbackStats
