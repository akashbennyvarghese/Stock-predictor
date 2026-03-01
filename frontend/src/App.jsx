/**
 * App — Root component, orchestrates the stock prediction dashboard.
 * Manages global state: selected symbol, period, and all data hooks.
 */

import React, { useState, useEffect } from 'react'
import Header from './components/Header'
import PriceCard from './components/PriceCard'
import PredictionCard from './components/PredictionCard'
import MetricsPanel from './components/MetricsPanel'
import PriceChart from './components/PriceChart'
import TechnicalPanel from './components/TechnicalPanel'
import RetrainButton from './components/RetrainButton'
import { ErrorBanner, Disclaimer } from './components/Disclaimer'
import { useStockData, usePrediction, useLivePrice, useSymbols } from './hooks/useStock'

const DEFAULT_SYMBOL = 'AAPL'

export default function App() {
  const [symbol, setSymbol] = useState(DEFAULT_SYMBOL)
  const [period, setPeriod] = useState('6mo')

  // Hooks for data
  const { symbols } = useSymbols()
  const { data: stockData, loading: stockLoading, error: stockError, refetch: refetchStock } = useStockData(symbol, period)
  const { prediction, loading: predLoading, error: predError, refetch: refetchPred } = usePrediction(symbol)
  const { liveData, connected } = useLivePrice(symbol)

  // On symbol change, reset period to default
  const handleSymbolChange = (newSymbol) => {
    setSymbol(newSymbol)
  }

  const handlePeriodChange = (newPeriod) => {
    setPeriod(newPeriod)
  }

  // Combined loading state
  const isLoading = stockLoading || predLoading

  return (
    <div className="min-h-screen bg-bg-primary font-body">
      {/* Header / Nav */}
      <Header
        symbol={symbol}
        onSymbolChange={handleSymbolChange}
        symbols={symbols}
        connected={connected}
      />

      {/* Main Dashboard */}
      <main className="max-w-7xl mx-auto px-4 py-6 space-y-5 animate-[fadeIn_0.5s_ease-in-out]">
        {/* Stock metadata row */}
        {stockData?.metadata && (
          <div className="flex items-center gap-3 flex-wrap">
            <h1 className="text-2xl font-display font-bold text-white">
              {stockData.metadata.company_name}
            </h1>
            <span className="text-xs font-mono text-gray-600 border border-bg-border px-2 py-0.5 rounded">
              {stockData.metadata.exchange} · {stockData.metadata.currency}
            </span>
            {stockData.metadata.market_cap && (
              <span className="text-xs font-mono text-gray-600">
                MCap: ${(stockData.metadata.market_cap / 1e9).toFixed(1)}B
              </span>
            )}
          </div>
        )}

        {/* Error banners */}
        {stockError && (
          <ErrorBanner message={`Stock data error: ${stockError}`} onRetry={refetchStock} />
        )}
        {predError && (
          <ErrorBanner
            message={`Prediction error: ${predError}${predError.includes('train') ? '' : ' — First run will auto-train the model.'}`}
            onRetry={refetchPred}
          />
        )}

        {/* Top row: Price + Prediction + Metrics */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {/* Current Price Card */}
          <PriceCard
            symbol={symbol}
            currentPrice={stockData?.metadata?.current_price}
            liveData={liveData}
            prediction={prediction}
            loading={stockLoading}
          />

          {/* AI Prediction Card */}
          <PredictionCard
            prediction={prediction}
            loading={predLoading}
          />

          {/* Model Metrics */}
          <MetricsPanel
            prediction={prediction}
            loading={predLoading}
          />
        </div>

        {/* Price Chart — full width */}
        <PriceChart
          stockData={stockData}
          prediction={prediction}
          period={period}
          onPeriodChange={handlePeriodChange}
          loading={stockLoading}
        />

        {/* Bottom row: Technical indicators + Retrain */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {/* Technical Indicators */}
          <div className="md:col-span-2">
            <TechnicalPanel
              stockData={stockData}
              loading={stockLoading}
            />
          </div>

          {/* Sidebar: Model controls */}
          <div className="space-y-4">
            {/* Model info card */}
            <div className="glass-card p-5">
              <div className="text-xs font-mono text-gray-500 uppercase tracking-widest mb-3">
                Model Info
              </div>
              <div className="space-y-2 text-[11px] font-mono text-gray-500">
                <div className="flex justify-between">
                  <span>Architecture</span>
                  <span className="text-accent-cyan">LSTM + RF Ensemble</span>
                </div>
                <div className="flex justify-between">
                  <span>Lookback Window</span>
                  <span className="text-white">60 days</span>
                </div>
                <div className="flex justify-between">
                  <span>Ensemble Weights</span>
                  <span className="text-white">60% / 40%</span>
                </div>
                <div className="flex justify-between">
                  <span>Train Split</span>
                  <span className="text-white">80% / 20%</span>
                </div>
                <div className="flex justify-between">
                  <span>Features</span>
                  <span className="text-white">SMA, EMA, RSI, MACD</span>
                </div>
                <div className="flex justify-between">
                  <span>Data Source</span>
                  <span className="text-accent-green">Yahoo Finance</span>
                </div>
              </div>
            </div>

            {/* Retrain button */}
            <div className="glass-card p-5">
              <div className="text-xs font-mono text-gray-500 uppercase tracking-widest mb-3">
                Model Controls
              </div>
              <RetrainButton symbol={symbol} />
              <p className="mt-2 text-[10px] font-mono text-gray-700">
                Retraining fetches latest 3y data and retrains both models.
              </p>
            </div>
          </div>
        </div>

        {/* Disclaimer */}
        <Disclaimer />
      </main>

      {/* Footer */}
      <footer className="border-t border-bg-border mt-8 py-4 px-4">
        <div className="max-w-7xl mx-auto flex items-center justify-between flex-wrap gap-2">
          <span className="text-[10px] font-mono text-gray-700">
            StockOracle v1.0 · LSTM + RandomForest · Not Financial Advice
          </span>
          <span className="text-[10px] font-mono text-gray-700">
            Data: Yahoo Finance · Models update on demand
          </span>
        </div>
      </footer>
    </div>
  )
}
