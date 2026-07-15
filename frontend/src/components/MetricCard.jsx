import React from 'react'

export default function MetricCard({ title, value, subtitle, trend, icon: Icon, accent = false }) {
  return (
    <div style={{
      background: accent ? 'linear-gradient(135deg, rgba(132,189,0,0.12) 0%, var(--bg-card) 100%)' : 'var(--bg-card)',
      border: `1px solid ${accent ? 'rgba(132,189,0,0.3)' : 'var(--border)'}`,
      borderRadius: 16,
      padding: '24px 20px',
      transition: 'all 0.2s ease',
      cursor: 'default',
      position: 'relative',
      overflow: 'hidden',
    }}
    onMouseEnter={e => {
      e.currentTarget.style.transform = 'translateY(-2px)'
      e.currentTarget.style.boxShadow = accent ? 'var(--shadow-green)' : 'var(--shadow-md)'
    }}
    onMouseLeave={e => {
      e.currentTarget.style.transform = 'translateY(0)'
      e.currentTarget.style.boxShadow = 'none'
    }}
    >
      {accent && (
        <div style={{
          position: 'absolute',
          top: -20,
          right: -20,
          width: 80,
          height: 80,
          borderRadius: '50%',
          background: 'rgba(132,189,0,0.08)',
        }} />
      )}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 12 }}>
        <span style={{ fontSize: 12, fontWeight: 500, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
          {title}
        </span>
        {Icon && <Icon size={18} style={{ color: accent ? 'var(--primis-green)' : 'var(--text-muted)' }} />}
      </div>
      <div style={{ fontSize: 28, fontWeight: 700, color: 'var(--text-primary)', marginBottom: 4 }}>
        {value}
      </div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
        {trend && (
          <span style={{
            fontSize: 12,
            fontWeight: 600,
            color: trend > 0 ? 'var(--success)' : 'var(--danger)',
            background: trend > 0 ? 'rgba(132,189,0,0.12)' : 'rgba(255,77,106,0.12)',
            padding: '2px 6px',
            borderRadius: 4,
          }}>
            {trend > 0 ? '+' : ''}{trend}%
          </span>
        )}
        {subtitle && <span style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{subtitle}</span>}
      </div>
    </div>
  )
}
