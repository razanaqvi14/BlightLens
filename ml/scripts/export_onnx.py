"""Convert a Keras model to ONNX and prove that both make the same predictions.

    python ml/scripts/export_onnx.py --keras models/1.keras --out <file.onnx>

Checks, on real images when the dataset is present:
  * our NumPy resize equals TensorFlow's resize,
  * ONNX probabilities equal Keras probabilities,
  * the analytical Grad-CAM equals an autograd Grad-CAM.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "ml" / "src"), str(ROOT / "backend")]

import keras
import numpy as np
import onnx
import tensorflow as tf
from PIL import Image

from potato_ml.dataset import load_index
from potato_ml.onnx_export import build_onnx, flat_layers
from potato_ml.runtime import load_batch, predict, session

INPUT = 180


def autograd_cam(layers: list, batch: np.ndarray) -> np.ndarray:
    """Textbook Grad-CAM on the logits, used only as the reference for the ONNX branch."""
    last = max(i for i, layer in enumerate(layers) if type(layer).__name__ in ("Conv2D", "ReLU"))
    x = tf.constant(batch)
    for layer in layers[: last + 1]:
        x = layer(x, training=False) if type(layer).__name__ == "Dropout" else layer(x)
    with tf.GradientTape() as tape:
        tape.watch(x)
        y = x
        for layer in layers[last + 1 : -1]:
            y = layer(y, training=False) if type(layer).__name__ == "Dropout" else layer(y)
        kernel, bias = layers[-1].get_weights()
        logits = tf.matmul(y, kernel) + bias
        score = tf.reduce_max(logits, axis=1)
    weights = tf.reduce_mean(tape.gradient(score, x), axis=(1, 2), keepdims=True)
    return tf.nn.relu(tf.reduce_sum(x * weights, axis=-1)).numpy()


def normalise(cam: np.ndarray) -> np.ndarray:
    return cam / cam.max() if cam.max() > 0 else cam


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keras", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--data", type=Path, default=ROOT / "Data")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()

    source_hash = hashlib.sha256(args.keras.read_bytes()).hexdigest()
    model = keras.models.load_model(args.keras, compile=False)
    exported = build_onnx(model, INPUT, {"source_sha256": source_hash, "source": args.keras.name})
    args.out.parent.mkdir(parents=True, exist_ok=True)
    onnx.save(exported, args.out)

    data = load_index(args.data)
    paths = data.paths
    raw = [np.asarray(Image.open(p).convert("RGB")) for p in paths[::40]]
    from app.ml.preprocessing import resize_bilinear

    resize_error = max(
        float(np.abs(tf.image.resize(r, (INPUT, INPUT)).numpy() - resize_bilinear(r)).max())
        for r in raw
    )
    keras_probs = np.concatenate(
        [
            model.predict_on_batch(load_batch(paths[start : start + 64]))
            for start in range(0, len(paths), 64)
        ]
    )
    onnx_probs = predict(args.out, paths)

    layers = [layer for layer in flat_layers(model) if type(layer).__name__ != "InputLayer"]
    runtime = session(args.out)
    cam_errors = []
    for x in load_batch(paths[::80]):
        ours = normalise(runtime.run(["cam"], {"image": x[None]})[0][0])
        cam_errors.append(float(np.abs(ours - normalise(autograd_cam(layers, x[None])[0])).max()))

    report = {
        "keras_file": args.keras.name,
        "keras_sha256": source_hash,
        "keras_bytes": args.keras.stat().st_size,
        "onnx_sha256": hashlib.sha256(args.out.read_bytes()).hexdigest(),
        "onnx_bytes": args.out.stat().st_size,
        "parameters": model.count_params(),
        "input_shape": [None, *model.input_shape[1:]],
        "output_shape": [None, *model.output_shape[1:]],
        "verified_with": {"tensorflow": tf.__version__, "keras": keras.__version__},
        "resize_max_abs_error_0_255": resize_error,
        "parity_images": len(paths),
        "probability_max_abs_error": float(np.abs(keras_probs - onnx_probs).max()),
        "label_agreement": float((keras_probs.argmax(1) == onnx_probs.argmax(1)).mean()),
        "gradcam_max_abs_error": max(cam_errors),
    }
    print(json.dumps(report, indent=2))
    if report["label_agreement"] < 1 or report["probability_max_abs_error"] > 1e-3:
        raise SystemExit("exported model is not equivalent to the Keras model")
    if report["gradcam_max_abs_error"] > 1e-2 or resize_error > 1e-2:
        raise SystemExit("Grad-CAM or preprocessing does not match TensorFlow")
    if args.report:
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
