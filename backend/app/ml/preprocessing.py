"""The single preprocessing pipeline shared by the API and every ML script.

What the trained network expects (read from the Keras graph, checked in
``ml/scripts/export_onnx.py``):

* RGB channel order, float32, pixel values in **0-255**. The network divides by
  255 itself, so normalising here would scale the image twice.
* 180x180 pixels, produced by TensorFlow's bilinear resize *without*
  antialiasing. Pillow's bilinear filter does antialias when shrinking and
  gives measurably different pixels, so the resize is reimplemented below.

Training images are 256x256 squares. Uploaded photos are therefore first brought
to that format: rotated according to EXIF, centre-cropped to a square (the
network never saw stretched leaves), and reduced to 256x256 with an antialiased
filter. For an image that is already 256x256 those steps do nothing, so results
match the training pipeline exactly.
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageOps

INPUT_SIZE = 180
SOURCE_SIZE = 256
CHANNELS = 3


def to_rgb(image: Image.Image) -> Image.Image:
    """Apply EXIF orientation and return an RGB image, flattening transparency on white."""
    image = ImageOps.exif_transpose(image)
    if image.mode in ("RGBA", "LA", "PA") or "transparency" in image.info:
        rgba = image.convert("RGBA")
        background = Image.new("RGBA", rgba.size, "white")
        return Image.alpha_composite(background, rgba).convert("RGB")
    return image.convert("RGB")


def to_training_format(image: Image.Image) -> Image.Image:
    """Return the square RGB region the network will analyse, at most 256x256."""
    image = to_rgb(image)
    width, height = image.size
    side = min(width, height)
    if width != height:
        left, top = (width - side) // 2, (height - side) // 2
        image = image.crop((left, top, left + side, top + side))
    if side > SOURCE_SIZE:
        image = image.resize((SOURCE_SIZE, SOURCE_SIZE), Image.Resampling.BOX, reducing_gap=2.0)
    return image


def _axis_weights(source: int, target: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Half-pixel-centre sampling positions, as used by ``tf.image.resize``."""
    position = (np.arange(target, dtype=np.float32) + 0.5) * (source / target) - 0.5
    lower = np.floor(position)
    fraction = (position - lower).astype(np.float32)
    low = np.clip(lower, 0, source - 1).astype(np.intp)
    high = np.clip(lower + 1, 0, source - 1).astype(np.intp)
    return low, high, fraction


def resize_bilinear(pixels: np.ndarray, size: int = INPUT_SIZE) -> np.ndarray:
    """Bilinear resize without antialiasing, equivalent to ``tf.image.resize``."""
    height, width = pixels.shape[:2]
    pixels = pixels.astype(np.float32, copy=False)
    if (height, width) == (size, size):
        return pixels
    y0, y1, fy = _axis_weights(height, size)
    x0, x1, fx = _axis_weights(width, size)
    fx = fx[None, :, None]
    fy = fy[:, None, None]
    top = pixels[y0]
    bottom = pixels[y1]
    top = top[:, x0] + (top[:, x1] - top[:, x0]) * fx
    bottom = bottom[:, x0] + (bottom[:, x1] - bottom[:, x0]) * fx
    return top + (bottom - top) * fy


def to_model_input(region: Image.Image) -> np.ndarray:
    """Convert the output of :func:`to_training_format` to a (1, 180, 180, 3) batch."""
    pixels = np.asarray(region)
    if pixels.ndim != 3 or pixels.shape[2] != CHANNELS:
        raise ValueError(f"expected an RGB image, got array of shape {pixels.shape}")
    return resize_bilinear(pixels)[None, ...]


def preprocess(image: Image.Image) -> np.ndarray:
    """Full pipeline: decoded image in, network-ready batch out."""
    return to_model_input(to_training_format(image))


def plant_fraction(region: Image.Image) -> float:
    """Share of pixels whose hue and saturation are typical of leaf tissue (yellow to green)."""
    hsv = np.asarray(region.convert("HSV"))
    hue, saturation, value = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    # Pillow scales hue to 0-255: 28..128 is roughly 40 to 180 degrees.
    return float(((hue >= 28) & (hue <= 128) & (saturation >= 38) & (value >= 25)).mean())
