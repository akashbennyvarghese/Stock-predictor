"""
Stock Market Prediction API - Main Application Entry Point
Production-ready FastAPI application with WebSocket support
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from app.routers import stocks, predict, health, websocket
from app.utils.logger import setup_logger

# Configure structured logging
logger = setup_logger(__name__)

# Rate limiter instance (shared across routers)
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle: startup and shutdown events."""
    logger.info("🚀 Stock Predictor API starting up...")
    # Pre-warm model cache or DB connections here if needed
    yield
    logger.info("🛑 Stock Predictor API shutting down...")


def create_app() -> FastAPI:
    """Factory function to create and configure the FastAPI application."""
    
    app = FastAPI(
        title="Stock Market Prediction API",
        description=(
            "Production-ready API for live stock price prediction using LSTM and RandomForest models. "
            "⚠️ DISCLAIMER: Predictions are for educational purposes only. "
            "Not financial advice. Past performance does not guarantee future results."
        ),
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # ─── Middleware ──────────────────────────────────────────────────────────
    
    # CORS: restrict origins in production via env var
    allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5173").split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Gzip compression for large responses
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    # Rate limiting
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # ─── Routers ─────────────────────────────────────────────────────────────
    app.include_router(health.router, tags=["Health"])
    app.include_router(stocks.router, prefix="/stocks", tags=["Stocks"])
    app.include_router(predict.router, prefix="/predict", tags=["Prediction"])
    app.include_router(websocket.router, tags=["WebSocket"])

    return app


app = create_app()
