"""Classification and calibration metrics used in every report."""

from __future__ import annotations

import numpy as np
from sklearn.metrics import classification_report, confusion_matrix

from potato_ml.dataset import CLASSES


def expected_calibration_error(probabilities: np.ndarray, labels: np.ndarray, bins=15) -> float:
    confidence = probabilities.max(axis=1)
    correct = probabilities.argmax(axis=1) == labels
    bucket = np.minimum((confidence * bins).astype(int), bins - 1)
    error = 0.0
    for index in range(bins):
        members = bucket == index
        if members.any():
            error += members.mean() * abs(correct[members].mean() - confidence[members].mean())
    return float(error)


def wilson_interval(correct: int, total: int, z: float = 1.96) -> list[float]:
    p = correct / total
    centre = (p + z * z / (2 * total)) / (1 + z * z / total)
    half = z * np.sqrt(p * (1 - p) / total + z * z / (4 * total**2)) / (1 + z * z / total)
    return [float(centre - half), float(centre + half)]


def summarise(probabilities: np.ndarray, labels: np.ndarray) -> dict:
    predicted = probabilities.argmax(axis=1)
    order = list(range(len(CLASSES)))
    report = classification_report(
        labels, predicted, labels=order, target_names=CLASSES, output_dict=True, zero_division=0
    )
    correct = int((predicted == labels).sum())
    return {
        "samples": len(labels),
        "accuracy": correct / len(labels),
        "accuracy_95ci_image_level": wilson_interval(correct, len(labels)),
        "macro": report["macro avg"],
        "weighted": report["weighted avg"],
        "per_class": {name: report[name] for name in CLASSES},
        "confusion_matrix": confusion_matrix(labels, predicted, labels=order).tolist(),
        "expected_calibration_error": expected_calibration_error(probabilities, labels),
        "class_distribution": {n: int((labels == i).sum()) for i, n in enumerate(CLASSES)},
    }
