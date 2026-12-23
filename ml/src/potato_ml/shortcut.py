"""Does a model look at the leaf, or at the table it lies on?"""

from __future__ import annotations

import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from app.ml.preprocessing import INPUT_SIZE, resize_bilinear
from potato_ml.background import (
    is_plausible,
    leaf_mask,
    random_background,
    remove_leaf,
    replace_background,
)
from potato_ml.runtime import predict, session


def _pixels(path: Path) -> np.ndarray:
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB"))


def with_new_background(path: Path) -> np.ndarray:
    """Same leaf on a synthetic background. Seeded by file name, so it is reproducible."""
    image = _pixels(path)
    rng = np.random.default_rng(zlib.crc32(path.name.encode()))
    background = random_background(rng, image.shape[0])
    return resize_bilinear(replace_background(image, leaf_mask(image), background))


def without_leaf(path: Path) -> np.ndarray:
    image = _pixels(path)
    return resize_bilinear(remove_leaf(image, leaf_mask(image)))


def heatmap_on_leaf(model: Path, paths: list[Path], transform) -> dict:
    """Share of Grad-CAM weight that falls on the leaf, next to the leaf's share of the area."""
    runtime = session(model)

    def measure(path: Path) -> tuple[float, float] | None:
        mask = leaf_mask(_pixels(path))
        cam = runtime.run(["cam"], {"image": transform(path)[None]})[0][0]
        if not is_plausible(mask) or cam.sum() <= 0:
            return None
        grid = resize_bilinear(mask[..., None].astype(np.float32), INPUT_SIZE)
        small = np.asarray(
            Image.fromarray(grid[..., 0]).resize(cam.shape[::-1], Image.Resampling.BOX)
        )
        return float((cam * small).sum() / cam.sum()), float(small.mean())

    with ThreadPoolExecutor(4) as pool:
        rows = np.array([row for row in pool.map(measure, paths) if row is not None])
    return {
        "heatmap_share_on_leaf": float(rows[:, 0].mean()),
        "leaf_share_of_image": float(rows[:, 1].mean()),
        "photos_with_a_heatmap": len(rows),
    }


def shortcut_report(model: Path, paths: list[Path], labels: np.ndarray, transform) -> dict:
    def accuracy(change) -> float:
        return float((predict(model, paths, change).argmax(1) == labels).mean())

    return {
        "leaf_removed_accuracy": accuracy(without_leaf),
        "majority_class_share": float(np.bincount(labels).max() / len(labels)),
        "new_background_accuracy": accuracy(with_new_background),
        **heatmap_on_leaf(model, paths, transform),
    }
