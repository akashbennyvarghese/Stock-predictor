/**
 * Custom React hooks for stock data, predictions, and WebSocket updates.
 */

import { useState, useEffect, useRef, useCallback } from 'react'
import { fetchStockData, fetchPrediction, fetchSymbols, createLiveSocket } from '../services/api'

// ─── useStockData ─────────────────────────────────────────────────────────────
/**
 * Fetch historical OHLCV data and technical indicators for a symbol.
 */
export function useStockData(symbol, period = '1y') {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const load = useCallback(async () => {
    if (!symbol) return
    setLoading(true)
    setError(null)
    try {
      const result = await fetchStockData(symbol, period)
      setData(result)
    } catch (err) {
      setError(err.message || 'Failed to load stock data')
    } finally {
      setLoading(false)
    }
  }, [symbol, period])

  useEffect(() => {
    load()
  }, [load])

  return { data, loading, error, refetch: load }
}

// ─── usePrediction ────────────────────────────────────────────────────────────
/**
 * Fetch ML prediction for a symbol. Auto-trains model on first call.
 */
export function usePrediction(symbol) {
  const [prediction, setPrediction] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const load = useCallback(async () => {
    if (!symbol) return
    setLoading(true)
    setError(null)
    try {
      const result = await fetchPrediction(symbol)
      setPrediction(result)
    } catch (err) {
      setError(err.message || 'Failed to generate prediction')
    } finally {
      setLoading(false)
    }
  }, [symbol])

  useEffect(() => {
    load()
  }, [load])

  return { prediction, loading, error, refetch: load }
}

// ─── useLivePrice ─────────────────────────────────────────────────────────────
/**
 * Connect to WebSocket for live price updates every ~10 seconds.
 * Auto-reconnects up to 3 times on disconnect.
 */
export function useLivePrice(symbol) {
  const [liveData, setLiveData] = useState(null)
  const [connected, setConnected] = useState(false)
  const wsRef = useRef(null)
  const reconnectCount = useRef(0)
  const MAX_RECONNECTS = 3

  const connect = useCallback(() => {
    if (!symbol) return
    
    // Close existing connection
    if (wsRef.current) {
      wsRef.current.close()
    }

    const ws = createLiveSocket(
      symbol,
      (data) => {
        if (data.event === 'price_update') {
          setLiveData(data)
          setConnected(true)
          reconnectCount.current = 0  // Reset on successful message
        }
      },
      () => {
        setConnected(false)
      }
    )

    ws.onclose = () => {
      setConnected(false)
      // Auto-reconnect with backoff
      if (reconnectCount.current < MAX_RECONNECTS) {
        reconnectCount.current += 1
        const delay = reconnectCount.current * 3000
        console.log(`[WS] Reconnecting in ${delay}ms (attempt ${reconnectCount.current})`)
        setTimeout(connect, delay)
      }
    }

    wsRef.current = ws
  }, [symbol])

  useEffect(() => {
    reconnectCount.current = 0
    setLiveData(null)
    setConnected(false)
    connect()

    return () => {
      if (wsRef.current) {
        wsRef.current.close()
      }
    }
  }, [connect])

  return { liveData, connected }
}

// ─── useSymbols ───────────────────────────────────────────────────────────────
/**
 * Fetch the list of supported stock symbols.
 */
export function useSymbols() {
  const [symbols, setSymbols] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchSymbols()
      .then((data) => setSymbols(data.symbols || []))
      .catch(() => {
        // Fallback symbols if API unavailable
        setSymbols([
          { symbol: 'AAPL', name: 'Apple Inc.' },
          { symbol: 'TSLA', name: 'Tesla, Inc.' },
          { symbol: 'GOOGL', name: 'Alphabet Inc.' },
          { symbol: 'MSFT', name: 'Microsoft Corp.' },
          { symbol: 'NVDA', name: 'NVIDIA Corp.' },
          { symbol: 'AMZN', name: 'Amazon.com Inc.' },
          { symbol: 'META', name: 'Meta Platforms' },
          { symbol: 'SPY', name: 'S&P 500 ETF' },
        ])
      })
      .finally(() => setLoading(false))
  }, [])

  return { symbols, loading }
}
