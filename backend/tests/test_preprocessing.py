import numpy as np
import pytest
from PIL import Image

from app.ml.preprocessing import preprocess, resize_bilinear, to_training_format
from tests.conftest import leaf_like


def test_output_matches_model_contract():
    batch = preprocess(leaf_like())
    assert batch.shape == (1, 180, 180, 3)
    assert batch.dtype == np.float32


def test_pixels_stay_in_0_255_because_the_network_rescales():
    batch = preprocess(Image.new("RGB", (256, 256), (255, 128, 0)))
    assert batch[0, 90, 90].tolist() == [255, 128, 0]


def test_channel_order_is_rgb():
    batch = preprocess(Image.new("RGB", (300, 300), (200, 10, 30)))
    assert batch[0, 0, 0].tolist() == [200, 10, 30]


def test_resize_uses_half_pixel_centres_without_antialiasing():
    # tf.image.resize of the ramp [0, 10, 20, 30] to 2 samples positions 0.5 and 2.5.
    ramp = np.tile(np.array([0, 10, 20, 30], dtype=np.uint8)[None, :, None], (4, 1, 3))
    assert resize_bilinear(ramp, 2)[0, :, 0].tolist() == [5.0, 25.0]
    # Shrinking 6 -> 2 samples positions 1 and 4 exactly; antialiasing would blend neighbours.
    spikes = np.tile(np.array([0, 90, 0, 0, 60, 0], dtype=np.uint8)[None, :, None], (6, 1, 3))
    assert resize_bilinear(spikes, 2)[0, :, 0].tolist() == [90.0, 60.0]


def test_non_square_photo_is_centre_cropped_not_stretched():
    photo = Image.new("RGB", (600, 200), "red")
    photo.paste(Image.new("RGB", (200, 200), "blue"), (200, 0))
    region = to_training_format(photo)
    assert region.size == (200, 200)
    assert region.getcolors() == [(200 * 200, (0, 0, 255))]


def test_training_sized_image_is_untouched():
    image = leaf_like()
    assert np.array_equal(np.asarray(to_training_format(image)), np.asarray(image))


def test_exif_orientation_is_applied():
    image = Image.new("RGB", (256, 256), "red")
    image.paste(Image.new("RGB", (256, 128), "blue"), (0, 0))
    exif = Image.Exif()
    exif[0x0112] = 3  # rotated by 180 degrees
    image.info["exif"] = exif.tobytes()
    image.getexif()[0x0112] = 3
    region = to_training_format(image)
    assert region.getpixel((128, 10)) == (255, 0, 0)
    assert region.getpixel((128, 245)) == (0, 0, 255)


@pytest.mark.parametrize("mode", ["L", "P", "CMYK", "RGBA", "LA", "I;16"])
def test_every_colour_mode_becomes_three_channels(mode):
    source = Image.new(mode, (64, 64)) if mode == "I;16" else leaf_like(64, 64).convert(mode)
    assert preprocess(source).shape == (1, 180, 180, 3)


def test_transparent_pixels_become_white():
    batch = preprocess(Image.new("RGBA", (256, 256), (0, 0, 0, 0)))
    assert (batch == 255).all()
