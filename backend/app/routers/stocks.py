"""
Stocks router — GET /stocks/{symbol}
Returns current quote + historical OHLCV + technical indicators.
"""

from fastapi import APIRouter, HTTPException, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.services.data_service import (
    fetch_stock_data,
    get_current_quote,
    compute_technical_indicators,
    SUPPORTED_SYMBOLS,
)
from app.schemas.stock import StockDataResponse, StockMetadata, OHLCV
from app.utils.logger import setup_logger

logger = setup_logger(__name__)
router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.get("/", summary="List supported symbols")
async def list_symbols():
    """Return all supported stock symbols with display names."""
    return {
        "symbols": [
            {"symbol": sym, "name": name}
            for sym, name in SUPPORTED_SYMBOLS.items()
        ]
    }


@router.get("/{symbol}", response_model=StockDataResponse, summary="Get stock data")
@limiter.limit("30/minute")
async def get_stock_data(symbol: str, request: Request, period: str = "1y"):
    """
    Fetch historical OHLCV data + current quote + technical indicators.
    
    - **symbol**: Ticker symbol (e.g., AAPL, TSLA, ^NSEI)
    - **period**: Data period — 6mo, 1y, 2y, 5y (default: 1y)
    """
    symbol = symbol.upper()
    allowed_periods = {"1mo", "3mo", "6mo", "1y", "2y", "5y"}
    
    if period not in allowed_periods:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid period '{period}'. Allowed: {sorted(allowed_periods)}"
        )
    
    try:
        # Fetch raw OHLCV
        df = fetch_stock_data(symbol, period=period)
        
        # Compute technical indicators
        df_ind = compute_technical_indicators(df)
        
        # Current quote
        quote = get_current_quote(symbol)
        
        # Build response
        metadata = StockMetadata(**quote)
        
        # Convert DataFrame rows to OHLCV schema
        historical = [
            OHLCV(
                date=str(idx.date()),
                open=round(float(row["open"]), 4),
                high=round(float(row["high"]), 4),
                low=round(float(row["low"]), 4),
                close=round(float(row["close"]), 4),
                volume=float(row["volume"]),
            )
            for idx, row in df.tail(252).iterrows()  # Last ~1y of trading days
        ]
        
        # Return latest indicator values for dashboard display
        latest = df_ind.iloc[-1]
        technical_indicators = {
            "sma_20": round(float(latest.get("sma_20", 0)), 4),
            "sma_50": round(float(latest.get("sma_50", 0)), 4),
            "ema_20": round(float(latest.get("ema_20", 0)), 4),
            "rsi": round(float(latest.get("rsi", 0)), 2),
            "macd": round(float(latest.get("macd", 0)), 4),
            "macd_signal": round(float(latest.get("macd_signal", 0)), 4),
            "bb_upper": round(float(latest.get("bb_upper", 0)), 4),
            "bb_lower": round(float(latest.get("bb_lower", 0)), 4),
        }
        
        return StockDataResponse(
            symbol=symbol,
            metadata=metadata,
            historical=historical,
            technical_indicators=technical_indicators,
        )
    
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error for {symbol}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")
