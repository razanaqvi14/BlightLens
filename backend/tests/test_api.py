import base64
import io
import struct
import zlib

import pytest
from PIL import Image

from app.ml.classifier import Classification, ModelError
from tests.conftest import ORIGIN, encode, leaf_like, post_image
from tests.test_model import FIXTURES


def test_health(client):
    assert client.get("/health/live").json() == {"status": "ok"}
    ready = client.get("/health/ready").json()
    assert ready["status"] == "ready"
    assert ready["database"] == "not_configured"


def test_root_address_points_to_website_and_documentation(client):
    body = client.get("/").json()
    assert body["website"] == ORIGIN
    for link in (body["documentation"], body["status"]):
        assert client.get(link).status_code == 200
    assert client.head("/").status_code == 200


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.stem)
def test_prediction_of_a_real_leaf(client, path):
    response = post_image(client, path.read_bytes(), "photo.jpg")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["predicted_class"] == path.stem.rsplit("_", 1)[0]
    values = [item["probability"] for item in body["probabilities"]]
    assert values == sorted(values, reverse=True)
    assert sum(values) == pytest.approx(1, abs=1e-3)
    assert body["confidence"] == values[0]
    assert body["uncertainty"]["is_uncertain"] == (values[0] < body["uncertainty"]["threshold"])
    assert body["image"] == {"width": 256, "height": 256, "format": "JPEG", "analysed_size": 180}
    assert body["timing"]["inference_ms"] > 0
    heatmap = base64.b64decode(body["heatmap"].removeprefix("data:image/png;base64,"))
    with Image.open(io.BytesIO(heatmap)) as overlay:
        assert (overlay.format, overlay.mode, overlay.size) == ("PNG", "RGBA", (256, 256))


def test_heatmap_is_optional(client):
    assert post_image(client, encode(leaf_like()), explain="false").json()["heatmap"] is None


@pytest.mark.parametrize("kind", ["JPEG", "PNG", "WEBP"])
def test_supported_formats(client, kind):
    response = post_image(client, encode(leaf_like(), kind))
    assert response.status_code == 200
    assert response.json()["image"]["format"] == kind


def test_low_confidence_is_reported_as_uncertain(client, monkeypatch):
    import numpy as np

    classifier = client.app.state.predictions.classifier
    unsure = Classification(np.array([0.4, 0.35, 0.25]), None)
    monkeypatch.setattr(type(classifier), "classify", lambda *_args, **_kwargs: unsure)
    body = post_image(client, encode(leaf_like())).json()
    assert body["uncertainty"]["is_uncertain"] is True
    assert "not confident enough" in body["uncertainty"]["message"]


def test_photo_without_leaf_colours_gets_a_warning(client):
    body = post_image(client, encode(Image.new("RGB", (256, 256), (90, 90, 200)))).json()
    assert "no_leaf_detected" in {warning["code"] for warning in body["warnings"]}


def png_header(width: int, height: int) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    header = chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    pixels = chunk(b"IDAT", zlib.compress(b"\0" * 1000))
    return b"\x89PNG\r\n\x1a\n" + header + pixels + chunk(b"IEND", b"")


@pytest.mark.parametrize(
    ("data", "status", "code"),
    [
        (b"", 400, "empty_file"),
        (b"just text, renamed to .jpg", 415, "unsupported_format"),
        (b"<svg xmlns='http://www.w3.org/2000/svg'/>", 415, "unsupported_format"),
        (encode(leaf_like(), "GIF"), 415, "unsupported_format"),
        (encode(leaf_like(), "BMP"), 415, "unsupported_format"),
        (b"\xff\xd8\xff" + b"\0" * 500, 400, "corrupted_image"),
        (encode(leaf_like(), "PNG")[:3000], 400, "corrupted_image"),
        (encode(leaf_like(), "JPEG")[:2000], 400, "corrupted_image"),
        (encode(leaf_like(), "WEBP")[:200], 400, "corrupted_image"),
        (encode(leaf_like(16, 16)), 422, "image_too_small"),
        (encode(leaf_like(1000, 64)), 422, "unusual_shape"),
        (png_header(6000, 6000), 413, "too_many_pixels"),
        (png_header(60000, 60000), 413, "too_many_pixels"),
    ],
    ids=["empty", "text", "svg", "gif", "bmp", "fake-jpeg", "cut-png", "cut-jpeg", "cut-webp",
         "tiny", "sliver", "36mp", "bomb"],
)  # fmt: skip
def test_bad_uploads(client, data, status, code):
    response = post_image(client, data)
    assert (response.status_code, response.json()["error"]["code"]) == (status, code)
    assert response.json()["success"] is False


def test_missing_image_field(client):
    response = client.post("/api/v1/predict", data={"explain": "true"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"


def test_oversized_upload_with_declared_length(client):
    response = post_image(client, b"\xff\xd8\xff" + b"\0" * (9 * 1024 * 1024))
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "payload_too_large"


def test_oversized_upload_without_declared_length(client):
    def stream():
        yield b'--x\r\nContent-Disposition: form-data; name="image"; filename="a.jpg"\r\n\r\n'
        for _ in range(10):
            yield b"\0" * 1024 * 1024

    headers = {"Content-Type": "multipart/form-data; boundary=x"}
    response = client.post("/api/v1/predict", content=stream(), headers=headers)
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "payload_too_large"


def test_other_endpoints_accept_only_small_bodies(client):
    response = client.post("/api/v1/feedback", content=b"{" + b" " * 20_000)
    assert response.status_code == 413


def test_model_failure_does_not_leak_details(client, monkeypatch):
    def fail(*_args, **_kwargs):
        raise ModelError("secret path C:/models")

    monkeypatch.setattr(type(client.app.state.predictions.classifier), "classify", fail)
    response = post_image(client, encode(leaf_like()))
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "secret" not in response.text


def test_queue_limit_returns_busy(client_for):
    client = client_for(max_waiting_predictions=1)
    service = client.app.state.predictions
    assert service._queue.acquire(blocking=False)
    try:
        response = post_image(client, encode(leaf_like()))
    finally:
        service._queue.release()
    assert response.status_code == 503
    assert response.headers["retry-after"] == "5"
    assert post_image(client, encode(leaf_like())).status_code == 200


def test_rate_limit(client_for):
    client = client_for(predict_rate_per_minute=2)
    data = encode(leaf_like())
    assert [post_image(client, data).status_code for _ in range(3)] == [200, 200, 429]


def test_forwarded_headers_are_ignored_unless_configured(client_for):
    client = client_for(predict_rate_per_minute=1)
    files = {"image": ("a.png", encode(leaf_like()), "image/png")}
    codes = [
        client.post("/api/v1/predict", files=files, headers={"X-Forwarded-For": ip}).status_code
        for ip in ("1.1.1.1", "2.2.2.2")
    ]
    assert codes == [200, 429]


def test_configured_client_ip_header_separates_clients(client_for):
    client = client_for(write_rate_per_minute=1, client_ip_header="CF-Connecting-IP")
    codes = [
        client.post("/api/v1/feedback", json={}, headers={"CF-Connecting-IP": ip}).status_code
        for ip in ("1.1.1.1", "2.2.2.2", "2.2.2.2")
    ]
    assert codes == [422, 422, 429]


def test_cors_allows_only_the_configured_origin(client):
    allowed = client.get("/health/live", headers={"Origin": ORIGIN})
    assert allowed.headers["access-control-allow-origin"] == ORIGIN
    denied = client.get("/health/live", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in denied.headers


def test_errors_keep_cors_and_security_headers(client):
    response = client.post(
        "/api/v1/predict", files={"image": ("a", b"no", "x/y")}, headers={"Origin": ORIGIN}
    )
    assert response.status_code == 415
    assert response.headers["access-control-allow-origin"] == ORIGIN
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["content-security-policy"].startswith("default-src 'none'")


def test_model_info_is_the_model_card(client):
    model = client.get("/api/v1/model-info").json()["model"]
    assert model["version"] == client.app.state.predictions.classifier.version
    assert 0 < model["metrics"]["accuracy"] <= 1


def test_unknown_route_uses_the_error_format(client):
    response = client.get("/nope")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_admin_requires_the_key(client, client_for):
    url = "/api/v1/admin/analytics"
    assert client.get(url).status_code == 401
    assert client.get(url, headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert client_for(admin_api_key=None).get(url).status_code == 404


def test_feedback_without_database_is_a_clean_503(client):
    body = {"prediction_id": "0" * 32, "rating": "correct", "consent": True}
    response = client.post("/api/v1/feedback", json=body)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "database_unavailable"
