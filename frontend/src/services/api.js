/**
 * API Service — Axios-based HTTP client for FastAPI backend
 * Handles request/response interceptors, error normalization, and retries.
 */

import axios from 'axios'

// Base URL from environment variable (defaults to local FastAPI)
const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 60000,  // 60s timeout (training can be slow)
  headers: {
    'Content-Type': 'application/json',
  },
})

// ─── Request Interceptor ──────────────────────────────────────────────────────
api.interceptors.request.use(
  (config) => {
    // Add timestamp to prevent caching
    config.params = { ...config.params, _t: Date.now() }
    return config
  },
  (error) => Promise.reject(error)
)

// ─── Response Interceptor ─────────────────────────────────────────────────────
api.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const message =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      'An unexpected error occurred'
    
    const normalized = {
      message,
      status: error.response?.status,
      isNetworkError: !error.response,
    }
    
    console.error('[API Error]', normalized)
    return Promise.reject(normalized)
  }
)

// ─── API Methods ──────────────────────────────────────────────────────────────

/** GET /health */
export const fetchHealth = () => api.get('/health')

/** GET /stocks — list all symbols */
export const fetchSymbols = () => api.get('/stocks/')

/** GET /stocks/{symbol}?period=1y */
export const fetchStockData = (symbol, period = '1y') =>
  api.get(`/stocks/${symbol}`, { params: { period } })

/** GET /predict/{symbol} */
export const fetchPrediction = (symbol) => api.get(`/predict/${symbol}`)

/** POST /predict/retrain/{symbol} */
export const retrainModels = (symbol, params = {}) =>
  api.post(`/predict/retrain/${symbol}`, params)

// ─── WebSocket Factory ────────────────────────────────────────────────────────

/**
 * Create a WebSocket connection to /live/{symbol}
 * 
 * @param {string} symbol - Stock ticker
 * @param {function} onMessage - Callback for each price update
 * @param {function} onError - Callback on connection error
 * @returns {WebSocket} - Active WebSocket instance
 */
export const createLiveSocket = (symbol, onMessage, onError) => {
  const wsBase = BASE_URL.replace(/^http/, 'ws')
  const url = `${wsBase}/live/${symbol}`
  
  const ws = new WebSocket(url)
  
  ws.onopen = () => {
    console.log(`[WS] Connected to ${symbol}`)
  }
  
  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data)
      onMessage(data)
    } catch (e) {
      console.warn('[WS] Failed to parse message:', e)
    }
  }
  
  ws.onerror = (error) => {
    console.error(`[WS] Error for ${symbol}:`, error)
    if (onError) onError(error)
  }
  
  ws.onclose = (event) => {
    console.log(`[WS] Disconnected from ${symbol} (code: ${event.code})`)
  }
  
  return ws
}

export default api
