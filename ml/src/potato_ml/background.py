"""Leaf segmentation and background replacement.

PlantVillage photos of one class were often taken on the same table under the same light, so a
network can score well by recognising the background. These helpers measure that shortcut and
remove it during training.
"""

from __future__ import annotations

import numpy as np
from PIL import Image
from scipy import ndimage


def leaf_mask(image: np.ndarray) -> np.ndarray:
    """Boolean mask of the leaf in a PlantVillage photo (grey table, one centred leaf).

    Leaf tissue, including brown lesions, is more yellow than the grey-violet background, so
    the blue channel is low compared with the brighter of red and green.
    """
    pixels = ndimage.gaussian_filter(image.astype(np.float32), (1.2, 1.2, 0))
    red, green, blue = pixels[..., 0], pixels[..., 1], pixels[..., 2]
    yellowness = (np.maximum(red, green) - blue) / (pixels.max(axis=-1) + 12)
    border = np.concatenate([yellowness[:6].ravel(), yellowness[-6:].ravel(),
                             yellowness[:, :6].ravel(), yellowness[:, -6:].ravel()])  # fmt: skip
    low, high = float(np.median(border)), float(np.percentile(yellowness, 90))
    mask = yellowness > low + 0.38 * (high - low)
    mask = ndimage.binary_opening(mask, iterations=2)
    mask = ndimage.binary_closing(np.pad(mask, 12), iterations=8)[12:-12, 12:-12]
    regions, count = ndimage.label(mask)
    if count == 0:
        return np.zeros(mask.shape, dtype=bool)
    sizes = ndimage.sum_labels(mask, regions, np.arange(1, count + 1))
    return ndimage.binary_fill_holes(regions == int(np.argmax(sizes)) + 1)


def is_plausible(mask: np.ndarray) -> bool:
    return 0.12 < mask.mean() < 0.92


def soft_edge(mask: np.ndarray) -> np.ndarray:
    return ndimage.gaussian_filter(mask.astype(np.float32), 1.0)[..., None]


def random_background(rng: np.random.Generator, size: int) -> np.ndarray:
    """Smooth colour variation plus grain: soil, wood, paper, cloth or foliage-like tones."""
    base = rng.uniform(20, 235, 3)
    if rng.random() < 0.5:  # half of the backgrounds are nearly neutral, like most tables
        base = base.mean() + rng.uniform(-18, 18, 3)
    cells = int(rng.integers(2, 24))
    coarse = rng.normal(0, rng.uniform(4, 45), (cells, cells, 1)) + rng.normal(
        0, 6, (cells, cells, 3)
    )
    field = np.stack(
        [
            np.asarray(
                Image.fromarray(coarse[..., channel].astype(np.float32)).resize(
                    (size, size), Image.Resampling.BICUBIC
                )
            )
            for channel in range(3)
        ],
        axis=-1,
    )
    grain = rng.normal(0, rng.uniform(1, 16), (size, size, 1))
    return np.clip(base + field + grain, 0, 255).astype(np.float32)


def replace_background(image: np.ndarray, mask: np.ndarray, background: np.ndarray) -> np.ndarray:
    alpha = soft_edge(mask)
    return (image * alpha + background * (1 - alpha)).astype(np.float32)


def remove_leaf(image: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Paint the leaf in the mean background colour: only the table is left."""
    outside = ~ndimage.binary_dilation(mask, iterations=6)
    colour = image[outside].mean(axis=0) if outside.any() else image.mean(axis=(0, 1))
    alpha = np.clip(soft_edge(~outside) * 1.0, 0, 1)
    return (colour * alpha + image * (1 - alpha)).astype(np.float32)
