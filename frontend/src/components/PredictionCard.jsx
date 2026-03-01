/**
 * PredictionCard — Displays AI prediction with confidence score and direction.
 */

import React from 'react'

function formatPrice(price, decimals = 2) {
  if (price == null) return '—'
  return new Intl.NumberFormat('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(price)
}

function ConfidenceMeter({ score }) {
  const pct = Math.round((score || 0) * 100)
  const color = pct >= 70 ? '#10b981' : pct >= 50 ? '#f59e0b' : '#ef4444'
  
  return (
    <div className="mt-3">
      <div className="flex items-center justify-between mb-1">
        <span className="text-[11px] font-mono text-gray-500">Model Confidence</span>
        <span className="text-[11px] font-mono" style={{ color }}>{pct}%</span>
      </div>
      <div className="h-1.5 bg-gray-800 rounded-full overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-700"
          style={{ width: `${pct}%`, backgroundColor: color }}
        />
      </div>
    </div>
  )
}

export default function PredictionCard({ prediction, loading }) {
  if (loading) {
    return (
      <div className="glass-card p-5">
        <div className="text-xs font-mono text-gray-500 uppercase tracking-widest mb-3">
          AI Prediction
        </div>
        <div className="space-y-3">
          <div className="h-12 shimmer-bg rounded-lg" />
          <div className="h-4 shimmer-bg rounded" />
          <div className="h-3 shimmer-bg rounded w-3/4" />
        </div>
        <div className="mt-4 text-xs font-mono text-gray-600 animate-pulse">
          Training model... this may take a few minutes on first load
        </div>
      </div>
    )
  }

  if (!prediction) {
    return (
      <div className="glass-card p-5">
        <div className="text-xs font-mono text-gray-500 uppercase tracking-widest mb-3">AI Prediction</div>
        <p className="text-gray-600 text-sm">Select a stock to view prediction</p>
      </div>
    )
  }

  const { predicted_price, price_change, price_change_pct, direction, confidence_score, prediction_date } = prediction
  const isUp = direction === 'UP'
  const isDown = direction === 'DOWN'
  
  const directionColor = isUp ? 'text-accent-green' : isDown ? 'text-accent-red' : 'text-accent-amber'
  const directionIcon = isUp ? '▲' : isDown ? '▼' : '●'
  const directionBg = isUp ? 'bg-accent-green/10 border-accent-green/20' : 
                      isDown ? 'bg-accent-red/10 border-accent-red/20' : 
                      'bg-accent-amber/10 border-accent-amber/20'

  return (
    <div className={`glass-card p-5 border relative overflow-hidden ${
      isUp ? 'border-accent-green/20' : isDown ? 'border-accent-red/20' : 'border-bg-border'
    }`}>
      {/* Glow accent */}
      <div className={`absolute top-0 right-0 w-32 h-32 rounded-full blur-3xl opacity-10 -translate-y-1/2 translate-x-1/2 ${
        isUp ? 'bg-accent-green' : isDown ? 'bg-accent-red' : 'bg-accent-amber'
      }`} />

      <div className="relative z-10">
        <div className="flex items-center justify-between mb-3">
          <span className="text-xs font-mono text-gray-500 uppercase tracking-widest">
            AI Prediction
          </span>
          <span className={`text-[10px] font-mono px-2 py-0.5 rounded-full border ${directionBg} ${directionColor}`}>
            {directionIcon} {direction}
          </span>
        </div>

        {/* Predicted price */}
        <div className="flex items-baseline gap-2 mb-1">
          <span className={`text-4xl font-display font-bold ${directionColor}`}>
            ${formatPrice(predicted_price)}
          </span>
        </div>

        {/* Change from current */}
        <div className={`flex items-center gap-2 text-sm font-mono ${directionColor}`}>
          <span>{price_change >= 0 ? '+' : ''}{formatPrice(price_change)}</span>
          <span className="text-gray-600">•</span>
          <span>{price_change_pct >= 0 ? '+' : ''}{price_change_pct?.toFixed(2)}%</span>
        </div>

        {/* Target date */}
        <div className="mt-2 text-[11px] font-mono text-gray-600">
          Target: {prediction_date}
        </div>

        <ConfidenceMeter score={confidence_score} />

        {/* Model comparison */}
        <div className="mt-4 pt-3 border-t border-bg-border grid grid-cols-2 gap-3">
          <div>
            <div className="text-[10px] font-mono text-gray-600 mb-0.5">LSTM</div>
            <div className="text-sm font-mono text-accent-cyan">${formatPrice(prediction.lstm_predicted)}</div>
          </div>
          <div>
            <div className="text-[10px] font-mono text-gray-600 mb-0.5">RandomForest</div>
            <div className="text-sm font-mono text-accent-purple">${formatPrice(prediction.rf_predicted)}</div>
          </div>
        </div>
      </div>
    </div>
  )
}
