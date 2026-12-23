"""Helpers for running exported models over the dataset quickly."""

from __future__ import annotations

import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ["ORT_DISABLE_TELEMETRY"] = "1"  # must be set before the import

import numpy as np
import onnxruntime as ort
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "backend"))

from app.ml.preprocessing import preprocess

ARTIFACT_DIR = ROOT / "backend" / "app" / "ml" / "artifacts"
REPORT_DIR = ROOT / "ml" / "reports"


def load_image(path: Path) -> np.ndarray:
    with Image.open(path) as image:
        return preprocess(image)[0]


def load_batch(paths: list[Path], transform=load_image, workers: int = 4) -> np.ndarray:
    with ThreadPoolExecutor(workers) as pool:
        return np.stack(list(pool.map(transform, paths)))


def session(path: Path, threads: int = 1) -> ort.InferenceSession:
    options = ort.SessionOptions()
    options.intra_op_num_threads = threads
    options.inter_op_num_threads = 1
    return ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


def predict(path: Path, images: list[Path], transform=load_image, workers: int = 4) -> np.ndarray:
    """Class probabilities for image files, streamed so memory use stays flat."""
    model = session(path)

    def run(image: Path) -> np.ndarray:
        batch = np.ascontiguousarray(transform(image)[None], dtype=np.float32)
        return model.run(["probabilities"], {"image": batch})[0][0]

    with ThreadPoolExecutor(workers) as pool:
        return np.stack(list(pool.map(run, images)))
