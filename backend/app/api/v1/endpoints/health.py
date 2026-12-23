"""Served outside /api/v1, because the hosting platform calls these paths."""

from fastapi import APIRouter, Request

from app.core.errors import ApiError

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def ready(request: Request) -> dict[str, str]:
    """Ready means that predictions work. The database is deliberately not part of this check:
    probing it would keep Neon awake and use up its free compute hours."""
    service = getattr(request.app.state, "predictions", None)
    if service is None:
        raise ApiError(503, "model_not_loaded", "The model is still loading.")
    database = request.app.state.database
    return {
        "status": "ready",
        "model_version": service.classifier.version,
        "database": "configured" if database.configured else "not_configured",
    }
