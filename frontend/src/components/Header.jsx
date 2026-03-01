/**
 * Header — Navigation bar with stock symbol selector and connection status.
 */

import React from 'react'

export default function Header({ symbol, onSymbolChange, symbols, connected }) {
  return (
    <header className="border-b border-bg-border bg-bg-secondary/50 backdrop-blur-md sticky top-0 z-50 scanline-overlay">
      <div className="max-w-7xl mx-auto px-4 py-3 flex items-center justify-between gap-4">
        {/* Logo */}
        <div className="flex items-center gap-3 flex-shrink-0">
          <div className="w-8 h-8 rounded-lg bg-accent-cyan/10 border border-accent-cyan/20 flex items-center justify-center">
            <svg className="w-4 h-4 text-accent-cyan" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
              <polyline points="22 7 13.5 15.5 8.5 10.5 2 17" />
              <polyline points="16 7 22 7 22 13" />
            </svg>
          </div>
          <div>
            <div className="text-sm font-display font-semibold text-white leading-none">StockOracle</div>
            <div className="text-[9px] font-mono text-gray-600 leading-none mt-0.5">AI MARKET PREDICTOR</div>
          </div>
        </div>

        {/* Symbol Selector */}
        <div className="flex items-center gap-3 flex-1 max-w-md">
          <label className="text-[10px] font-mono text-gray-600 flex-shrink-0">SYMBOL</label>
          <select
            value={symbol}
            onChange={(e) => onSymbolChange(e.target.value)}
            className="flex-1 bg-bg-card border border-bg-border text-white text-sm font-mono px-3 py-1.5 rounded-lg
              focus:outline-none focus:border-accent-cyan/50 focus:ring-1 focus:ring-accent-cyan/20
              appearance-none cursor-pointer"
          >
            {symbols.map((s) => (
              <option key={s.symbol} value={s.symbol} className="bg-bg-card">
                {s.symbol} — {s.name}
              </option>
            ))}
          </select>
        </div>

        {/* Connection status */}
        <div className="flex items-center gap-2 flex-shrink-0">
          <div className={`w-1.5 h-1.5 rounded-full ${connected ? 'bg-accent-green animate-pulse' : 'bg-gray-600'}`} />
          <span className="text-[10px] font-mono text-gray-600 hidden sm:block">
            {connected ? 'LIVE' : 'OFFLINE'}
          </span>
        </div>
      </div>
    </header>
  )
}
