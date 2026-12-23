"""Measure what the original model does under different preprocessing choices.

    python ml/scripts/audit_baseline.py --model <original.onnx>

The original train/test split was never recorded, so most of these images were
probably used for training. The numbers compare preprocessing variants; they are
not an estimate of accuracy on new leaves.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "ml" / "src"), str(ROOT / "backend")]

import numpy as np
from PIL import Image

from potato_ml.dataset import load_index, split_indices
from potato_ml.metrics import summarise
from potato_ml.runtime import REPORT_DIR, load_image, predict
from potato_ml.shortcut import shortcut_report


def pillow_resize(path: Path) -> np.ndarray:
    with Image.open(path) as image:
        small = image.convert("RGB").resize((180, 180), Image.Resampling.BILINEAR)
        return np.asarray(small, dtype=np.float32)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--data", type=Path, default=ROOT / "Data")
    args = parser.parse_args()

    data = load_index(args.data)
    variants = {
        "rgb_0_255_training_resize": load_image,
        "bgr_channel_order_as_in_notebook": lambda path: load_image(path)[..., ::-1],
        "scaled_twice_0_1": lambda path: load_image(path) / 255.0,
        "pillow_antialiased_resize": pillow_resize,
    }
    report = {
        "note": "Includes images the model was probably trained on. Not a test-set result.",
        "variants": {},
    }
    for name, transform in variants.items():
        probabilities = predict(args.model, data.paths, transform)
        report["variants"][name] = summarise(probabilities, data.labels)
        if name == "rgb_0_255_training_resize":
            test = split_indices(data)["test"]
            report["same_test_leaves_as_retrained_model"] = summarise(
                probabilities[test], data.labels[test]
            )
            report["shortcut_test"] = shortcut_report(
                args.model, [data.paths[i] for i in test], data.labels[test], load_image
            )
        summary = report["variants"][name]
        print(
            f"{name:36s} acc={summary['accuracy']:.4f} macroF1={summary['macro']['f1-score']:.4f}"
        )
        print("   ", summary["confusion_matrix"])
    REPORT_DIR.mkdir(exist_ok=True)
    target = REPORT_DIR / "baseline_audit.json"
    target.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
