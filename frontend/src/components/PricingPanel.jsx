import React, { useState } from 'react'
import { TrendingUp, TrendingDown, Shield, Users, DollarSign } from 'lucide-react'

const SEGMENTS = [
  { id: 'super_prime', label: 'Super Prime', score: '800+', color: '#84BD00' },
  { id: 'prime', label: 'Prime', score: '720-799', color: '#A3D940' },
  { id: 'near_prime', label: 'Near Prime', score: '660-719', color: '#FFB020' },
  { id: 'subprime', label: 'Subprime', score: '<660', color: '#FF4D6A' },
  { id: 'small_business', label: 'Small Business', score: 'Varies', color: '#38BDF8' },
]

function RateBar({ label, rate, maxRate = 0.10, color }) {
  const pct = (rate / maxRate) * 100
  return (
    <div style={{ marginBottom: 14 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
        <span style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{label}</span>
        <span style={{ fontSize: 13, fontWeight: 600, color }}>{(rate * 100).toFixed(2)}%</span>
      </div>
      <div style={{ height: 6, background: 'var(--bg-primary)', borderRadius: 3, overflow: 'hidden' }}>
        <div style={{
          height: '100%',
          width: `${Math.min(pct, 100)}%`,
          background: `linear-gradient(90deg, ${color}, ${color}88)`,
          borderRadius: 3,
          transition: 'width 0.5s ease',
        }} />
      </div>
    </div>
  )
}

export default function PricingPanel({ marketData }) {
  const [selected, setSelected] = useState('prime')
  const baseRate = marketData?.fed_rate || 0.0425

  const spreads = {
    super_prime: 0.018, prime: 0.030, near_prime: 0.045,
    subprime: 0.068, small_business: 0.035,
  }

  const recommendedRate = baseRate + (spreads[selected] || 0.03)
  const competitorRate = marketData?.competitors?.avg_loan_rate || 0.065

  return (
    <div style={{
      background: 'var(--bg-card)',
      border: '1px solid var(--border)',
      borderRadius: 16,
      padding: 24,
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
        <h3 style={{ fontSize: 14, fontWeight: 600, color: 'var(--text-secondary)' }}>
          Loan Pricing Engine
        </h3>
        <div style={{
          background: 'rgba(132,189,0,0.12)',
          border: '1px solid rgba(132,189,0,0.3)',
          borderRadius: 20,
          padding: '4px 10px',
          fontSize: 11,
          fontWeight: 600,
          color: 'var(--primis-green)',
        }}>
          AI POWERED
        </div>
      </div>

      {/* Segment Selector */}
      <div style={{ display: 'flex', gap: 6, marginBottom: 20, flexWrap: 'wrap' }}>
        {SEGMENTS.map(seg => (
          <button
            key={seg.id}
            onClick={() => setSelected(seg.id)}
            style={{
              background: selected === seg.id ? 'rgba(132,189,0,0.15)' : 'var(--bg-primary)',
              border: `1px solid ${selected === seg.id ? 'var(--primis-green)' : 'var(--border)'}`,
              borderRadius: 8,
              padding: '8px 12px',
              cursor: 'pointer',
              color: selected === seg.id ? 'var(--primis-green)' : 'var(--text-secondary)',
              fontSize: 12,
              fontWeight: 500,
              transition: 'all 0.15s ease',
            }}
          >
            {seg.label}
          </button>
        ))}
      </div>

      {/* Recommended Rate Display */}
      <div style={{
        background: 'linear-gradient(135deg, rgba(132,189,0,0.08) 0%, var(--bg-primary) 100%)',
        border: '1px solid rgba(132,189,0,0.2)',
        borderRadius: 12,
        padding: 20,
        marginBottom: 20,
        textAlign: 'center',
      }}>
        <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 4, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
          Recommended Rate
        </div>
        <div style={{ fontSize: 42, fontWeight: 800, color: 'var(--primis-green)' }}>
          {(recommendedRate * 100).toFixed(2)}%
        </div>
        <div style={{ display: 'flex', justifyContent: 'center', gap: 16, marginTop: 8 }}>
          <span style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
            Base: {(baseRate * 100).toFixed(2)}%
          </span>
          <span style={{ fontSize: 12, color: recommendedRate < competitorRate ? 'var(--success)' : 'var(--warning)' }}>
            vs Competitor: {((recommendedRate - competitorRate) * 10000).toFixed(0)}bp
          </span>
        </div>
      </div>

      {/* Rate Breakdown */}
      <RateBar label="Base (Fed) Rate" rate={baseRate} color="var(--info)" />
      <RateBar label="Credit Spread" rate={spreads[selected] * 0.6} color="var(--primis-green)" />
      <RateBar label="Term Premium" rate={spreads[selected] * 0.25} color="var(--primis-green-light)" />
      <RateBar label="Market Adjustment" rate={spreads[selected] * 0.15} color="var(--text-muted)" />
    </div>
  )
}
