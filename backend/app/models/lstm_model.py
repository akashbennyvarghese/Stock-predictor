"""
LSTM Model for Stock Price Prediction
Uses previous N days of closing prices to predict next-day close.
TensorFlow/Keras implementation with MinMaxScaler normalization.
"""

import os
import time
import numpy as np
import pandas as pd
from typing import Optional, Tuple, Dict
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from app.utils.logger import setup_logger
from app.utils.config import get_settings

logger = setup_logger(__name__)
settings = get_settings()

# Lazy import TensorFlow to avoid slow startup when not needed
_tf = None
_keras = None


def _get_tensorflow():
    """Lazy-load TensorFlow to improve startup time."""
    global _tf, _keras
    if _tf is None:
        import tensorflow as tf
        from tensorflow import keras
        _tf = tf
        _keras = keras
        # Suppress TF verbose logs
        os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"
        logger.info(f"TensorFlow {tf.__version__} loaded")
    return _tf, _keras


def build_lstm_model(input_shape: Tuple[int, int]) -> "tf.keras.Model":
    """
    Build a stacked LSTM model for time-series regression.
    
    Architecture:
        LSTM(128) → Dropout(0.2) → LSTM(64) → Dropout(0.2) → Dense(32) → Dense(1)
    
    Args:
        input_shape: (sequence_length, n_features) — shape of each training sample
    
    Returns:
        Compiled Keras model
    """
    tf, keras = _get_tensorflow()
    
    model = keras.Sequential([
        # First LSTM layer — return sequences so next LSTM gets full output
        keras.layers.LSTM(
            128,
            return_sequences=True,
            input_shape=input_shape,
            kernel_regularizer=keras.regularizers.l2(0.001),
        ),
        keras.layers.Dropout(0.2),
        
        # Second LSTM layer
        keras.layers.LSTM(
            64,
            return_sequences=False,
            kernel_regularizer=keras.regularizers.l2(0.001),
        ),
        keras.layers.Dropout(0.2),
        
        # Dense head
        keras.layers.Dense(32, activation="relu"),
        keras.layers.Dense(1),  # Single output: predicted closing price
    ])
    
    # Adam optimizer with gradient clipping to prevent exploding gradients
    optimizer = keras.optimizers.Adam(learning_rate=0.001, clipnorm=1.0)
    model.compile(optimizer=optimizer, loss="huber", metrics=["mae"])
    
    logger.info(f"LSTM model built — input_shape={input_shape}, params={model.count_params():,}")
    return model


def create_sequences(
    close_prices: np.ndarray,
    sequence_length: int,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Convert 1D price array into (X, y) sequences for LSTM.
    
    Each X[i] = close_prices[i : i+seq_len]  (scaled)
    Each y[i] = close_prices[i + seq_len]     (next-day target)
    
    Args:
        close_prices: 1D array of normalized closing prices
        sequence_length: Number of past days to use as input
    
    Returns:
        X: shape (n_samples, sequence_length, 1)
        y: shape (n_samples,)
    """
    X, y = [], []
    for i in range(len(close_prices) - sequence_length):
        X.append(close_prices[i: i + sequence_length])
        y.append(close_prices[i + sequence_length])
    
    X = np.array(X).reshape(-1, sequence_length, 1)  # 3D for LSTM
    y = np.array(y)
    return X, y


class LSTMPredictor:
    """
    Wrapper class that manages LSTM training, persistence, and inference.
    Handles MinMaxScaler normalization internally.
    """
    
    def __init__(self, symbol: str):
        self.symbol = symbol
        self.sequence_length = settings.lstm_sequence_length
        self.scaler = MinMaxScaler(feature_range=(0, 1))
        self.model = None
        self.is_trained = False
        self._model_path = self._get_model_path()
    
    def _get_model_path(self) -> str:
        """Return .keras model file path for this symbol."""
        os.makedirs(settings.model_dir, exist_ok=True)
        return os.path.join(settings.model_dir, f"lstm_{self.symbol}.keras")
    
    def _get_scaler_path(self) -> str:
        """Return scaler pickle path."""
        return os.path.join(settings.model_dir, f"scaler_{self.symbol}.npy")
    
    def train(
        self,
        df: pd.DataFrame,
        epochs: int = None,
        batch_size: int = None,
    ) -> Dict:
        """
        Train LSTM on closing prices. Splits 80/20 train/test.
        
        Args:
            df: DataFrame with 'close' column
            epochs: Training epochs (defaults to settings)
            batch_size: Mini-batch size (defaults to settings)
        
        Returns:
            Dict with MAE, RMSE, R² metrics on test set
        """
        tf, keras = _get_tensorflow()
        
        epochs = epochs or settings.lstm_epochs
        batch_size = batch_size or settings.lstm_batch_size
        
        logger.info(f"Training LSTM for {self.symbol} | seq={self.sequence_length} epochs={epochs}")
        start = time.time()
        
        close_prices = df["close"].values.reshape(-1, 1)
        
        # ── Scale prices to [0, 1] ────────────────────────────────────────
        scaled = self.scaler.fit_transform(close_prices).flatten()
        
        # ── Train/Test Split (time-ordered, no shuffle) ───────────────────
        train_size = int(len(scaled) * settings.train_split_ratio)
        train_data = scaled[:train_size]
        test_data = scaled[train_size - self.sequence_length:]  # Include lookback overlap
        
        X_train, y_train = create_sequences(train_data, self.sequence_length)
        X_test, y_test = create_sequences(test_data, self.sequence_length)
        
        # ── Build and train model ─────────────────────────────────────────
        self.model = build_lstm_model(input_shape=(self.sequence_length, 1))
        
        callbacks = [
            keras.callbacks.EarlyStopping(
                monitor="val_loss", patience=8, restore_best_weights=True
            ),
            keras.callbacks.ReduceLROnPlateau(
                monitor="val_loss", factor=0.5, patience=4, min_lr=1e-6
            ),
        ]
        
        self.model.fit(
            X_train, y_train,
            epochs=epochs,
            batch_size=batch_size,
            validation_split=0.1,
            callbacks=callbacks,
            verbose=0,  # Suppress per-epoch output in production
            shuffle=False,  # Maintain time ordering
        )
        
        # ── Evaluate on test set ──────────────────────────────────────────
        y_pred_scaled = self.model.predict(X_test, verbose=0).flatten()
        
        # Inverse transform to original price scale
        y_pred = self.scaler.inverse_transform(y_pred_scaled.reshape(-1, 1)).flatten()
        y_true = self.scaler.inverse_transform(y_test.reshape(-1, 1)).flatten()
        
        metrics = _compute_metrics(y_true, y_pred)
        
        # ── Save model and scaler ─────────────────────────────────────────
        self.model.save(self._model_path)
        np.save(self._get_scaler_path(), self.scaler.scale_, allow_pickle=False)
        # Save full scaler params
        import joblib
        joblib.dump(self.scaler, self._get_scaler_path().replace(".npy", ".pkl"))
        
        self.is_trained = True
        duration = time.time() - start
        
        logger.info(
            f"✅ LSTM {self.symbol} trained in {duration:.1f}s | "
            f"RMSE={metrics['rmse']:.4f} MAE={metrics['mae']:.4f} R²={metrics['r2']:.4f}"
        )
        return {**metrics, "duration_seconds": duration}
    
    def load(self) -> bool:
        """Load pre-trained model and scaler from disk."""
        tf, keras = _get_tensorflow()
        scaler_path = self._get_scaler_path().replace(".npy", ".pkl")
        
        if not os.path.exists(self._model_path) or not os.path.exists(scaler_path):
            logger.warning(f"No saved LSTM model found for {self.symbol}")
            return False
        
        try:
            import joblib
            self.model = keras.models.load_model(self._model_path)
            self.scaler = joblib.load(scaler_path)
            self.is_trained = True
            logger.info(f"Loaded LSTM model for {self.symbol}")
            return True
        except Exception as e:
            logger.error(f"Failed to load LSTM model for {self.symbol}: {e}")
            return False
    
    def predict_next(self, df: pd.DataFrame) -> float:
        """
        Predict tomorrow's closing price using the last `sequence_length` days.
        
        Args:
            df: DataFrame with 'close' column (at least seq_length rows)
        
        Returns:
            Predicted closing price (float, original scale)
        """
        if not self.is_trained or self.model is None:
            raise RuntimeError(f"LSTM model for {self.symbol} is not trained/loaded")
        
        close_prices = df["close"].values[-self.sequence_length:]
        
        if len(close_prices) < self.sequence_length:
            raise ValueError(
                f"Need at least {self.sequence_length} days of data, "
                f"got {len(close_prices)}"
            )
        
        # Scale input
        scaled = self.scaler.transform(close_prices.reshape(-1, 1)).flatten()
        X = scaled.reshape(1, self.sequence_length, 1)
        
        # Predict and inverse transform
        pred_scaled = self.model.predict(X, verbose=0)[0][0]
        predicted = self.scaler.inverse_transform([[pred_scaled]])[0][0]
        
        return float(predicted)


def _compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict:
    """Compute MAE, RMSE, R², MAPE metrics."""
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    r2 = float(r2_score(y_true, y_pred))
    
    # MAPE — guard against divide-by-zero
    mask = y_true != 0
    mape = float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100) if mask.any() else None
    
    return {"mae": mae, "rmse": rmse, "r2": r2, "mape": mape}
