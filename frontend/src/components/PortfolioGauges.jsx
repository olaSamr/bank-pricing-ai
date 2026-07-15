import React from 'react'

function Gauge({ value, max, label, unit = '%', color = 'var(--primis-green)', target }) {
  const pct = (value / max) * 100
  const targetPct = target ? (target / max) * 100 : null
  const circumference = 2 * Math.PI * 40
  const strokeDashoffset = circumference - (pct / 100) * circumference * 0.75 // 270 deg arc

  return (
    <div style={{ textAlign: 'center' }}>
      <svg width="110" height="90" viewBox="0 0 110 100">
        {/* Background arc */}
        <circle
          cx="55" cy="60" r="40"
          fill="none"
          stroke="var(--bg-primary)"
          strokeWidth="8"
          strokeDasharray={`${circumference * 0.75} ${circumference * 0.25}`}
          strokeLinecap="round"
          transform="rotate(135, 55, 60)"
        />
        {/* Value arc */}
        <circle
          cx="55" cy="60" r="40"
          fill="none"
          stroke={color}
          strokeWidth="8"
          strokeDasharray={`${(pct / 100) * circumference * 0.75} ${circumference}`}
          strokeLinecap="round"
          transform="rotate(135, 55, 60)"
          style={{ transition: 'stroke-dasharray 0.8s ease' }}
        />
        {/* Target marker */}
        {targetPct && (
          <circle
            cx="55" cy="60" r="40"
            fill="none"
            stroke="white"
            strokeWidth="3"
            strokeDasharray={`2 ${circumference - 2}`}
            strokeDashoffset={-(targetPct / 100) * circumference * 0.75}
            transform="rotate(135, 55, 60)"
            opacity={0.5}
          />
        )}
        {/* Value text */}
        <text x="55" y="58" textAnchor="middle" style={{ fontSize: 18, fontWeight: 700, fill: 'var(--text-primary)' }}>
          {typeof value === 'number' ? value.toFixed(2) : value}
        </text>
        <text x="55" y="74" textAnchor="middle" style={{ fontSize: 10, fill: 'var(--text-muted)' }}>
          {unit}
        </text>
      </svg>
      <div style={{ fontSize: 11, color: 'var(--text-secondary)', marginTop: -4 }}>{label}</div>
    </div>
  )
}

export default function PortfolioGauges() {
  return (
    <div style={{
      background: 'var(--bg-card)',
      border: '1px solid var(--border)',
      borderRadius: 16,
      padding: 24,
    }}>
      <h3 style={{ fontSize: 14, fontWeight: 600, color: 'var(--text-secondary)', marginBottom: 16 }}>
        Portfolio Health
      </h3>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
        <Gauge value={3.52} max={6} label="NIM" unit="%" color="var(--primis-green)" target={3.5} />
        <Gauge value={81} max={120} label="LDR" unit="%" color="var(--info)" target={85} />
        <Gauge value={2.5} max={10} label="Delinquency" unit="%" color="var(--warning)" target={3.0} />
      </div>
    </div>
  )
}
