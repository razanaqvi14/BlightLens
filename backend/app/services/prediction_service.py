"""Coordinates decoding, inference and result formatting."""

import time
import uuid
from datetime import UTC, datetime
from threading import BoundedSemaphore, Lock

from app.core.errors import ApiError
from app.ml.classifier import LeafClassifier
from app.ml.heatmap import render_heatmap
from app.ml.preprocessing import INPUT_SIZE, to_model_input
from app.schemas.prediction import (
    ClassProbability,
    ImageInfo,
    ModelRef,
    PredictionResponse,
    Timing,
    Uncertainty,
    Warning,
)
from app.services.image_service import decode_image, quality_warnings


class PredictionService:
    """One prediction runs at a time: on a fraction of a CPU, parallel runs only add memory."""

    def __init__(self, classifier: LeafClassifier, max_megapixels: float, max_waiting: int) -> None:
        self.classifier = classifier
        self.max_megapixels = max_megapixels
        self._running = Lock()
        self._queue = BoundedSemaphore(max_waiting)

    def predict(self, data: bytes, explain: bool) -> PredictionResponse:
        if not self._queue.acquire(blocking=False):
            message = "The analyser is busy. Please try again in a few seconds."
            raise ApiError(503, "busy", message, {"Retry-After": "5"})
        try:
            with self._running:
                return self._predict(data, explain)
        finally:
            self._queue.release()

    def _predict(self, data: bytes, explain: bool) -> PredictionResponse:
        started = time.perf_counter()
        image = decode_image(data, self.max_megapixels)
        batch = to_model_input(image.region)
        decoded = time.perf_counter()
        result = self.classifier.classify(batch, explain)
        inferred = time.perf_counter()

        card = self.classifier.card
        names = card["display_names"]
        ranked = sorted(
            zip(self.classifier.labels, result.probabilities.tolist(), strict=True),
            key=lambda item: item[1],
            reverse=True,
        )
        label, confidence = ranked[0]
        warnings = quality_warnings(image, card["input_limits"])
        uncertain = confidence < self.classifier.threshold
        message = None
        if uncertain:
            message = (
                f"The model is not confident enough to name a condition. {names[label]} is only its"
                " closest match. Try a sharper photo of a single leaf, or ask a specialist."
            )
        heatmap = render_heatmap(result.cam) if result.cam is not None else None
        return PredictionResponse(
            prediction_id=uuid.uuid4(),
            created_at=datetime.now(UTC),
            predicted_class=label,
            display_name=names[label],
            confidence=confidence,
            probabilities=[
                ClassProbability(label=key, display_name=names[key], probability=value)
                for key, value in ranked
            ],
            uncertainty=Uncertainty(
                is_uncertain=uncertain, threshold=self.classifier.threshold, message=message
            ),
            warnings=[Warning(**item) for item in warnings],
            heatmap=heatmap,
            model=ModelRef(version=self.classifier.version, runtime="onnxruntime"),
            timing=Timing(
                preprocessing_ms=round((decoded - started) * 1000, 2),
                inference_ms=round((inferred - decoded) * 1000, 2),
                total_ms=round((time.perf_counter() - started) * 1000, 2),
            ),
            image=ImageInfo(
                width=image.width,
                height=image.height,
                format=image.format,
                analysed_size=INPUT_SIZE,
            ),
        )
