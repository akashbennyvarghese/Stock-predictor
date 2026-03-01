/**
 * MetricsPanel — Displays LSTM and RandomForest evaluation metrics side by side.
 */

import React from 'react'

function MetricItem({ label, value, unit = '', tooltip, quality }) {
  const qualityColor = {
    good: 'text-accent-green',
    ok: 'text-accent-amber',
    poor: 'text-accent-red',
    neutral: 'text-accent-cyan',
  }[quality || 'neutral']

  return (
    <div className="flex flex-col gap-0.5">
      <span className="text-[10px] font-mono text-gray-600 uppercase">{label}</span>
      <span className={`text-base font-mono font-semibold ${qualityColor}`}>
        {value != null ? `${value}${unit}` : '—'}
      </span>
    </div>
  )
}

function getR2Quality(r2) {
  if (r2 == null) return 'neutral'
  if (r2 >= 0.85) return 'good'
  if (r2 >= 0.70) return 'ok'
  return 'poor'
}

function ModelBlock({ title, metrics, color }) {
  if (!metrics) return null
  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        <div className="w-2 h-2 rounded-full" style={{ backgroundColor: color }} />
        <span className="text-xs font-mono text-gray-400">{title}</span>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <MetricItem
          label="RMSE"
          value={metrics.rmse?.toFixed(4)}
          tooltip="Root Mean Squared Error"
          quality="neutral"
        />
        <MetricItem
          label="MAE"
          value={metrics.mae?.toFixed(4)}
          tooltip="Mean Absolute Error"
          quality="neutral"
        />
        <MetricItem
          label="R²"
          value={metrics.r2?.toFixed(4)}
          tooltip="R-squared coefficient (1.0 = perfect)"
          quality={getR2Quality(metrics.r2)}
        />
        <MetricItem
          label="MAPE"
          value={metrics.mape != null ? metrics.mape.toFixed(2) : null}
          unit="%"
          tooltip="Mean Absolute Percentage Error"
          quality={metrics.mape < 5 ? 'good' : metrics.mape < 10 ? 'ok' : 'poor'}
        />
      </div>
    </div>
  )
}

export default function MetricsPanel({ prediction, loading }) {
  if (loading) {
    return (
      <div className="glass-card p-5">
        <div className="text-xs font-mono text-gray-500 uppercase tracking-widest mb-4">Model Performance</div>
        <div className="space-y-2">
          {[1, 2, 3, 4].map(i => (
            <div key={i} className="h-8 shimmer-bg rounded" />
          ))}
        </div>
      </div>
    )
  }

  if (!prediction) {
    return (
      <div className="glass-card p-5">
        <div className="text-xs font-mono text-gray-500 uppercase tracking-widest mb-3">Model Performance</div>
        <p className="text-gray-600 text-sm">No metrics available yet</p>
      </div>
    )
  }

  return (
    <div className="glass-card p-5">
      <div className="flex items-center justify-between mb-4">
        <span className="text-xs font-mono text-gray-500 uppercase tracking-widest">
          Model Performance
        </span>
        <span className="text-[10px] font-mono text-gray-600">
          60% LSTM + 40% RF Ensemble
        </span>
      </div>

      <div className="space-y-5">
        <ModelBlock
          title="LSTM (Long Short-Term Memory)"
          metrics={prediction.lstm_metrics}
          color="#06b6d4"
        />
        <div className="border-t border-bg-border" />
        <ModelBlock
          title="RandomForest Regressor"
          metrics={prediction.rf_metrics}
          color="#8b5cf6"
        />
      </div>

      {/* R² interpretation guide */}
      <div className="mt-4 pt-3 border-t border-bg-border">
        <div className="text-[10px] font-mono text-gray-700 space-y-0.5">
          <div>R² interpretation: <span className="text-accent-green">≥0.85 Good</span> · <span className="text-accent-amber">≥0.70 OK</span> · <span className="text-accent-red">&lt;0.70 Poor</span></div>
        </div>
      </div>
    </div>
  )
}
