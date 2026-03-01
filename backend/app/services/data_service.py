"""
Data Ingestion Service
Fetches OHLCV data and computes technical indicators.
Primary source: yfinance (no API key required)
Retry logic with exponential backoff for reliability.
"""

import time
import numpy as np
import pandas as pd
import yfinance as yf
from typing import Dict, Optional, Tuple
from functools import lru_cache

from app.utils.logger import setup_logger
from app.utils.config import get_settings

logger = setup_logger(__name__)
settings = get_settings()

# Supported symbols with display names
SUPPORTED_SYMBOLS = {
    "AAPL": "Apple Inc.",
    "TSLA": "Tesla, Inc.",
    "GOOGL": "Alphabet Inc.",
    "MSFT": "Microsoft Corp.",
    "AMZN": "Amazon.com Inc.",
    "NVDA": "NVIDIA Corp.",
    "META": "Meta Platforms Inc.",
    "NFLX": "Netflix Inc.",
    "SPY": "S&P 500 ETF",
    "QQQ": "Nasdaq 100 ETF",
    "^NSEI": "NIFTY 50 Index",
    "^BSESN": "BSE SENSEX",
    "BTC-USD": "Bitcoin USD",
    "ETH-USD": "Ethereum USD",
}


def fetch_stock_data(symbol: str, period: str = "2y", retries: int = 3) -> pd.DataFrame:
    """
    Fetch historical OHLCV data from Yahoo Finance with retry logic.
    
    Args:
        symbol: Stock ticker symbol (e.g., "AAPL")
        period: Data period string ("1y", "2y", "5y")
        retries: Number of retry attempts on failure
    
    Returns:
        DataFrame with OHLCV columns and DatetimeIndex
    
    Raises:
        ValueError: If symbol is invalid or data fetch fails
    """
    for attempt in range(retries):
        try:
            logger.info(f"Fetching data for {symbol} (attempt {attempt + 1}/{retries})")
            
            ticker = yf.Ticker(symbol)
            df = ticker.history(period=period, auto_adjust=True)
            
            if df.empty:
                raise ValueError(f"No data returned for symbol: {symbol}")
            
            # Standardize column names
            df.columns = [col.lower() for col in df.columns]
            df.index = pd.to_datetime(df.index)
            df = df[["open", "high", "low", "close", "volume"]].copy()
            
            # Drop rows with any NaN OHLCV values
            df.dropna(inplace=True)
            
            logger.info(f"✅ Fetched {len(df)} rows for {symbol}")
            return df
        
        except Exception as e:
            logger.warning(f"Attempt {attempt + 1} failed for {symbol}: {e}")
            if attempt < retries - 1:
                wait = 2 ** attempt  # Exponential backoff: 1s, 2s, 4s
                logger.info(f"Retrying in {wait}s...")
                time.sleep(wait)
            else:
                logger.error(f"All {retries} attempts failed for {symbol}")
                raise ValueError(f"Failed to fetch data for {symbol}: {e}")


def get_current_quote(symbol: str) -> Dict:
    """
    Fetch current/latest quote info for a symbol.
    
    Returns:
        Dict with current_price, change, change_pct, volume, market_cap, etc.
    """
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info
        
        # Fast price quote (last 2 days)
        hist = ticker.history(period="2d")
        
        if hist.empty:
            raise ValueError(f"No quote data for {symbol}")
        
        current_price = float(hist["Close"].iloc[-1])
        prev_close = float(hist["Close"].iloc[-2]) if len(hist) > 1 else current_price
        change = current_price - prev_close
        change_pct = (change / prev_close) * 100 if prev_close != 0 else 0.0
        
        return {
            "symbol": symbol,
            "company_name": info.get("longName", SUPPORTED_SYMBOLS.get(symbol, symbol)),
            "currency": info.get("currency", "USD"),
            "exchange": info.get("exchange", "N/A"),
            "current_price": round(current_price, 4),
            "prev_close": round(prev_close, 4),
            "change": round(change, 4),
            "change_pct": round(change_pct, 4),
            "volume": float(hist["Volume"].iloc[-1]),
            "market_cap": info.get("marketCap"),
        }
    except Exception as e:
        logger.error(f"Failed to fetch quote for {symbol}: {e}")
        raise ValueError(f"Could not retrieve quote for {symbol}: {e}")


def compute_technical_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add technical indicators as new columns to the DataFrame.
    
    Indicators:
        - SMA_20, SMA_50: Simple Moving Averages
        - EMA_20: Exponential Moving Average
        - RSI: Relative Strength Index (14-period)
        - MACD, MACD_Signal, MACD_Hist: Moving Average Convergence Divergence
        - Volume_SMA: 20-period volume moving average
        - BB_Upper, BB_Lower: Bollinger Bands
    
    Args:
        df: DataFrame with at least 'close' and 'volume' columns
    
    Returns:
        DataFrame with added indicator columns (NaN rows dropped)
    """
    df = df.copy()
    
    # ── Moving Averages ────────────────────────────────────────────────────
    df["sma_20"] = df["close"].rolling(window=20).mean()
    df["sma_50"] = df["close"].rolling(window=50).mean()
    df["ema_20"] = df["close"].ewm(span=20, adjust=False).mean()
    
    # ── RSI (14-period) ───────────────────────────────────────────────────
    delta = df["close"].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(window=14).mean()
    avg_loss = loss.rolling(window=14).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    df["rsi"] = 100 - (100 / (1 + rs))
    
    # ── MACD ──────────────────────────────────────────────────────────────
    ema_12 = df["close"].ewm(span=12, adjust=False).mean()
    ema_26 = df["close"].ewm(span=26, adjust=False).mean()
    df["macd"] = ema_12 - ema_26
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()
    df["macd_hist"] = df["macd"] - df["macd_signal"]
    
    # ── Bollinger Bands (20-period, ±2σ) ──────────────────────────────────
    sma20 = df["close"].rolling(window=20).mean()
    std20 = df["close"].rolling(window=20).std()
    df["bb_upper"] = sma20 + (2 * std20)
    df["bb_lower"] = sma20 - (2 * std20)
    df["bb_width"] = df["bb_upper"] - df["bb_lower"]
    
    # ── Volume Indicator ──────────────────────────────────────────────────
    df["volume_sma"] = df["volume"].rolling(window=20).mean()
    df["volume_ratio"] = df["volume"] / df["volume_sma"].replace(0, np.nan)
    
    # Drop rows where indicators couldn't be computed (first ~50 rows)
    df.dropna(inplace=True)
    
    return df


def prepare_features(df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray, list]:
    """
    Extract feature matrix X and target vector y for ML models.
    
    Features used:
        close, volume, sma_20, sma_50, ema_20, rsi, macd, macd_signal,
        macd_hist, bb_upper, bb_lower, bb_width, volume_ratio
    
    Target: next-day closing price (shifted by -1)
    
    Returns:
        X (np.ndarray), y (np.ndarray), feature_columns (list)
    """
    feature_cols = [
        "close", "volume", "sma_20", "sma_50", "ema_20",
        "rsi", "macd", "macd_signal", "macd_hist",
        "bb_upper", "bb_lower", "bb_width", "volume_ratio",
    ]
    
    # Target = next day's closing price
    df = df.copy()
    df["target"] = df["close"].shift(-1)
    df.dropna(inplace=True)
    
    X = df[feature_cols].values
    y = df["target"].values
    
    return X, y, feature_cols
