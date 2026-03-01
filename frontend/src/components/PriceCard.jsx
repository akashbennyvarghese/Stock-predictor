/**
 * PriceCard — Animated price display card with ticker animation on updates.
 * Flashes green/red based on price direction.
 */

import React, { useEffect, useRef, useState } from 'react'

function formatPrice(price, decimals = 2) {
  if (price == null) return '—'
  return new Intl.NumberFormat('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(price)
}

export default function PriceCard({ symbol, currentPrice, liveData, prediction, loading }) {
  const prevPriceRef = useRef(null)
  const [flashClass, setFlashClass] = useState('')
  const [animKey, setAnimKey] = useState(0)

  // Determine displayed price: live > prediction > static
  const displayPrice = liveData?.price ?? currentPrice ?? prediction?.current_price
  const displayChange = liveData?.change ?? null
  const displayChangePct = liveData?.change_pct ?? null
  const isConnected = !!liveData

  // Flash animation when price changes
  useEffect(() => {
    if (displayPrice == null || prevPriceRef.current == null) {
      prevPriceRef.current = displayPrice
      return
    }
    if (displayPrice !== prevPriceRef.current) {
      const direction = displayPrice > prevPriceRef.current ? 'up' : 'down'
      setFlashClass(direction === 'up' ? 'glow-green' : 'glow-red')
      setAnimKey((k) => k + 1)
      const timer = setTimeout(() => setFlashClass(''), 800)
      prevPriceRef.current = displayPrice
      return () => clearTimeout(timer)
    }
  }, [displayPrice])

  const isPositive = displayChange != null ? displayChange >= 0 : null

  return (
    <div className={`glass-card p-5 relative overflow-hidden transition-all duration-300 ${flashClass}`}>
      {/* Subtle grid pattern */}
      <div className="absolute inset-0 opacity-5"
        style={{
          backgroundImage: 'linear-gradient(rgba(6,182,212,0.3) 1px, transparent 1px), linear-gradient(90deg, rgba(6,182,212,0.3) 1px, transparent 1px)',
          backgroundSize: '20px 20px',
        }}
      />

      {/* Header */}
      <div className="flex items-center justify-between mb-3 relative z-10">
        <div className="flex items-center gap-2">
          <span className="text-xs font-mono text-gray-500 uppercase tracking-widest">Current Price</span>
          {/* Live indicator dot */}
          <span className={`inline-block w-2 h-2 rounded-full ${isConnected ? 'bg-accent-green animate-pulse' : 'bg-gray-600'}`} />
          {isConnected && (
            <span className="text-[10px] font-mono text-accent-green">LIVE</span>
          )}
        </div>
        <span className="font-display font-semibold text-accent-cyan text-sm">{symbol}</span>
      </div>

      {/* Price display */}
      <div className="relative z-10">
        {loading && !displayPrice ? (
          <div className="h-12 shimmer-bg rounded-lg" />
        ) : (
          <div key={animKey} className="animate-[tickerSlide_0.25s_ease-out]">
            <div className="flex items-baseline gap-2">
              <span className="text-4xl font-display font-bold text-white tracking-tight">
                ${formatPrice(displayPrice)}
              </span>
            </div>
          </div>
        )}

        {/* Change indicator */}
        {displayChange != null && (
          <div className={`flex items-center gap-2 mt-2 ${isPositive ? 'text-accent-green' : 'text-accent-red'}`}>
            <span className="text-lg font-mono font-medium">
              {isPositive ? '▲' : '▼'} {formatPrice(Math.abs(displayChange))}
            </span>
            <span className="text-sm font-mono">
              ({isPositive ? '+' : ''}{displayChangePct?.toFixed(2)}%)
            </span>
          </div>
        )}
      </div>

      {/* Last update time */}
      {liveData?.timestamp && (
        <div className="mt-3 text-[10px] font-mono text-gray-600 relative z-10">
          Updated {new Date(liveData.timestamp).toLocaleTimeString()}
        </div>
      )}
    </div>
  )
}
