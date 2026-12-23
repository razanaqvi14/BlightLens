from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.core.security import require_admin
from app.schemas.analytics import AnalyticsResponse

router = APIRouter(tags=["admin"], dependencies=[Depends(require_admin)])


@router.get("/admin/analytics")
def analytics(
    request: Request, days: Annotated[int, Query(ge=1, le=365)] = 30
) -> AnalyticsResponse:
    """Aggregates only. Individual predictions and comments are never returned."""
    return request.app.state.analytics.summary(days)
