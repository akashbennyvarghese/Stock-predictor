/**
 * RetrainButton — Triggers model retraining for the selected symbol.
 */

import React, { useState } from 'react'
import { retrainModels } from '../services/api'

export default function RetrainButton({ symbol }) {
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const handleRetrain = async () => {
    if (!confirm(`Retrain models for ${symbol}? This may take several minutes.`)) return

    setLoading(true)
    setResult(null)
    setError(null)

    try {
      const res = await retrainModels(symbol, { force: true })
      setResult(res)
    } catch (err) {
      setError(err.message || 'Retraining failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-2">
      <button
        onClick={handleRetrain}
        disabled={loading || !symbol}
        className={`w-full py-2 px-4 rounded-lg text-sm font-mono font-medium transition-all duration-200
          border flex items-center justify-center gap-2
          ${loading
            ? 'border-gray-700 text-gray-600 cursor-not-allowed'
            : 'border-accent-purple/30 text-accent-purple hover:bg-accent-purple/10 hover:border-accent-purple/50'
          }`}
      >
        {loading ? (
          <>
            <span className="inline-block w-3 h-3 border-2 border-gray-600 border-t-accent-purple rounded-full animate-spin" />
            Training...
          </>
        ) : (
          <>
            <span>⟳</span>
            Retrain Models
          </>
        )}
      </button>

      {result && result.status === 'success' && (
        <div className="text-[10px] font-mono text-accent-green bg-accent-green/5 border border-accent-green/10 rounded px-2 py-1">
          ✓ Retrained in {result.training_duration_seconds?.toFixed(1)}s
          {result.lstm_metrics && ` · R²=${result.lstm_metrics.r2?.toFixed(3)}`}
        </div>
      )}

      {error && (
        <div className="text-[10px] font-mono text-accent-red bg-accent-red/5 border border-accent-red/10 rounded px-2 py-1">
          ✗ {error}
        </div>
      )}
    </div>
  )
}
