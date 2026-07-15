import React from 'react'
import { BarChart3, TrendingUp, Wallet, Shield, Activity, Settings } from 'lucide-react'
import PrimisLogo from './PrimisLogo'

const NAV_ITEMS = [
  { id: 'overview', label: 'Overview', icon: BarChart3 },
  { id: 'loans', label: 'Loan Pricing', icon: TrendingUp },
  { id: 'deposits', label: 'Deposits', icon: Wallet },
  { id: 'fees', label: 'Fee Engine', icon: Shield },
  { id: 'scenarios', label: 'Scenarios', icon: Activity },
]

export default function Sidebar({ active, onNavigate }) {
  return (
    <aside style={{
      width: 240,
      height: '100vh',
      position: 'fixed',
      left: 0,
      top: 0,
      background: 'var(--bg-secondary)',
      borderRight: '1px solid var(--border)',
      display: 'flex',
      flexDirection: 'column',
      padding: '24px 16px',
      zIndex: 100,
    }}>
      {/* Logo */}
      <div style={{ marginBottom: 32, paddingLeft: 8 }}>
        <PrimisLogo size="md" />
      </div>

      {/* Badge */}
      <div style={{
        background: 'rgba(132,189,0,0.08)',
        border: '1px solid rgba(132,189,0,0.2)',
        borderRadius: 8,
        padding: '10px 12px',
        marginBottom: 24,
      }}>
        <div style={{ fontSize: 10, color: 'var(--primis-green)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
          AI Pricing Platform
        </div>
        <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 2 }}>
          PPO Multi-Agent System
        </div>
      </div>

      {/* Navigation */}
      <nav style={{ flex: 1 }}>
        {NAV_ITEMS.map(item => {
          const Icon = item.icon
          const isActive = active === item.id
          return (
            <button
              key={item.id}
              onClick={() => onNavigate(item.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                width: '100%',
                padding: '10px 12px',
                marginBottom: 4,
                background: isActive ? 'rgba(132,189,0,0.12)' : 'transparent',
                border: 'none',
                borderRadius: 8,
                cursor: 'pointer',
                color: isActive ? 'var(--primis-green)' : 'var(--text-secondary)',
                fontSize: 13,
                fontWeight: isActive ? 600 : 400,
                textAlign: 'left',
                transition: 'all 0.15s ease',
              }}
              onMouseEnter={e => {
                if (!isActive) e.currentTarget.style.background = 'rgba(255,255,255,0.03)'
              }}
              onMouseLeave={e => {
                if (!isActive) e.currentTarget.style.background = 'transparent'
              }}
            >
              <Icon size={16} />
              {item.label}
              {isActive && (
                <div style={{
                  marginLeft: 'auto',
                  width: 4,
                  height: 4,
                  borderRadius: '50%',
                  background: 'var(--primis-green)',
                }} />
              )}
            </button>
          )
        })}
      </nav>

      {/* Footer */}
      <div style={{
        borderTop: '1px solid var(--border)',
        paddingTop: 16,
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '8px 12px' }}>
          <div style={{
            width: 8,
            height: 8,
            borderRadius: '50%',
            background: 'var(--primis-green)',
            boxShadow: '0 0 6px var(--primis-green)',
          }} />
          <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>3 Agents Online</span>
        </div>
        <div style={{ padding: '4px 12px', fontSize: 10, color: 'var(--text-muted)' }}>
          Model: PPO + Attention
        </div>
      </div>
    </aside>
  )
}
