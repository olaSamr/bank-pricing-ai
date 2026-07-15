import React from 'react'

const FEE_DATA = [
  { name: 'Overdraft', recommended: 28.50, cap: 40.00, utilization: 71 },
  { name: 'Monthly Maint.', recommended: 9.75, cap: 25.00, utilization: 39 },
  { name: 'Wire Transfer', recommended: 22.00, cap: 50.00, utilization: 44 },
  { name: 'ATM (OON)', recommended: 2.50, cap: 5.00, utilization: 50 },
  { name: 'NSF', recommended: 25.00, cap: 36.00, utilization: 69 },
  { name: 'Paper Statement', recommended: 3.00, cap: 10.00, utilization: 30 },
]

function FeeRow({ fee }) {
  const pct = (fee.recommended / fee.cap) * 100
  const isHigh = pct > 65

  return (
    <div style={{
      display: 'grid',
      gridTemplateColumns: '130px 80px 1fr 50px',
      alignItems: 'center',
      gap: 12,
      padding: '10px 0',
      borderBottom: '1px solid var(--border)',
    }}>
      <span style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{fee.name}</span>
      <span style={{ fontSize: 14, fontWeight: 600, color: 'var(--text-primary)' }}>
        ${fee.recommended.toFixed(2)}
      </span>
      <div style={{ position: 'relative' }}>
        <div style={{ height: 6, background: 'var(--bg-primary)', borderRadius: 3, overflow: 'hidden' }}>
          <div style={{
            height: '100%',
            width: `${pct}%`,
            background: isHigh
              ? 'linear-gradient(90deg, #84BD00, #FFB020)'
              : 'linear-gradient(90deg, #84BD00, #A3D940)',
            borderRadius: 3,
            transition: 'width 0.4s ease',
          }} />
        </div>
        {/* Cap marker */}
        <div style={{
          position: 'absolute',
          right: 0,
          top: -2,
          width: 2,
          height: 10,
          background: 'var(--danger)',
          borderRadius: 1,
          opacity: 0.6,
        }} />
      </div>
      <span style={{
        fontSize: 11,
        fontWeight: 500,
        color: isHigh ? 'var(--warning)' : 'var(--text-muted)',
        textAlign: 'right',
      }}>
        {fee.utilization}%
      </span>
    </div>
  )
}

export default function FeePanel() {
  const totalAnnual = FEE_DATA.reduce((sum, f) => sum + f.recommended * 200, 0)

  return (
    <div style={{
      background: 'var(--bg-card)',
      border: '1px solid var(--border)',
      borderRadius: 16,
      padding: 24,
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <h3 style={{ fontSize: 14, fontWeight: 600, color: 'var(--text-secondary)' }}>
          Fee Structure Optimization
        </h3>
        <div style={{ textAlign: 'right' }}>
          <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Est. Annual Revenue</div>
          <div style={{ fontSize: 16, fontWeight: 700, color: 'var(--primis-green)' }}>
            ${(totalAnnual / 1000).toFixed(0)}K
          </div>
        </div>
      </div>

      {/* Header */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: '130px 80px 1fr 50px',
        gap: 12,
        padding: '0 0 8px 0',
        borderBottom: '1px solid var(--border-light)',
      }}>
        <span style={{ fontSize: 10, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Fee</span>
        <span style={{ fontSize: 10, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Amount</span>
        <span style={{ fontSize: 10, color: 'var(--text-muted)', textTransform: 'uppercase' }}>vs Cap</span>
        <span style={{ fontSize: 10, color: 'var(--text-muted)', textTransform: 'uppercase', textAlign: 'right' }}>Util</span>
      </div>

      {FEE_DATA.map(fee => <FeeRow key={fee.name} fee={fee} />)}

      <div style={{ marginTop: 12, display: 'flex', alignItems: 'center', gap: 6 }}>
        <div style={{ width: 8, height: 2, background: 'var(--danger)', borderRadius: 1 }} />
        <span style={{ fontSize: 10, color: 'var(--text-muted)' }}>Regulatory cap</span>
      </div>
    </div>
  )
}
