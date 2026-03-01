/**
 * TechnicalPanel — Displays RSI, MACD, Bollinger Bands, SMA indicators.
 */

import React from 'react'

function IndicatorRow({ label, value, signal, description }) {
  const signalColors = {
    bullish: 'text-accent-green bg-accent-green/10',
    bearish: 'text-accent-red bg-accent-red/10',
    neutral: 'text-accent-amber bg-accent-amber/10',
    overbought: 'text-accent-red bg-accent-red/10',
    oversold: 'text-accent-green bg-accent-green/10',
  }

  return (
    <div className="flex items-center justify-between py-2 border-b border-bg-border last:border-0">
      <div>
        <span className="text-xs font-mono text-gray-400">{label}</span>
        {description && (
          <p className="text-[10px] text-gray-700 mt-0.5">{description}</p>
        )}
      </div>
      <div className="flex items-center gap-2">
        <span className="text-sm font-mono text-white">{value}</span>
        {signal && (
          <span className={`text-[10px] font-mono px-1.5 py-0.5 rounded ${signalColors[signal] || 'text-gray-500 bg-gray-800'}`}>
            {signal.toUpperCase()}
          </span>
        )}
      </div>
    </div>
  )
}

function getRSISignal(rsi) {
  if (rsi > 70) return 'overbought'
  if (rsi < 30) return 'oversold'
  return 'neutral'
}

function getMACDSignal(macd, signal) {
  if (macd > signal) return 'bullish'
  if (macd < signal) return 'bearish'
  return 'neutral'
}

export default function TechnicalPanel({ stockData, loading }) {
  if (loading) {
    return (
      <div className="glass-card p-5">
        <div className="text-xs font-mono text-gray-500 uppercase tracking-widest mb-4">Technical Indicators</div>
        <div className="space-y-2">
          {[1, 2, 3, 4, 5].map(i => (
            <div key={i} className="h-8 shimmer-bg rounded" />
          ))}
        </div>
      </div>
    )
  }

  const indicators = stockData?.technical_indicators
  const metadata = stockData?.metadata

  if (!indicators) {
    return (
      <div className="glass-card p-5">
        <div className="text-xs font-mono text-gray-500 uppercase tracking-widest mb-3">Technical Indicators</div>
        <p className="text-gray-600 text-sm">Select a stock to view indicators</p>
      </div>
    )
  }

  const fmt = (n, d = 2) => (n != null ? n.toFixed(d) : '—')
  const fmtDollar = (n) => (n != null ? `$${n.toFixed(2)}` : '—')

  return (
    <div className="glass-card p-5">
      <div className="text-xs font-mono text-gray-500 uppercase tracking-widest mb-3">
        Technical Indicators
      </div>

      <div className="space-y-0">
        <IndicatorRow
          label="RSI (14)"
          value={fmt(indicators.rsi)}
          signal={getRSISignal(indicators.rsi)}
          description={`${indicators.rsi > 70 ? 'Potentially overbought' : indicators.rsi < 30 ? 'Potentially oversold' : 'Neutral zone'}`}
        />
        <IndicatorRow
          label="MACD"
          value={fmt(indicators.macd, 4)}
          signal={getMACDSignal(indicators.macd, indicators.macd_signal)}
          description={`Signal: ${fmt(indicators.macd_signal, 4)}`}
        />
        <IndicatorRow
          label="SMA 20"
          value={fmtDollar(indicators.sma_20)}
          signal={metadata?.current_price > indicators.sma_20 ? 'bullish' : 'bearish'}
        />
        <IndicatorRow
          label="SMA 50"
          value={fmtDollar(indicators.sma_50)}
          signal={metadata?.current_price > indicators.sma_50 ? 'bullish' : 'bearish'}
        />
        <IndicatorRow
          label="EMA 20"
          value={fmtDollar(indicators.ema_20)}
          signal={metadata?.current_price > indicators.ema_20 ? 'bullish' : 'bearish'}
        />
        <IndicatorRow
          label="BB Upper"
          value={fmtDollar(indicators.bb_upper)}
        />
        <IndicatorRow
          label="BB Lower"
          value={fmtDollar(indicators.bb_lower)}
        />
      </div>
    </div>
  )
}
