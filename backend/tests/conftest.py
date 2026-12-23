"""Fixtures. API tests run the real application and the real ONNX model."""

import io
import os
from collections.abc import Callable, Iterator

import numpy as np
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from PIL import Image

from app.core.config import Settings
from app.main import create_app

ADMIN_KEY = "test-admin-key-0123456789"
ORIGIN = "https://blightlens.example"


def make_settings(**overrides) -> Settings:
    values = {
        "environment": "test",
        "database_url": None,
        "cors_origins": ORIGIN,
        "admin_api_key": ADMIN_KEY,
        "predict_rate_per_minute": 1000,
        "predict_rate_global_per_minute": 1000,
        "write_rate_per_minute": 1000,
    }
    return Settings(_env_file=None, **(values | overrides))


@pytest.fixture
def client_for() -> Iterator[Callable[..., TestClient]]:
    opened = []

    def build(**overrides) -> TestClient:
        client = TestClient(create_app(make_settings(**overrides)), raise_server_exceptions=False)
        client.__enter__()
        opened.append(client)
        return client

    yield build
    for client in opened:
        client.__exit__(None, None, None)


@pytest.fixture(scope="session")
def client() -> Iterator[TestClient]:
    with TestClient(create_app(make_settings()), raise_server_exceptions=False) as shared:
        yield shared


@pytest.fixture(scope="session")
def database_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set")
    if "test" not in url.rsplit("/", 1)[-1]:
        pytest.fail("refusing to run: the TEST_DATABASE_URL database name must contain 'test'")
    os.environ["DATABASE_URL_DIRECT"] = url
    config = Config(os.path.join(os.path.dirname(__file__), "..", "alembic.ini"))
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    command.check(config)
    return url


def encode(image: Image.Image, kind: str = "PNG", **options) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format=kind, **options)
    return buffer.getvalue()


def leaf_like(width: int = 256, height: int = 256, seed: int = 0) -> Image.Image:
    """Green noise: decodable and leaf-coloured. Never used to judge predictions."""
    noise = np.random.default_rng(seed).integers(0, 60, (height, width, 3))
    return Image.fromarray((noise + np.array([70, 130, 50])).astype(np.uint8))


def post_image(client: TestClient, data: bytes, name: str = "leaf.png", **form):
    return client.post("/api/v1/predict", files={"image": (name, data, "image/png")}, data=form)
