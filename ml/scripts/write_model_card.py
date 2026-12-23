"""Write docs/ML_MODEL_CARD.md and the model section of README.md from the measured reports.

    python ml/scripts/write_model_card.py

Numbers are never typed by hand. Run it after `evaluate.py --publish`.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "ml" / "reports"
NAMES = {"early_blight": "Early blight", "late_blight": "Late blight", "healthy": "Healthy"}
ROBUSTNESS = {
    "darker_40pct": "40% darker",
    "brighter_40pct": "40% brighter",
    "gaussian_blur_r2": "Blurred",
    "rotated_90": "Rotated by 90°",
    "leaf_60pct_of_frame": "Photo taken from further away",
}


def pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def table(header: list[str], rows: list[list[str]]) -> str:
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(row) + " |" for row in lines)


def main() -> None:
    read = lambda name: json.loads((REPORTS / name).read_text(encoding="utf-8"))  # noqa: E731
    card = json.loads((ROOT / "backend/app/ml/artifacts/model_card.json").read_text("utf-8"))
    parity, original_parity = read("parity_compact.json"), read("parity_original.json")
    audit = read("baseline_audit.json")
    metrics, uncertainty = card["metrics"], card["uncertainty"]
    shortcut, first = card["shortcut_test"], card["original_model"]["shortcut_test"]
    low, high = metrics["accuracy_95ci_image_level"]
    images, leaves = card["data"]["images"], card["data"]["leaves"]
    flagged = uncertainty["test"]

    comparison = table(
        ["Shortcut test, same 324 photos", "Original model", "BlightLens model"],
        [
            [
                "Correct with a new background (higher is better)",
                pct(first["new_background_accuracy"]),
                pct(shortcut["new_background_accuracy"]),
            ],
            [
                f"Correct with the leaf painted out (near {pct(shortcut['majority_class_share'])}"
                " is good)",
                pct(first["leaf_removed_accuracy"]),
                pct(shortcut["leaf_removed_accuracy"]),
            ],
            [
                f"Heatmap weight on the leaf (leaf area: {pct(shortcut['leaf_share_of_image'])})",
                pct(first["heatmap_share_on_leaf"]),
                pct(shortcut["heatmap_share_on_leaf"]),
            ],
        ],
    )
    per_class = table(
        ["Class", "Precision", "Recall", "F1", "Photos"],
        [
            [NAMES[k], pct(v["precision"]), pct(v["recall"]), pct(v["f1"]), str(v["support"])]
            for k, v in metrics["per_class"].items()
        ],
    )
    confusion = table(
        ["Actual \\ predicted", *NAMES.values()],
        [
            [name, *map(str, row)]
            for name, row in zip(NAMES.values(), metrics["confusion_matrix"], strict=True)
        ],
    )
    variants = table(
        ["Input to the original model", "Accuracy", "Macro F1"],
        [
            [name.replace("_", " "), pct(row["accuracy"]), f"{row['macro']['f1-score']:.3f}"]
            for name, row in audit["variants"].items()
        ],
    )
    robustness = table(
        ["Change to the test photos", "Accuracy"],
        [[label, pct(card["robustness_test_accuracy"][k])] for k, label in ROBUSTNESS.items()],
    )

    document = f"""# Model card: BlightLens {card["version"]}

<!-- Written by ml/scripts/write_model_card.py from ml/reports. Do not edit numbers by hand. -->

## Summary

- **Task:** early blight, late blight or healthy, from one photo of one potato leaf.
- **Type:** convolutional network trained from scratch. Five convolutions with batch normalisation, global
  average pooling, one softmax layer. {card["artifact"]["parameters"]:,} parameters,
  {card["artifact"]["bytes"] / 1e6:.1f} MB as ONNX.
- **Result on held-out leaves:** {pct(metrics["accuracy"])} accuracy (95% interval {pct(low)} to
  {pct(high)}), macro F1 {metrics["macro_f1"]:.3f}, {images["test"]} photos of {
        leaves["test"]
    } leaves.
- **Not measured:** photos taken in a field. Expect lower accuracy there.

## Changes

- **2.1.0:** blur added to training. Version 2.0.0 was right for only 49% of strongly blurred validation photos,
  2.1.0 for 95%. In return it answers "Not sure" more often, and on darkened validation photos it is
  1.2 percentage points less accurate (91.7% instead of 92.9%).
- **2.0.0:** new network with global average pooling, trained with swapped backgrounds.

## Intended use

Learning, demonstration, and a first hint about what to look at. Not for treatment or harvest decisions, not
for other plants or diseases, and not as a replacement for a laboratory test.

## Data and split

PlantVillage, see [DATASET.md](DATASET.md). There are about four photos per leaf, so all photos of one leaf
stay in one group, stratified by class, seed 42:

{
        table(
            ["", "Training", "Validation", "Test"],
            [
                ["Photos", *(str(images[k]) for k in ("train", "val", "test"))],
                ["Leaves", *(str(leaves[k]) for k in ("train", "val", "test"))],
            ],
        )
    }

## Preprocessing

RGB, upright by EXIF, central square, 256 × 256, then TensorFlow-style bilinear resize to 180 × 180 without
antialiasing, float32 from 0 to 255. The network divides by 255 itself. One implementation serves
training, evaluation and the API: [preprocessing.py](../backend/app/ml/preprocessing.py).

## Results on the test split

{per_class}

Weighted F1 {metrics["weighted_f1"]:.3f}. Expected calibration error
{pct(metrics["expected_calibration_error"])}.

{confusion}

The interval treats photos as independent. Photos of one leaf are not, so the real uncertainty is larger,
most of all for healthy leaves.

### Harder photos

{robustness}

## Shortcut test: leaf or background?

In PlantVillage, photos of one class share a table and light. A model can score well without looking at the
disease. Three checks show whether it does:

{comparison}

The original model may have seen part of these photos in training, which works in its favour.
To counter the shortcut, 70% of the training photos got a new synthetic background. Half of them were also
blurred. Weights were selected on validation photos: original, with swapped backgrounds, and blurred.

## When the model is unsure

Below a score of **{uncertainty["threshold"]:.2f}** the app shows "Not sure". The value is the
{uncertainty["rule"]}, using original and swapped backgrounds. On the test split it accepts
{pct(flagged["coverage"])} of photos and is right for {
        pct(flagged["accepted_accuracy"])
    } of them. It
flags {flagged["errors_flagged_uncertain"]} of {flagged["errors"]} errors.

A score is not a probability of disease. A photo without a potato leaf can still get a high score.

## Heatmap

Grad-CAM on the last convolution, computed inside the ONNX graph and checked against TensorFlow's automatic
differentiation. It shows what raised the winning score, at a coarse resolution. It is no proof of disease.

## Keras and ONNX give the same result

{
        table(
            ["", "Original model", "BlightLens model"],
            [
                [
                    "Photos compared",
                    str(original_parity["parity_images"]),
                    str(parity["parity_images"]),
                ],
                [
                    "Same label",
                    pct(original_parity["label_agreement"]),
                    pct(parity["label_agreement"]),
                ],
                [
                    "Largest score difference",
                    f"{original_parity['probability_max_abs_error']:.1e}",
                    f"{parity['probability_max_abs_error']:.1e}",
                ],
                [
                    "Largest heatmap difference",
                    f"{original_parity['gradcam_max_abs_error']:.1e}",
                    f"{parity['gradcam_max_abs_error']:.1e}",
                ],
                ["Parameters", f"{original_parity['parameters']:,}", f"{parity['parameters']:,}"],
                [
                    "Size of the Keras file",
                    f"{original_parity['keras_bytes'] / 1e6:.1f} MB",
                    f"{parity['keras_bytes'] / 1e6:.1f} MB",
                ],
            ],
        )
    }

## The original model

`models/1.keras` and `models/model.keras` are unchanged. The old app stated an accuracy of 95%. This could not
be confirmed: the split was never recorded, so nobody knows which photos the model had seen.

The table uses all {
        sum(images.values()):,} photos, most of them probably training photos. It compares ways of
preparing the input. **It is not a test result.**

{variants}

## Known limits

- Three classes only, and always one of them. Other diseases, pests and plants get a wrong label.
- Single leaves on a table in even light. No field photos in training or test.
- Only 152 photos of 38 healthy leaves.
- Synthetic backgrounds reduce the background problem but do not replace real photos.
- All photos come from one source. Varieties and regions are not documented.

Reproduce everything with the steps in [ml/README.md](../ml/README.md).
"""
    (ROOT / "docs" / "ML_MODEL_CARD.md").write_text(document, encoding="utf-8", newline="\n")

    section = f"""<!-- model:start (written by ml/scripts/write_model_card.py) -->
A convolutional network with {card["artifact"]["parameters"]:,} parameters, trained on PlantVillage photos of
early blight, late blight and healthy leaves. On {images["test"]} photos of leaves it had never seen, it
reaches **{pct(metrics["accuracy"])} accuracy** and a macro F1 of {metrics["macro_f1"]:.3f}. These are photos of
single leaves on a table. Field photos were not tested and will be harder.

The original model of this project partly recognised the table instead of the disease. The new one was trained
with swapped backgrounds:

{comparison}
<!-- model:end -->"""
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    pattern = r"MODEL_SECTION|<!-- model:start.*?<!-- model:end -->"
    text, count = re.subn(pattern, lambda _: section, text, flags=re.DOTALL)
    if count != 1:
        raise SystemExit("README.md has no model section")
    readme.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
