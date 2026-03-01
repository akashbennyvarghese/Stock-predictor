/**
 * PriceChart — Recharts line chart showing historical prices + prediction.
 * Includes SMA overlays and predicted next-day point.
 */

import React, { useMemo, useState } from 'react'
import {
  ComposedChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ReferenceLine,
  Scatter,
  Area,
} from 'recharts'

const PERIODS = ['1mo', '3mo', '6mo', '1y']

// Custom tooltip
function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  return (
    <div className="bg-bg-secondary border border-bg-border rounded-lg p-3 shadow-xl">
      <p className="text-xs font-mono text-gray-400 mb-2">{label}</p>
      {payload.map((entry) => (
        <div key={entry.name} className="flex items-center gap-2 text-xs font-mono">
          <div className="w-2 h-2 rounded-full" style={{ backgroundColor: entry.color }} />
          <span className="text-gray-400">{entry.name}:</span>
          <span className="text-white font-medium">
            ${typeof entry.value === 'number' ? entry.value.toFixed(2) : '—'}
          </span>
        </div>
      ))}
    </div>
  )
}

export default function PriceChart({ stockData, prediction, period, onPeriodChange, loading }) {
  const [showSMA, setShowSMA] = useState(true)
  const [showEMA, setShowEMA] = useState(false)

  // Build chart data from historical OHLCV + prediction point
  const chartData = useMemo(() => {
    if (!stockData?.historical) return []

    const historical = stockData.historical.map((row) => ({
      date: row.date,
      price: row.close,
      sma20: null,  // populated from indicators if available
      ema20: null,
    }))

    // Append predicted point
    if (prediction) {
      historical.push({
        date: prediction.prediction_date + ' (pred)',
        price: null,
        predicted: prediction.predicted_price,
        currentForRef: prediction.current_price,
      })
    }

    return historical
  }, [stockData, prediction])

  // Y-axis domain with 2% padding
  const yDomain = useMemo(() => {
    if (!chartData.length) return ['auto', 'auto']
    const prices = chartData.flatMap((d) => [d.price, d.predicted].filter(Boolean))
    const min = Math.min(...prices)
    const max = Math.max(...prices)
    const pad = (max - min) * 0.05
    return [min - pad, max + pad]
  }, [chartData])

  if (loading && !chartData.length) {
    return (
      <div className="glass-card p-5">
        <div className="h-6 shimmer-bg rounded mb-4 w-48" />
        <div className="h-64 shimmer-bg rounded" />
      </div>
    )
  }

  return (
    <div className="glass-card p-5">
      {/* Header */}
      <div className="flex items-center justify-between mb-4 flex-wrap gap-3">
        <div className="flex items-center gap-3">
          <span className="text-xs font-mono text-gray-500 uppercase tracking-widest">Price History</span>
          {/* Indicator toggles */}
          <button
            onClick={() => setShowSMA(!showSMA)}
            className={`text-[10px] font-mono px-2 py-0.5 rounded border transition-colors ${
              showSMA
                ? 'border-accent-amber/50 text-accent-amber bg-accent-amber/10'
                : 'border-gray-700 text-gray-600'
            }`}
          >
            SMA 20
          </button>
          <button
            onClick={() => setShowEMA(!showEMA)}
            className={`text-[10px] font-mono px-2 py-0.5 rounded border transition-colors ${
              showEMA
                ? 'border-accent-purple/50 text-accent-purple bg-accent-purple/10'
                : 'border-gray-700 text-gray-600'
            }`}
          >
            EMA 20
          </button>
        </div>

        {/* Period selector */}
        <div className="flex gap-1">
          {PERIODS.map((p) => (
            <button
              key={p}
              onClick={() => onPeriodChange?.(p)}
              className={`text-[11px] font-mono px-2.5 py-1 rounded transition-colors ${
                period === p
                  ? 'bg-accent-cyan/20 text-accent-cyan border border-accent-cyan/30'
                  : 'text-gray-600 hover:text-gray-400 border border-transparent'
              }`}
            >
              {p}
            </button>
          ))}
        </div>
      </div>

      {/* Chart */}
      <ResponsiveContainer width="100%" height={300}>
        <ComposedChart data={chartData} margin={{ top: 5, right: 5, left: 0, bottom: 5 }}>
          <defs>
            <linearGradient id="priceGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.15} />
              <stop offset="95%" stopColor="#06b6d4" stopOpacity={0} />
            </linearGradient>
          </defs>

          <CartesianGrid strokeDasharray="3 3" stroke="rgba(31,41,55,0.5)" vertical={false} />

          <XAxis
            dataKey="date"
            tick={{ fontSize: 10, fontFamily: 'JetBrains Mono' }}
            stroke="#374151"
            tickLine={false}
            interval="preserveStartEnd"
            tickFormatter={(v) => {
              if (v.includes('pred')) return '→ Pred'
              const d = new Date(v)
              return `${d.toLocaleString('en', { month: 'short' })} ${d.getDate()}`
            }}
          />

          <YAxis
            domain={yDomain}
            tick={{ fontSize: 10, fontFamily: 'JetBrains Mono' }}
            stroke="#374151"
            tickLine={false}
            axisLine={false}
            tickFormatter={(v) => `$${v.toFixed(0)}`}
            width={60}
          />

          <Tooltip content={<CustomTooltip />} />

          {/* Area fill under price line */}
          <Area
            type="monotone"
            dataKey="price"
            stroke="none"
            fill="url(#priceGradient)"
            name="Fill"
            legendType="none"
          />

          {/* Historical price line */}
          <Line
            type="monotone"
            dataKey="price"
            stroke="#06b6d4"
            strokeWidth={1.5}
            dot={false}
            activeDot={{ r: 3, fill: '#06b6d4' }}
            name="Close"
            connectNulls={false}
          />

          {/* Predicted point */}
          {prediction && (
            <Scatter
              dataKey="predicted"
              fill="#f59e0b"
              name="Predicted"
              shape={(props) => {
                const { cx, cy } = props
                if (!cy) return null
                return (
                  <g>
                    <circle cx={cx} cy={cy} r={6} fill="#f59e0b" fillOpacity={0.3} />
                    <circle cx={cx} cy={cy} r={4} fill="#f59e0b" />
                    <circle cx={cx} cy={cy} r={2} fill="white" />
                  </g>
                )
              }}
            />
          )}

          {/* Current price reference line */}
          {prediction && (
            <ReferenceLine
              y={prediction.current_price}
              stroke="#374151"
              strokeDasharray="4 4"
              strokeWidth={1}
            />
          )}

          <Legend
            wrapperStyle={{ fontSize: '11px', fontFamily: 'JetBrains Mono', paddingTop: '8px' }}
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  )
}
