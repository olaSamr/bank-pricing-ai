import React from 'react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts'

const DEPOSIT_DATA = [
  { name: 'Savings', our: 3.50, competitor: 4.00, volume: 2.0 },
  { name: 'Money Mkt', our: 4.20, competitor: 4.00, volume: 1.5 },
  { name: 'CD 3M', our: 4.50, competitor: 4.00, volume: 0.8 },
  { name: 'CD 6M', our: 4.80, competitor: 4.00, volume: 0.6 },
  { name: 'CD 12M', our: 5.00, competitor: 4.00, volume: 1.0 },
  { name: 'CD 24M', our: 4.70, competitor: 4.00, volume: 0.5 },
]

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div style={{
      background: 'var(--bg-card)',
      border: '1px solid var(--border-light)',
      borderRadius: 8,
      padding: '10px 14px',
      boxShadow: 'var(--shadow-md)',
    }}>
      <p style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 6 }}>{label}</p>
      {payload.map((p, i) => (
        <p key={i} style={{ fontSize: 12, color: p.color, marginBottom: 2 }}>
          {p.name}: {p.value.toFixed(2)}%
        </p>
      ))}
    </div>
  )
}

export default function DepositPanel() {
  const totalDeposits = DEPOSIT_DATA.reduce((sum, d) => sum + d.volume, 0)
  const avgRate = DEPOSIT_DATA.reduce((sum, d) => sum + d.our * d.volume, 0) / totalDeposits

  return (
    <div style={{
      background: 'var(--bg-card)',
      border: '1px solid var(--border)',
      borderRadius: 16,
      padding: 24,
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
        <h3 style={{ fontSize: 14, fontWeight: 600, color: 'var(--text-secondary)' }}>
          Deposit Rate Optimization
        </h3>
        <div style={{ textAlign: 'right' }}>
          <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Avg Funding Cost</div>
          <div style={{ fontSize: 18, fontWeight: 700, color: 'var(--primis-green)' }}>{avgRate.toFixed(2)}%</div>
        </div>
      </div>

      <ResponsiveContainer width="100%" height={220}>
        <BarChart data={DEPOSIT_DATA} margin={{ top: 5, right: 10, left: -10, bottom: 5 }} barGap={2}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
          <XAxis
            dataKey="name"
            tick={{ fontSize: 10, fill: 'var(--text-muted)' }}
            axisLine={{ stroke: 'var(--border)' }}
            tickLine={false}
          />
          <YAxis
            tick={{ fontSize: 10, fill: 'var(--text-muted)' }}
            axisLine={false}
            tickLine={false}
            tickFormatter={v => `${v}%`}
          />
          <Tooltip content={<CustomTooltip />} />
          <Bar dataKey="our" name="Our Rate" radius={[4, 4, 0, 0]} maxBarSize={24}>
            {DEPOSIT_DATA.map((entry, i) => (
              <Cell key={i} fill={entry.our > entry.competitor ? '#84BD00' : '#A3D940'} />
            ))}
          </Bar>
          <Bar dataKey="competitor" name="Competitor" fill="rgba(255,77,106,0.4)" radius={[4, 4, 0, 0]} maxBarSize={24} />
        </BarChart>
      </ResponsiveContainer>

      <div style={{ marginTop: 16, display: 'flex', gap: 16, justifyContent: 'center' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <div style={{ width: 10, height: 10, borderRadius: 2, background: '#84BD00' }} />
          <span style={{ fontSize: 11, color: 'var(--text-secondary)' }}>Our Rate</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <div style={{ width: 10, height: 10, borderRadius: 2, background: 'rgba(255,77,106,0.6)' }} />
          <span style={{ fontSize: 11, color: 'var(--text-secondary)' }}>Competitor</span>
        </div>
      </div>
    </div>
  )
}
