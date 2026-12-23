"""Runs against real PostgreSQL, with the schema created by the Alembic migrations."""

import uuid
from datetime import UTC, datetime, timedelta
from threading import Event, Thread, Timer, current_thread

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings
from app.db.models import Feedback, Prediction
from app.schemas.prediction import PredictionResponse
from tests.conftest import ADMIN_KEY, encode, leaf_like, make_settings, post_image

pytestmark = pytest.mark.database


@pytest.fixture
def api(client_for, database_url):
    client = client_for(database_url=database_url)
    client.app.state.database.run(lambda s: s.execute(text("TRUNCATE predictions CASCADE")))
    return client


def count(client, model) -> int:
    query = select(func.count()).select_from(model)
    return client.app.state.database.run(lambda s: s.scalar(query))


def add_prediction(client, **overrides) -> uuid.UUID:
    key = uuid.uuid4()
    values = {
        "id": key,
        "predicted_class": "healthy",
        "confidence": 0.9,
        "probabilities": {"healthy": 0.9},
        "uncertain": False,
        "model_version": "t",
        "inference_ms": 10.0,
        "image_width": 256,
        "image_height": 256,
        "image_format": "JPEG",
    } | overrides
    client.app.state.database.run(lambda s: s.add(Prediction(**values)))
    return key


def test_prediction_metadata_is_saved(api):
    body = post_image(api, encode(leaf_like())).json()
    key = uuid.UUID(body["prediction_id"])
    row = api.app.state.database.run(lambda s: s.get(Prediction, key))
    assert row.predicted_class == body["predicted_class"]
    assert row.confidence == pytest.approx(body["confidence"])
    assert set(row.probabilities) == {"early_blight", "late_blight", "healthy"}


def test_feedback_round_trip_and_duplicates(api):
    key = post_image(api, encode(leaf_like())).json()["prediction_id"]
    body = {
        "prediction_id": key,
        "rating": "incorrect",
        "reported_class": "healthy",
        "comment": "  Robert'); DROP TABLE feedback;--\x00 ",
        "consent": True,
    }
    assert api.post("/api/v1/feedback", json=body).status_code == 201
    stored = api.app.state.database.run(lambda s: s.scalars(select(Feedback)).one())
    assert stored.comment == "Robert'); DROP TABLE feedback;--"
    duplicate = api.post("/api/v1/feedback", json=body)
    assert (duplicate.status_code, duplicate.json()["error"]["code"]) == (409, "feedback_exists")


def test_feedback_needs_consent_and_a_known_prediction(api):
    body = {"prediction_id": str(uuid.uuid4()), "rating": "correct", "consent": True}
    assert api.post("/api/v1/feedback", json=body).status_code == 404
    assert api.post("/api/v1/feedback", json=body | {"consent": False}).status_code == 422
    assert api.post("/api/v1/feedback", json=body | {"rating": "great"}).status_code == 422
    assert api.post("/api/v1/feedback", json=body | {"comment": "x" * 501}).status_code == 422


def test_quick_feedback_waits_until_the_prediction_is_saved(api, monkeypatch):
    analytics, run = api.app.state.analytics, api.app.state.database.run
    release = Event()

    def slow_run(work, **options):
        if current_thread() is saving:
            release.wait(5)
        return run(work, **options)

    result = PredictionResponse.model_validate(post_image(api, encode(leaf_like())).json())
    result = result.model_copy(update={"prediction_id": uuid.uuid4()})
    monkeypatch.setattr(analytics.database, "run", slow_run)
    analytics.announce(result.prediction_id)
    saving = Thread(target=analytics.record_prediction, args=(result,))
    saving.start()
    Timer(0.3, release.set).start()
    body = {"prediction_id": str(result.prediction_id), "rating": "correct", "consent": True}
    assert api.post("/api/v1/feedback", json=body).status_code == 201
    saving.join()
    assert analytics._pending == {}


def test_constraints_reject_bad_rows(api):
    with pytest.raises(IntegrityError):
        add_prediction(api, predicted_class="tomato")
    with pytest.raises(IntegrityError):
        add_prediction(api, confidence=1.5)


def test_retention_purge_removes_old_rows_with_their_feedback(api):
    old = add_prediction(api, created_at=datetime.now(UTC) - timedelta(days=200))
    add_prediction(api)
    feedback = {"prediction_id": str(old), "rating": "correct", "consent": True}
    assert api.post("/api/v1/feedback", json=feedback).status_code == 201
    api.app.state.analytics._last_purge = None
    assert api.app.state.analytics.purge_if_due() == 1
    assert (count(api, Prediction), count(api, Feedback)) == (1, 0)
    assert api.app.state.analytics.purge_if_due() == 0


def test_admin_analytics(api):
    first = add_prediction(api, inference_ms=10.0)
    add_prediction(api, predicted_class="late_blight", uncertain=True, inference_ms=30.0)
    add_prediction(api, created_at=datetime.now(UTC) - timedelta(days=60))
    feedback = {"prediction_id": str(first), "rating": "correct", "consent": True}
    api.post("/api/v1/feedback", json=feedback)
    headers = {"Authorization": f"Bearer {ADMIN_KEY}"}
    body = api.get("/api/v1/admin/analytics?days=30", headers=headers).json()
    assert body["total_predictions"] == 2
    assert body["uncertain_predictions"] == 1
    assert body["predictions_by_class"] == {"healthy": 1, "late_blight": 1}
    assert body["models"] == [{"version": "t", "predictions": 2, "median_ms": 20, "p95_ms": 29}]
    assert body["feedback"] == {"total": 1, "by_rating": {"correct": 1}}
    assert sum(day["predictions"] for day in body["daily"]) == 2


def test_predictions_survive_a_database_outage(client_for, monkeypatch):
    monkeypatch.setattr("app.db.session.time.sleep", lambda _: None)
    client = client_for(database_url="postgresql://u:p@127.0.0.1:1/test")
    assert post_image(client, encode(leaf_like())).status_code == 200
    assert client.get("/health/ready").status_code == 200
    body = {"prediction_id": str(uuid.uuid4()), "rating": "correct", "consent": True}
    response = client.post("/api/v1/feedback", json=body)
    assert response.status_code == 503
    assert "127.0.0.1" not in response.text


def test_connection_is_recovered_after_the_server_drops_it(api):
    database = api.app.state.database
    admin = Settings(_env_file=None, database_url=database.engine.url.render_as_string(False))
    assert admin.sqlalchemy_url.startswith("postgresql+psycopg://")
    database.is_reachable()
    from app.db.session import Database

    other = Database(admin.sqlalchemy_url)
    kill = "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE pid <> pg_backend_pid()"
    other.run(lambda s: s.execute(text(f"{kill} AND datname = current_database()")))
    other.close()
    assert count(api, Prediction) == 0


def test_production_settings_are_strict():
    with pytest.raises(ValueError, match="explicit origins"):
        make_settings(environment="production", cors_origins="*")
    with pytest.raises(ValueError, match="24 characters"):
        make_settings(environment="production", admin_api_key="short")
    with pytest.raises(ValueError, match="PostgreSQL URL"):
        _ = make_settings(database_url="sqlite:///x.db").sqlalchemy_url
