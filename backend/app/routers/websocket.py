"""
WebSocket Router — /live/{symbol}
Pushes live price updates to connected clients every 10 seconds.
Handles multiple concurrent connections per symbol via a connection manager.
"""

import asyncio
import json
from datetime import datetime
from typing import Dict, Set
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.data_service import get_current_quote
from app.utils.logger import setup_logger

logger = setup_logger(__name__)
router = APIRouter()


class ConnectionManager:
    """
    Manages active WebSocket connections grouped by stock symbol.
    Thread-safe for async use (single-threaded event loop).
    """
    
    def __init__(self):
        # symbol → set of active WebSocket connections
        self._connections: Dict[str, Set[WebSocket]] = {}
    
    async def connect(self, symbol: str, ws: WebSocket):
        """Accept and register a new WebSocket connection."""
        await ws.accept()
        if symbol not in self._connections:
            self._connections[symbol] = set()
        self._connections[symbol].add(ws)
        logger.info(f"WS connected: {symbol} (total: {len(self._connections[symbol])})")
    
    def disconnect(self, symbol: str, ws: WebSocket):
        """Remove a disconnected WebSocket."""
        if symbol in self._connections:
            self._connections[symbol].discard(ws)
            if not self._connections[symbol]:
                del self._connections[symbol]
        logger.info(f"WS disconnected: {symbol}")
    
    async def broadcast(self, symbol: str, payload: dict):
        """Send JSON payload to all connections for a symbol."""
        if symbol not in self._connections:
            return
        
        dead = set()
        for ws in self._connections[symbol]:
            try:
                await ws.send_json(payload)
            except Exception:
                dead.add(ws)
        
        # Clean up dead connections
        for ws in dead:
            self._connections[symbol].discard(ws)
    
    def active_symbols(self):
        return list(self._connections.keys())


manager = ConnectionManager()


@router.websocket("/live/{symbol}")
async def live_price_feed(websocket: WebSocket, symbol: str):
    """
    WebSocket endpoint that streams live price updates every 10 seconds.
    
    Connection URL: ws://localhost:8000/live/AAPL
    
    Payload structure:
        {
            "symbol": "AAPL",
            "price": 185.23,
            "change": 1.45,
            "change_pct": 0.79,
            "volume": 45230012,
            "timestamp": "2024-01-15T10:30:00",
            "event": "price_update"
        }
    """
    symbol = symbol.upper()
    await manager.connect(symbol, websocket)
    
    try:
        while True:
            try:
                # Fetch live quote
                quote = get_current_quote(symbol)
                
                payload = {
                    "symbol": symbol,
                    "price": quote["current_price"],
                    "change": quote["change"],
                    "change_pct": quote["change_pct"],
                    "volume": quote["volume"],
                    "timestamp": datetime.utcnow().isoformat(),
                    "event": "price_update",
                }
                
                await websocket.send_json(payload)
                logger.debug(f"WS sent to {symbol}: ${quote['current_price']}")
                
            except Exception as e:
                # Send error frame instead of crashing
                await websocket.send_json({
                    "event": "error",
                    "symbol": symbol,
                    "message": str(e),
                    "timestamp": datetime.utcnow().isoformat(),
                })
                logger.warning(f"WS error for {symbol}: {e}")
            
            # Wait 10 seconds before next update
            await asyncio.sleep(10)
    
    except WebSocketDisconnect:
        manager.disconnect(symbol, websocket)
    except Exception as e:
        logger.error(f"WS fatal error for {symbol}: {e}")
        manager.disconnect(symbol, websocket)
