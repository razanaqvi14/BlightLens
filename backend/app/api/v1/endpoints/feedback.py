from fastapi import APIRouter, Depends, Request

from app.core.security import limit_writes
from app.schemas.feedback import FeedbackRequest, FeedbackResponse

router = APIRouter(tags=["feedback"])


@router.post("/feedback", status_code=201, dependencies=[Depends(limit_writes)])
def submit_feedback(request: Request, body: FeedbackRequest) -> FeedbackResponse:
    """Store optional, consented feedback about one prediction."""
    return FeedbackResponse(feedback_id=request.app.state.analytics.save_feedback(body))
