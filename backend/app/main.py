"""Application factory: `uvicorn app.main:app`."""

import logging
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.formparsers import MultiPartParser

from app.api.v1.endpoints import health
from app.api.v1.router import router
from app.core.config import Settings, get_settings
from app.core.errors import install_error_handlers
from app.core.logging import configure_logging
from app.core.security import RateLimiter, RequestGuardMiddleware
from app.db.session import Database
from app.ml.classifier import LeafClassifier
from app.services.analytics_service import AnalyticsService
from app.services.prediction_service import PredictionService

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    # Uploads stay in memory: never let the form parser spill them to a temporary file.
    MultiPartParser.spool_max_size = settings.max_upload_bytes + 1024 * 1024

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        started = time.perf_counter()
        classifier = LeafClassifier(threads=settings.inference_threads)
        app.state.predictions = PredictionService(
            classifier, settings.max_image_megapixels, settings.max_waiting_predictions
        )
        logger.info(
            "model loaded",
            extra={
                "model_version": classifier.version,
                "load_ms": round((time.perf_counter() - started) * 1000),
                "database_configured": app.state.database.configured,
            },
        )
        yield
        app.state.database.close()

    app = FastAPI(
        title="BlightLens API",
        version="1.0.0",
        description="Classifies potato leaf photos as early blight, late blight or healthy.",
        lifespan=lifespan,
        redoc_url=None,
    )
    app.state.settings = settings
    app.state.database = Database(settings.sqlalchemy_url)
    app.state.analytics = AnalyticsService(app.state.database, settings.data_retention_days)
    app.state.predict_limiter = RateLimiter(settings.predict_rate_per_minute)
    app.state.global_limiter = RateLimiter(settings.predict_rate_global_per_minute)
    app.state.write_limiter = RateLimiter(settings.write_rate_per_minute)

    install_error_handlers(app)

    @app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
    def welcome() -> dict[str, str | None]:
        return {
            "name": app.title,
            "message": "This is the API behind the BlightLens website. It is up and running.",
            "website": next(iter(settings.allowed_origins), None),
            "documentation": "/docs",
            "status": "/health/ready",
        }

    app.include_router(health.router)
    app.include_router(router)
    app.add_middleware(RequestGuardMiddleware, settings=settings)
    # Added last, so it is outermost and error responses carry CORS headers too.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
        expose_headers=["Retry-After", "X-Request-ID"],
        max_age=3600,
    )
    return app


app = create_app()
