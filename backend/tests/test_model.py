"""Integration tests with the deployed model and real, held-out leaves."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from app.ml.classifier import CARD_PATH, MODEL_PATH, LeafClassifier, ModelError
from app.ml.preprocessing import preprocess

FIXTURES = sorted((Path(__file__).parent / "fixtures").glob("*.jpg"))
WEBSITE_CARD = Path(__file__).parents[2] / "frontend" / "lib" / "model-card.json"


@pytest.fixture(scope="module")
def classifier() -> LeafClassifier:
    return LeafClassifier()


def test_fixtures_cover_every_class():
    assert {p.stem.rsplit("_", 1)[0] for p in FIXTURES} == {
        "early_blight", "late_blight", "healthy",
    }  # fmt: skip


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.stem)
def test_known_leaves_are_classified_correctly(classifier, path):
    with Image.open(path) as image:
        result = classifier.classify(preprocess(image), explain=False)
    assert classifier.labels[result.probabilities.argmax()] == path.stem.rsplit("_", 1)[0]
    assert result.cam is None


def test_heatmap_follows_the_input(classifier):
    with Image.open(FIXTURES[0]) as image:
        batch = preprocess(image)
    first = classifier.classify(batch, explain=True)
    again = classifier.classify(batch, explain=True)
    flipped = classifier.classify(batch[:, :, ::-1].copy(), explain=True)
    assert first.cam.ndim == 2
    assert first.cam.min() >= 0
    assert first.cam.max() > 0
    assert np.array_equal(first.cam, again.cam)
    assert not np.allclose(first.cam, flipped.cam)


def test_label_order_matches_training_folders(classifier):
    assert list(classifier.card["dataset_labels"].values()) == [
        "Potato___Early_blight", "Potato___Late_blight", "Potato___healthy",
    ]  # fmt: skip
    assert classifier.labels == ("early_blight", "late_blight", "healthy")


def test_tampered_model_is_rejected(tmp_path):
    changed = bytearray(MODEL_PATH.read_bytes())
    changed[-1] ^= 1
    target = tmp_path / "model.onnx"
    target.write_bytes(changed)
    with pytest.raises(ModelError, match="checksum"):
        LeafClassifier(target, CARD_PATH)


def test_invalid_model_output_is_detected(classifier):
    with pytest.raises(ModelError, match="invalid probability"):
        classifier.classify(np.full((1, 180, 180, 3), np.nan, dtype=np.float32), explain=False)


def test_website_shows_the_deployed_model_card():
    if not WEBSITE_CARD.exists():
        pytest.skip("frontend is not part of this checkout")
    assert json.loads(WEBSITE_CARD.read_text()) == json.loads(CARD_PATH.read_text())


def test_runtime_telemetry_is_switched_off_before_import():
    code = "import app.ml.classifier, os; print(os.environ['ORT_DISABLE_TELEMETRY'])"
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.stdout.strip() == "1"
    assert "telemetry" not in result.stderr.lower()
