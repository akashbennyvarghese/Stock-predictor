"""
Predict router — GET /predict/{symbol} and POST /retrain/{symbol}
"""

from fastapi import APIRouter, HTTPException, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.services.prediction_service import get_prediction, retrain_models
from app.schemas.stock import PredictionResponse, RetrainRequest, RetrainResponse
from app.utils.logger import setup_logger

logger = setup_logger(__name__)
router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.get("/{symbol}", response_model=PredictionResponse, summary="Predict next-day price")
@limiter.limit("10/minute")
async def predict_stock(symbol: str, request: Request):
    """
    Generate LSTM + RandomForest ensemble prediction for next trading day.
    
    - **symbol**: Stock ticker (e.g., AAPL, TSLA)
    
    Models are auto-trained on first request if no saved model exists.
    Subsequent requests use cached models for fast inference.
    
    ⚠️ **Disclaimer**: For educational purposes only. Not financial advice.
    """
    symbol = symbol.upper()
    logger.info(f"Prediction request for {symbol}")
    
    try:
        result = await get_prediction(symbol)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"Prediction error for {symbol}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@router.post("/retrain/{symbol}", response_model=RetrainResponse, summary="Retrain models")
@limiter.limit("2/minute")
async def retrain(symbol: str, request: Request, body: RetrainRequest = None):
    """
    Trigger full model retraining for a symbol.
    
    This fetches fresh data and retrains both LSTM and RandomForest.
    Training takes 2–10 minutes depending on epochs and hardware.
    
    - **symbol**: Stock ticker
    - **epochs**: Override LSTM training epochs (5–200)
    - **force**: Retrain even if model already exists
    """
    symbol = symbol.upper()
    body = body or RetrainRequest()
    
    logger.info(f"Retrain request for {symbol} (epochs={body.epochs}, force={body.force})")
    
    try:
        result = await retrain_models(symbol, epochs=body.epochs, force=body.force)
        return result
    except Exception as e:
        logger.error(f"Retrain error for {symbol}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
