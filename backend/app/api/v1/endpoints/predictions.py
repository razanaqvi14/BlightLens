from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Request, UploadFile
from fastapi.concurrency import run_in_threadpool

from app.core.security import limit_predictions
from app.schemas.prediction import PredictionResponse

router = APIRouter(tags=["predictions"])


@router.post("/predict", dependencies=[Depends(limit_predictions)])
async def predict(
    request: Request,
    background: BackgroundTasks,
    image: Annotated[UploadFile, File(description="JPEG, PNG or WebP photo of one potato leaf")],
    explain: Annotated[bool, Form(description="Include the Grad-CAM heatmap")] = True,
) -> PredictionResponse:
    """Classify a leaf photo. The image is processed in memory and is not stored."""
    data = await image.read()
    result = await run_in_threadpool(request.app.state.predictions.predict, data, explain)
    request.app.state.analytics.announce(result.prediction_id)
    background.add_task(request.app.state.analytics.record_prediction, result)
    return result
