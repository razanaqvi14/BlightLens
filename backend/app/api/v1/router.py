from fastapi import APIRouter

from app.api.v1.endpoints import admin, feedback, model, predictions

router = APIRouter(prefix="/api/v1")
router.include_router(predictions.router)
router.include_router(model.router)
router.include_router(feedback.router)
router.include_router(admin.router)
