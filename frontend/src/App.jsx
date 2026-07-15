import React, { useState, useEffect } from 'react'
import { Activity, TrendingUp, DollarSign, Users, Zap, BarChart3 } from 'lucide-react'
import Sidebar from './components/Sidebar'
import PrimisLogo from './components/PrimisLogo'
import MetricCard from './components/MetricCard'
import YieldCurveChart from './components/YieldCurveChart'
import MacroRadar from './components/MacroRadar'
import PricingPanel from './components/PricingPanel'
import DepositPanel from './components/DepositPanel'
import FeePanel from './components/FeePanel'
import PortfolioGauges from './components/PortfolioGauges'
import ScenarioPanel from './components/ScenarioPanel'

const DEMO_MARKET = {
  fed_rate: 0.0425,
  yield_curve: { '1m': 0.042, '3m': 0.044, '6m': 0.046, '1y': 0.047, '2y': 0.045, '5y': 0.043, '10y': 0.042, '30y': 0.044 },
  macro: { inflation: 0.032, unemployment: 0.038, gdp_growth: 0.021, vix: 18.5, consumer_confidence: 102.0, housing_index: 310.0 },
  competitors: { avg_loan_rate: 0.065, avg_deposit_rate: 0.04 },
}

function App() {
  const [page, setPage] = useState('overview')
  const [marketData, setMarketData] = useState(DEMO_MARKET)
  const [time, setTime] = useState(new Date())

  useEffect(() => {
    const timer = setInterval(() => setTime(new Date()), 1000)
    return () => clearInterval(timer)
  }, [])

  useEffect(() => {
    fetch('/api/market/state')
      .then(r => r.ok ? r.json() : null)
      .then(data => { if (data) setMarketData(data) })
      .catch(() => {})
  }, [])

  const yieldData = Object.entries(marketData.yield_curve).map(([tenor, rate]) => ({
    tenor: tenor.toUpperCase(),
    rate: rate * 100,
  }))

  return (
    <div style={{ display: 'flex', minHeight: '100vh' }}>
      <Sidebar active={page} onNavigate={setPage} />

      <main style={{ marginLeft: 240, flex: 1, padding: '24px 32px', maxWidth: 'calc(100vw - 240px)' }}>
        {/* Top Bar */}
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: 28,
        }}>
          <div>
            <h1 style={{ fontSize: 22, fontWeight: 700, color: 'var(--text-primary)', marginBottom: 2 }}>
              {page === 'overview' && 'Dashboard Overview'}
              {page === 'loans' && 'Loan Pricing Engine'}
              {page === 'deposits' && 'Deposit Optimization'}
              {page === 'fees' && 'Fee Structure Engine'}
              {page === 'scenarios' && 'Scenario Analysis'}
            </h1>
            <p style={{ fontSize: 13, color: 'var(--text-muted)' }}>
              Powered by reinforcement learning - updated in real-time
            </p>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
            <div style={{
              background: 'var(--bg-card)',
              border: '1px solid var(--border)',
              borderRadius: 8,
              padding: '8px 14px',
              fontSize: 12,
              color: 'var(--text-secondary)',
              fontFamily: 'monospace',
            }}>
              {time.toLocaleTimeString()}
            </div>
            <div style={{
              display: 'flex',
              alignItems: 'center',
              gap: 6,
              background: 'rgba(132,189,0,0.1)',
              border: '1px solid rgba(132,189,0,0.25)',
              borderRadius: 20,
              padding: '6px 12px',
            }}>
              <Zap size={12} style={{ color: 'var(--primis-green)' }} />
              <span style={{ fontSize: 11, fontWeight: 600, color: 'var(--primis-green)' }}>LIVE</span>
            </div>
          </div>
        </div>

        {/* Overview Page */}
        {page === 'overview' && (
          <>
            {/* Metrics Row */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, marginBottom: 24 }}>
              <MetricCard
                title="Net Interest Margin"
                value="3.52%"
                trend={2.4}
                subtitle="vs 3.44% last month"
                icon={TrendingUp}
                accent
              />
              <MetricCard
                title="Total Deposits"
                value="$6.4B"
                trend={1.2}
                subtitle="+$78M this month"
                icon={DollarSign}
              />
              <MetricCard
                title="Fee Revenue (Ann.)"
                value="$2.1M"
                trend={-0.8}
                subtitle="Customer satisfaction: 74"
                icon={BarChart3}
              />
              <MetricCard
                title="Active Customers"
                value="50.2K"
                trend={0.3}
                subtitle="Churn: 0.12%/mo"
                icon={Users}
              />
            </div>

            {/* Charts Row */}
            <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: 16, marginBottom: 24 }}>
              <YieldCurveChart data={yieldData} />
              <MacroRadar marketData={marketData} />
            </div>

            {/* Portfolio + Quick Pricing */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
              <PortfolioGauges />
              <PricingPanel marketData={marketData} />
            </div>
          </>
        )}

        {/* Loans Page */}
        {page === 'loans' && (
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
            <PricingPanel marketData={marketData} />
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              <YieldCurveChart data={yieldData} />
              <PortfolioGauges />
            </div>
          </div>
        )}

        {/* Deposits Page */}
        {page === 'deposits' && (
          <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: 16 }}>
            <DepositPanel />
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              <MetricCard title="Total Deposits" value="$6.4B" trend={1.2} icon={DollarSign} accent />
              <MetricCard title="Avg Funding Cost" value="4.28%" subtitle="Fed Rate: 4.25%" icon={TrendingUp} />
              <MetricCard title="Net Flow (MTD)" value="+$78M" trend={3.1} icon={Activity} />
            </div>
          </div>
        )}

        {/* Fees Page */}
        {page === 'fees' && (
          <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: 16 }}>
            <FeePanel />
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              <MetricCard title="Fee Revenue" value="$2.1M" subtitle="Annual run rate" icon={DollarSign} accent />
              <MetricCard title="Satisfaction" value="74/100" trend={-1.2} icon={Users} />
              <MacroRadar marketData={marketData} />
            </div>
          </div>
        )}

        {/* Scenarios Page */}
        {page === 'scenarios' && (
          <ScenarioPanel />
        )}
      </main>
    </div>
  )
}

export default App
