"""
Prediction Service — Orchestrates LSTM + RandomForest Models
Handles model loading, ensemble prediction, and caching.
"""

import os
import numpy as np
from typing import Dict, Optional
from datetime import datetime, timedelta

from app.models.lstm_model import LSTMPredictor
from app.models.rf_model import RandomForestPredictor
from app.services.data_service import fetch_stock_data, compute_technical_indicators, prepare_features
from app.schemas.stock import PredictionResponse, ModelMetrics, RetrainResponse
from app.utils.logger import setup_logger
from app.utils.config import get_settings

logger = setup_logger(__name__)
settings = get_settings()

# In-memory model cache: symbol → {lstm: LSTMPredictor, rf: RandomForestPredictor}
_model_cache: Dict[str, Dict] = {}


def _get_next_trading_day() -> str:
    """Return the next weekday date (skipping weekends)."""
    d = datetime.utcnow().date() + timedelta(days=1)
    while d.weekday() >= 5:  # 5=Saturday, 6=Sunday
        d += timedelta(days=1)
    return d.isoformat()


def _confidence_from_r2(r2: float) -> float:
    """
    Map R² to a 0–1 confidence score.
    Clamp to [0, 0.95] to avoid overconfidence.
    """
    return float(max(0.0, min(0.95, r2)))


def _get_or_load_models(symbol: str) -> Dict:
    """
    Return cached models for symbol, or load from disk if available.
    Returns dict with 'lstm' and 'rf' keys.
    """
    if symbol in _model_cache:
        return _model_cache[symbol]
    
    lstm = LSTMPredictor(symbol)
    rf = RandomForestPredictor(symbol)
    
    lstm.load()
    rf.load()
    
    models = {"lstm": lstm, "rf": rf}
    _model_cache[symbol] = models
    return models


async def get_prediction(symbol: str) -> PredictionResponse:
    """
    Generate ensemble prediction for a stock symbol.
    
    Flow:
        1. Fetch 2y historical data
        2. Load or train LSTM + RF models
        3. Get predictions from both models
        4. Ensemble as weighted average (LSTM 60%, RF 40%)
        5. Return structured PredictionResponse
    
    Args:
        symbol: Stock ticker (e.g., "AAPL")
    
    Returns:
        PredictionResponse with both model predictions and metrics
    
    Raises:
        ValueError: If symbol invalid or model prediction fails
    """
    logger.info(f"Generating prediction for {symbol}")
    
    # ── Fetch data ─────────────────────────────────────────────────────────
    df = fetch_stock_data(symbol, period="2y")
    current_price = float(df["close"].iloc[-1])
    
    # ── Load models ────────────────────────────────────────────────────────
    models = _get_or_load_models(symbol)
    lstm: LSTMPredictor = models["lstm"]
    rf: RandomForestPredictor = models["rf"]
    
    # ── Auto-train if no saved model exists ───────────────────────────────
    lstm_metrics_dict = {"mae": 0.0, "rmse": 0.0, "r2": 0.0, "mape": None}
    rf_metrics_dict = {"mae": 0.0, "rmse": 0.0, "r2": 0.0, "mape": None}
    
    if not lstm.is_trained:
        logger.info(f"No LSTM model for {symbol}, training now...")
        lstm_metrics_dict = lstm.train(df)
    
    if not rf.is_trained:
        logger.info(f"No RF model for {symbol}, training now...")
        rf_metrics_dict = rf.train(df)
    
    # ── Generate predictions ───────────────────────────────────────────────
    lstm_pred = lstm.predict_next(df)
    rf_pred = rf.predict_next(df)
    
    # Weighted ensemble: LSTM stronger for temporal patterns
    ensemble_pred = (0.60 * lstm_pred) + (0.40 * rf_pred)
    
    price_change = ensemble_pred - current_price
    price_change_pct = (price_change / current_price) * 100 if current_price != 0 else 0.0
    
    if price_change_pct > 0.5:
        direction = "UP"
    elif price_change_pct < -0.5:
        direction = "DOWN"
    else:
        direction = "NEUTRAL"
    
    # Confidence based on LSTM R²
    confidence = _confidence_from_r2(lstm_metrics_dict.get("r2", 0.5))
    
    return PredictionResponse(
        symbol=symbol,
        current_price=round(current_price, 4),
        predicted_price=round(ensemble_pred, 4),
        price_change=round(price_change, 4),
        price_change_pct=round(price_change_pct, 4),
        confidence_score=round(confidence, 4),
        direction=direction,
        lstm_metrics=ModelMetrics(**{k: v for k, v in lstm_metrics_dict.items() if k in ModelMetrics.model_fields}),
        rf_metrics=ModelMetrics(**{k: v for k, v in rf_metrics_dict.items() if k in ModelMetrics.model_fields}),
        lstm_predicted=round(lstm_pred, 4),
        rf_predicted=round(rf_pred, 4),
        ensemble_predicted=round(ensemble_pred, 4),
        prediction_date=_get_next_trading_day(),
    )


async def retrain_models(symbol: str, epochs: Optional[int] = None, force: bool = False) -> RetrainResponse:
    """
    Retrain both LSTM and RF models for a symbol.
    
    Args:
        symbol: Stock ticker
        epochs: Optional LSTM epoch override
        force: If True, retrain even if models already exist
    
    Returns:
        RetrainResponse with updated metrics
    """
    import time
    start = time.time()
    
    logger.info(f"Retraining models for {symbol} (force={force})")
    
    # Clear cache so fresh models are created
    _model_cache.pop(symbol, None)
    
    df = fetch_stock_data(symbol, period="3y")
    
    lstm = LSTMPredictor(symbol)
    rf = RandomForestPredictor(symbol)
    
    try:
        lstm_metrics = lstm.train(df, epochs=epochs)
        rf_metrics = rf.train(df)
        
        # Update cache
        _model_cache[symbol] = {"lstm": lstm, "rf": rf}
        
        duration = time.time() - start
        
        from app.schemas.stock import ModelMetrics
        return RetrainResponse(
            symbol=symbol,
            status="success",
            message=f"Models retrained successfully for {symbol}",
            lstm_metrics=ModelMetrics(**{k: v for k, v in lstm_metrics.items() if k in ModelMetrics.model_fields}),
            rf_metrics=ModelMetrics(**{k: v for k, v in rf_metrics.items() if k in ModelMetrics.model_fields}),
            training_duration_seconds=round(duration, 2),
            model_path=lstm._model_path,
        )
    
    except Exception as e:
        logger.error(f"Retraining failed for {symbol}: {e}")
        return RetrainResponse(
            symbol=symbol,
            status="failed",
            message=f"Retraining failed: {str(e)}",
        )
