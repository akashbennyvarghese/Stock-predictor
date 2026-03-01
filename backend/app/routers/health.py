"""Health check endpoint."""

import os
import time
from fastapi import APIRouter
from app.schemas.stock import HealthResponse
from app.utils.config import get_settings

router = APIRouter()
settings = get_settings()
_start_time = time.time()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Returns API health status and loaded models."""
    model_dir = settings.model_dir
    loaded_models = []
    if os.path.isdir(model_dir):
        loaded_models = [f for f in os.listdir(model_dir) if f.endswith((".keras", ".pkl"))]
    
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        environment=settings.app_env,
        uptime_seconds=round(time.time() - _start_time, 2),
        models_loaded=loaded_models,
    )
