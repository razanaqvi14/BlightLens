"""Everything that reads or writes the database."""

import logging
import time
import uuid
from datetime import UTC, datetime, timedelta
from threading import Event

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.db.models import Feedback, Prediction
from app.db.session import Database
from app.schemas.analytics import AnalyticsResponse, DailyCount, FeedbackStats, ModelUsage
from app.schemas.feedback import FeedbackRequest
from app.schemas.prediction import PredictionResponse

logger = logging.getLogger(__name__)
PURGE_INTERVAL = 24 * 3600
MAX_SAVE_WAIT = 15.0  # seconds, long enough for a sleeping Neon database to wake up
MAX_PENDING = 1000


class AnalyticsService:
    def __init__(self, database: Database, retention_days: int) -> None:
        self.database = database
        self.retention_days = retention_days
        self._last_purge: float | None = None
        self._pending: dict[uuid.UUID, Event] = {}

    def announce(self, prediction_id: uuid.UUID) -> None:
        """Call before the response is sent, so that quick feedback can wait for the row."""
        if not self.database.configured:
            return
        while len(self._pending) >= MAX_PENDING:  # a dropped connection may never be recorded
            self._pending.pop(next(iter(self._pending)), None)
        self._pending[prediction_id] = Event()

    def record_prediction(self, result: PredictionResponse) -> None:
        """Runs after the response is sent. A database outage must never break an analysis."""
        if not self.database.configured:
            return
        row = {
            "id": result.prediction_id,
            "created_at": result.created_at,
            "predicted_class": result.predicted_class,
            "confidence": result.confidence,
            "probabilities": {p.label: round(p.probability, 6) for p in result.probabilities},
            "uncertain": result.uncertainty.is_uncertain,
            "model_version": result.model.version,
            "inference_ms": result.timing.inference_ms,
            "image_width": result.image.width,
            "image_height": result.image.height,
            "image_format": result.image.format,
        }
        try:
            # merge() makes a retry after an ambiguous commit harmless.
            self.database.run(lambda session: session.merge(Prediction(**row)))
        except Exception:
            logger.exception("prediction metadata was not saved")
        finally:
            saved = self._pending.pop(result.prediction_id, None)
            if saved:
                saved.set()
        try:
            self.purge_if_due()
        except Exception:
            logger.exception("retention purge failed")

    def purge_if_due(self) -> int:
        now = time.monotonic()
        if self._last_purge is not None and now - self._last_purge < PURGE_INTERVAL:
            return 0
        self._last_purge = now
        cutoff = datetime.now(UTC) - timedelta(days=self.retention_days)
        removed = self.database.run(
            lambda s: s.execute(delete(Prediction).where(Prediction.created_at < cutoff)).rowcount
        )
        logger.info("retention purge finished", extra={"removed": removed})
        return removed

    def save_feedback(self, request: FeedbackRequest) -> uuid.UUID:
        feedback_id = uuid.uuid4()
        pending = self._pending.get(request.prediction_id)
        if pending:
            pending.wait(MAX_SAVE_WAIT)

        def work(session: Session) -> None:
            if session.get(Prediction, request.prediction_id) is None:
                raise ApiError(
                    404,
                    "prediction_not_found",
                    "This analysis was not found. It may not be saved yet, or it was deleted.",
                )
            session.add(
                Feedback(
                    id=feedback_id,
                    prediction_id=request.prediction_id,
                    rating=request.rating,
                    reported_class=request.reported_class,
                    comment=request.comment,
                )
            )

        try:
            self.database.run(work)
        except IntegrityError as error:
            message = "Feedback was already submitted for this analysis."
            raise ApiError(409, "feedback_exists", message) from error
        return feedback_id

    def summary(self, days: int) -> AnalyticsResponse:
        since = datetime.now(UTC) - timedelta(days=days)

        def work(session: Session) -> AnalyticsResponse:
            recent = Prediction.created_at >= since
            total, uncertain = session.execute(
                select(func.count(), func.count().filter(Prediction.uncertain)).where(recent)
            ).one()
            classes = session.execute(
                select(Prediction.predicted_class, func.count())
                .where(recent)
                .group_by(Prediction.predicted_class)
            ).all()
            models = session.execute(
                select(
                    Prediction.model_version,
                    func.count(),
                    func.percentile_cont(0.5).within_group(Prediction.inference_ms),
                    func.percentile_cont(0.95).within_group(Prediction.inference_ms),
                )
                .where(recent)
                .group_by(Prediction.model_version)
            ).all()
            day = func.date(func.timezone("UTC", Prediction.created_at)).label("day")
            daily = session.execute(
                select(day, func.count()).where(recent).group_by(day).order_by(day)
            ).all()
            ratings = session.execute(
                select(Feedback.rating, func.count())
                .join(Prediction)
                .where(recent)
                .group_by(Feedback.rating)
            ).all()
            counts = dict(tuple(row) for row in ratings)
            return AnalyticsResponse(
                window_days=days,
                total_predictions=total,
                uncertain_predictions=uncertain,
                predictions_by_class=dict(tuple(row) for row in classes),
                models=[
                    ModelUsage(
                        version=v, predictions=n, median_ms=round(p50, 2), p95_ms=round(p95, 2)
                    )
                    for v, n, p50, p95 in models
                ],
                daily=[DailyCount(day=d, predictions=n) for d, n in daily],
                feedback=FeedbackStats(total=sum(counts.values()), by_rating=counts),
            )

        return self.database.run(work)
