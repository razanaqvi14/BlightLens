"""Turns untrusted bytes into a validated RGB image, entirely in memory."""

import io
import warnings
from dataclasses import dataclass

import numpy as np
from PIL import Image

from app.core.errors import ApiError
from app.ml.preprocessing import INPUT_SIZE, plant_fraction, to_training_format

ALLOWED_FORMATS = ("JPEG", "PNG", "WEBP")
MIN_SIDE = 32
MAX_ASPECT_RATIO = 6
QUALITY_MESSAGES = {
    "low_resolution": "The image is smaller than the model input, so detail is missing."
    " A larger photo may give a different result.",
    "too_dark": "The photo is darker than the images the model learned from.",
    "too_bright": "The photo is brighter than the images the model learned from.",
    "no_leaf_detected": "Very little of this image has leaf colours. The model always picks one"
    " of its three classes, even when there is no potato leaf.",
}


@dataclass(frozen=True, slots=True)
class LeafImage:
    region: Image.Image
    width: int
    height: int
    format: str


def _signature_format(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "JPEG"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "WEBP"
    return None


def decode_image(data: bytes, max_megapixels: float) -> LeafImage:
    """Validate and decode. File name and declared content type are never consulted."""
    if not data:
        raise ApiError(400, "empty_file", "The file is empty.")
    kind = _signature_format(data)
    if kind is None:
        raise ApiError(415, "unsupported_format", "Please upload a JPEG, PNG or WebP photo.")

    corrupted = ApiError(400, "corrupted_image", "This image is damaged and could not be read.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            image = Image.open(io.BytesIO(data), formats=[kind])
        # The header is parsed but no pixels are decoded yet, so oversized images cost nothing.
        width, height = image.size
        if width * height > max_megapixels * 1_000_000:
            raise ApiError(
                413,
                "too_many_pixels",
                f"The image has more than {max_megapixels:g} megapixels. Please use a smaller one.",
            )
        if min(width, height) < MIN_SIDE:
            message = f"The image must be at least {MIN_SIDE} pixels on each side."
            raise ApiError(422, "image_too_small", message)
        if max(width, height) > MAX_ASPECT_RATIO * min(width, height):
            message = "The image is too narrow. Please crop it closer to the leaf."
            raise ApiError(422, "unusual_shape", message)
        # Lets the JPEG decoder skip detail that the 256 px reduction would discard anyway.
        image.draft("RGB", (1024, 1024))
        image.load()
        region = to_training_format(image)
    except ApiError:
        raise
    except Image.DecompressionBombError as error:
        raise ApiError(413, "too_many_pixels", "The image has too many pixels.") from error
    except (OSError, ValueError, SyntaxError, IndexError, TypeError, EOFError) as error:
        raise corrupted from error
    return LeafImage(region, width, height, kind)


def quality_warnings(image: LeafImage, limits: dict[str, float]) -> list[dict[str, str]]:
    """Cheap checks for photos unlike the training images. Limits come from the model card."""
    found = []
    if min(image.width, image.height) < INPUT_SIZE:
        found.append("low_resolution")
    brightness = float(np.asarray(image.region.convert("L")).mean())
    if brightness < limits["min_brightness"]:
        found.append("too_dark")
    elif brightness > limits["max_brightness"]:
        found.append("too_bright")
    if plant_fraction(image.region) < limits["min_plant_fraction"]:
        found.append("no_leaf_detected")
    return [{"code": code, "message": QUALITY_MESSAGES[code]} for code in found]
