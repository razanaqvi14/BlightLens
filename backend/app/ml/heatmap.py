"""Renders a Grad-CAM map as a transparent PNG to lay over the analysed square."""

import base64
import io

import numpy as np
from PIL import Image

SIZE = 256
# Yellow to deep magenta: visible on green and brown leaves, and readable without red-green vision.
_STOPS = np.array([0.0, 0.5, 1.0])
_COLOURS = np.array([[255, 232, 92], [240, 88, 86], [122, 20, 118]], dtype=np.float64)


def render_heatmap(cam: np.ndarray) -> str | None:
    """Return a data URL, or None when no region supported the prediction."""
    peak = float(cam.max())
    if not np.isfinite(peak) or peak <= 0:
        return None
    small = Image.fromarray((cam / peak * 255).astype(np.uint8), mode="L")
    level = np.asarray(small.resize((SIZE, SIZE), Image.Resampling.BICUBIC), dtype=np.float64) / 255
    rgba = np.empty((SIZE, SIZE, 4), dtype=np.uint8)
    for channel in range(3):
        rgba[..., channel] = np.interp(level, _STOPS, _COLOURS[:, channel])
    rgba[..., 3] = np.clip(level * 1.15, 0, 1) * 235
    buffer = io.BytesIO()
    Image.fromarray(rgba, mode="RGBA").save(buffer, format="PNG", compress_level=6)
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()
