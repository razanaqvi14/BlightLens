"""Evaluate an exported model on held-out leaves and write its report and model card.

    python ml/scripts/evaluate.py --model <file.onnx> --name compact
    python ml/scripts/evaluate.py --model <file.onnx> --name compact --publish 2.0.0

The uncertainty threshold is chosen on the validation split, with original and with swapped
backgrounds, because users' photos will not show the dataset's table. The test split is only
used for reporting. --publish copies the model into the backend and writes the
card that both the API and the website read.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "ml" / "src"), str(ROOT / "backend")]

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

from potato_ml.dataset import CLASSES, SEED, Dataset, load_index, split_indices
from potato_ml.metrics import summarise
from potato_ml.runtime import ARTIFACT_DIR, REPORT_DIR, load_image, predict, session
from potato_ml.shortcut import shortcut_report, with_new_background

LABELS = ("early_blight", "late_blight", "healthy")
NAMES = {"early_blight": "Early blight", "late_blight": "Late blight", "healthy": "Healthy"}
TARGET_ACCEPTED_ACCURACY = 0.99


def choose_threshold(probabilities: np.ndarray, labels: np.ndarray) -> dict:
    """Lowest threshold whose accepted validation predictions reach the target accuracy."""
    confidence = probabilities.max(axis=1)
    correct = probabilities.argmax(axis=1) == labels
    candidates = np.round(np.arange(0.50, 0.991, 0.01), 2)
    for threshold in candidates:
        accepted = confidence >= threshold
        if accepted.any() and correct[accepted].mean() >= TARGET_ACCEPTED_ACCURACY:
            break
    return {
        "threshold": float(threshold),
        "rule": f"lowest value at which accepted validation predictions are"
        f" >= {TARGET_ACCEPTED_ACCURACY:.0%} correct (searched 0.50-0.99)",
        "validation_coverage": float(accepted.mean()),
        "validation_accepted_accuracy": float(correct[accepted].mean()),
    }


def selective(probabilities: np.ndarray, labels: np.ndarray, threshold: float) -> dict:
    accepted = probabilities.max(axis=1) >= threshold
    correct = probabilities.argmax(axis=1) == labels
    return {
        "coverage": float(accepted.mean()),
        "accepted_accuracy": float(correct[accepted].mean()),
        "errors": int((~correct).sum()),
        "errors_flagged_uncertain": int((~correct & ~accepted).sum()),
    }


def corrupted(change):
    def transform(path: Path) -> np.ndarray:
        from app.ml.preprocessing import preprocess

        with Image.open(path) as image:
            return preprocess(change(image.convert("RGB")))[0]

    return transform


ROBUSTNESS = {
    "darker_40pct": lambda im: ImageEnhance.Brightness(im).enhance(0.6),
    "brighter_40pct": lambda im: ImageEnhance.Brightness(im).enhance(1.4),
    "gaussian_blur_r2": lambda im: im.filter(ImageFilter.GaussianBlur(2)),
    "rotated_90": lambda im: im.transpose(Image.Transpose.ROTATE_90),
    "leaf_60pct_of_frame": lambda im: _zoom_out(im, 0.6),
}


def _zoom_out(image: Image.Image, scale: float) -> Image.Image:
    """Shrink the picture and mirror its border, imitating a photo taken from further away."""
    size = round(image.width * scale)
    small = np.asarray(image.resize((size, size), Image.Resampling.BILINEAR))
    before = (image.width - size) // 2
    after = image.width - size - before
    return Image.fromarray(np.pad(small, ((before, after), (before, after), (0, 0)), "reflect"))


def input_limits(data: Dataset, index: np.ndarray) -> dict:
    """Ranges seen in training, used to warn about photos unlike them."""
    from app.ml.preprocessing import plant_fraction

    brightness, plant = [], []
    for i in index:
        with Image.open(data.paths[i]) as image:
            rgb = image.convert("RGB")
        brightness.append(np.asarray(rgb.convert("L")).mean())
        plant.append(plant_fraction(rgb))
    return {
        "min_brightness": round(float(np.min(brightness)) * 0.8, 1),
        "max_brightness": round(float(np.max(brightness)) * 1.15, 1),
        "min_plant_fraction": round(float(np.percentile(plant, 0.5)) * 0.5, 3),
        "rule": "training minimum and maximum brightness with a margin (x0.8, x1.15);"
        " half of the 0.5th percentile of the share of leaf-coloured pixels",
    }


def latency(model: Path, image: Path) -> dict:
    runtime = session(model)
    batch = load_image(image)[None]
    result = {}
    for name, outputs in (
        ("prediction", ["probabilities"]),
        ("with_gradcam", ["probabilities", "cam"]),
    ):
        times = []
        for _ in range(60):
            started = time.perf_counter()
            runtime.run(outputs, {"image": batch})
            times.append((time.perf_counter() - started) * 1000)
        result[f"{name}_median_ms"] = round(float(np.median(times[10:])), 2)
        result[f"{name}_p95_ms"] = round(float(np.percentile(times[10:], 95)), 2)
    return result | {"environment": "development desktop, 1 thread, ONNX Runtime CPU"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--name", required=True, help="folder name under ml/runs")
    parser.add_argument("--publish", metavar="VERSION")
    parser.add_argument("--data", type=Path, default=ROOT / "Data")
    args = parser.parse_args()

    data = load_index(args.data)
    split = split_indices(data)
    paths = {name: [data.paths[i] for i in index] for name, index in split.items()}
    labels = {name: data.labels[index] for name, index in split.items()}
    probabilities = {name: predict(args.model, paths[name]) for name in ("val", "test")}

    swapped = predict(args.model, paths["val"], with_new_background)
    uncertainty = choose_threshold(
        np.concatenate([probabilities["val"], swapped]), np.concatenate([labels["val"]] * 2)
    )
    training = json.loads((ROOT / "ml" / "runs" / args.name / "training.json").read_text())
    report = {
        "name": args.name,
        "protocol": "70/15/15 split grouped by physical leaf, stratified by class",
        "seed": SEED,
        "images": training["images"],
        "leaves": training["leaves"],
        "validation": summarise(probabilities["val"], labels["val"]),
        "test": summarise(probabilities["test"], labels["test"]),
        "uncertainty": uncertainty
        | {"test": selective(probabilities["test"], labels["test"], uncertainty["threshold"])},
        "shortcut_test": shortcut_report(args.model, paths["test"], labels["test"], load_image),
        "robustness_test_accuracy": {
            name: float(
                (
                    predict(args.model, paths["test"], corrupted(change)).argmax(1)
                    == labels["test"]
                ).mean()
            )
            for name, change in ROBUSTNESS.items()
        },
        "latency": latency(args.model, paths["test"][0]),
    }
    REPORT_DIR.mkdir(exist_ok=True)
    (REPORT_DIR / f"evaluation_{args.name}.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "validation"}, indent=1))
    if args.publish:
        publish(args.model, args.publish, report, training, data, split)


def publish(model, version, report, training, data, split) -> None:
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    target = ARTIFACT_DIR / "model.onnx"
    if model.resolve() != target.resolve():
        shutil.copyfile(model, target)
    test = report["test"]
    card = {
        "version": version,
        "labels": list(LABELS),
        "display_names": NAMES,
        "dataset_labels": dict(zip(LABELS, CLASSES, strict=True)),
        "trained_at": datetime.now(UTC).date().isoformat(),
        "artifact": {
            "format": "ONNX (float32)",
            "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
            "bytes": target.stat().st_size,
            "parameters": training["parameters"],
        },
        "input": {
            "width": 180,
            "height": 180,
            "channels": "RGB",
            "range": "0-255, scaled inside the network",
        },
        "data": {
            "images": report["images"],
            "leaves": report["leaves"],
            "protocol": report["protocol"],
        },
        "metrics": {
            "accuracy": test["accuracy"],
            "accuracy_95ci_image_level": test["accuracy_95ci_image_level"],
            "macro_f1": test["macro"]["f1-score"],
            "weighted_f1": test["weighted"]["f1-score"],
            "expected_calibration_error": test["expected_calibration_error"],
            "per_class": {
                label: {
                    "precision": test["per_class"][name]["precision"],
                    "recall": test["per_class"][name]["recall"],
                    "f1": test["per_class"][name]["f1-score"],
                    "support": int(test["per_class"][name]["support"]),
                }
                for label, name in zip(LABELS, CLASSES, strict=True)
            },
            "confusion_matrix": test["confusion_matrix"],
        },
        "robustness_test_accuracy": report["robustness_test_accuracy"],
        "shortcut_test": report["shortcut_test"],
        "original_model": {
            "shortcut_test": json.loads((REPORT_DIR / "baseline_audit.json").read_text())[
                "shortcut_test"
            ]
        },
        "uncertainty": report["uncertainty"],
        "input_limits": input_limits(data, split["train"]),
        "latency": report["latency"],
        "history": {
            key: [round(v, 4) for v in training["history"][key]]
            for key in ("accuracy", "val_accuracy", "loss", "val_loss")
        },
    }
    text = json.dumps(card, indent=2) + "\n"
    (ARTIFACT_DIR / "model_card.json").write_text(text, encoding="utf-8")
    website = ROOT / "frontend" / "lib" / "model-card.json"
    website.parent.mkdir(parents=True, exist_ok=True)
    website.write_text(text, encoding="utf-8")
    print(f"published version {version} to {target}")


if __name__ == "__main__":
    main()
