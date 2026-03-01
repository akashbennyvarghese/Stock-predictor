"""
RandomForest Regressor — Baseline Model
Uses engineered features (SMA, EMA, RSI, MACD, Volume) for next-day price prediction.
Provides interpretable baseline to compare against LSTM.
"""

import os
import time
import numpy as np
import pandas as pd
import joblib
from typing import Dict
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from app.utils.logger import setup_logger
from app.utils.config import get_settings
from app.services.data_service import compute_technical_indicators, prepare_features

logger = setup_logger(__name__)
settings = get_settings()


class RandomForestPredictor:
    """
    RandomForest baseline model for next-day stock price prediction.
    Uses full feature set including technical indicators.
    """
    
    def __init__(self, symbol: str):
        self.symbol = symbol
        self.model: RandomForestRegressor = None
        self.scaler_X = MinMaxScaler()
        self.scaler_y = MinMaxScaler()
        self.feature_cols = []
        self.is_trained = False
        self._model_path = self._get_model_path()
    
    def _get_model_path(self) -> str:
        os.makedirs(settings.model_dir, exist_ok=True)
        return os.path.join(settings.model_dir, f"rf_{self.symbol}.pkl")
    
    def train(self, df: pd.DataFrame) -> Dict:
        """
        Train RandomForest on technical indicator features.
        
        Args:
            df: Raw OHLCV DataFrame
        
        Returns:
            Dict with performance metrics
        """
        logger.info(f"Training RandomForest for {self.symbol}")
        start = time.time()
        
        # Add technical indicators
        df_feat = compute_technical_indicators(df)
        X, y, self.feature_cols = prepare_features(df_feat)
        
        if len(X) < 100:
            raise ValueError(f"Insufficient data for {self.symbol}: need ≥100 rows, got {len(X)}")
        
        # ── Train/Test Split ──────────────────────────────────────────────
        split = int(len(X) * settings.train_split_ratio)
        X_train, X_test = X[:split], X[split:]
        y_train, y_test = y[:split], y[split:]
        
        # ── Scale features ────────────────────────────────────────────────
        X_train_s = self.scaler_X.fit_transform(X_train)
        X_test_s = self.scaler_X.transform(X_test)
        
        y_train_s = self.scaler_y.fit_transform(y_train.reshape(-1, 1)).flatten()
        
        # ── Fit RandomForest ──────────────────────────────────────────────
        self.model = RandomForestRegressor(
            n_estimators=200,
            max_depth=None,
            min_samples_split=5,
            min_samples_leaf=2,
            max_features="sqrt",
            random_state=42,
            n_jobs=-1,          # Use all CPU cores
        )
        self.model.fit(X_train_s, y_train_s)
        
        # ── Evaluate ──────────────────────────────────────────────────────
        y_pred_s = self.model.predict(X_test_s)
        y_pred = self.scaler_y.inverse_transform(y_pred_s.reshape(-1, 1)).flatten()
        
        metrics = self._compute_metrics(y_test, y_pred)
        
        # ── Persist ───────────────────────────────────────────────────────
        joblib.dump(
            {
                "model": self.model,
                "scaler_X": self.scaler_X,
                "scaler_y": self.scaler_y,
                "feature_cols": self.feature_cols,
            },
            self._model_path,
        )
        self.is_trained = True
        duration = time.time() - start
        
        logger.info(
            f"✅ RF {self.symbol} trained in {duration:.1f}s | "
            f"RMSE={metrics['rmse']:.4f} R²={metrics['r2']:.4f}"
        )
        return {**metrics, "duration_seconds": duration}
    
    def load(self) -> bool:
        """Load pre-trained model from disk."""
        if not os.path.exists(self._model_path):
            logger.warning(f"No RF model found for {self.symbol}")
            return False
        try:
            data = joblib.load(self._model_path)
            self.model = data["model"]
            self.scaler_X = data["scaler_X"]
            self.scaler_y = data["scaler_y"]
            self.feature_cols = data["feature_cols"]
            self.is_trained = True
            logger.info(f"Loaded RF model for {self.symbol}")
            return True
        except Exception as e:
            logger.error(f"Failed to load RF model for {self.symbol}: {e}")
            return False
    
    def predict_next(self, df) -> float:
        """
        Predict next-day close using the most recent row of features.
        
        Args:
            df: DataFrame with technical indicators computed
        
        Returns:
            Predicted closing price
        """
        if not self.is_trained:
            raise RuntimeError(f"RF model for {self.symbol} is not trained")
        
        df_feat = compute_technical_indicators(df)
        X, _, _ = prepare_features(df_feat)
        
        if len(X) == 0:
            raise ValueError("Insufficient data for RF prediction")
        
        # Use last row (most recent features)
        X_last = X[[-1]]
        X_scaled = self.scaler_X.transform(X_last)
        pred_s = self.model.predict(X_scaled)
        predicted = self.scaler_y.inverse_transform(pred_s.reshape(-1, 1))[0][0]
        
        return float(predicted)
    
    @staticmethod
    def _compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict:
        mae = float(mean_absolute_error(y_true, y_pred))
        rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
        r2 = float(r2_score(y_true, y_pred))
        mask = y_true != 0
        mape = float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100) if mask.any() else None
        return {"mae": mae, "rmse": rmse, "r2": r2, "mape": mape}