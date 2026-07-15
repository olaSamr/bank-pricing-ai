import React, { useState } from 'react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import { AlertTriangle, TrendingDown, TrendingUp } from 'lucide-react'

export default function ScenarioPanel() {
  const [fedChange, setFedChange] = useState(0)
  const [unemploymentShock, setUnemploymentShock] = useState(0)
  const [horizon, setHorizon] = useState(180)
  const [results, setResults] = useState(null)

  const runScenario = () => {
    const days = Array.from({ length: horizon }, (_, i) => i)
    const nims = days.map(d => 3.5 - (fedChange / 100) * (d / horizon) + (Math.random() - 0.5) * 0.05)
    const delinq = days.map(d => 2.5 + unemploymentShock * 0.5 * (d / horizon))

    setResults({
      nims,
      delinq,
      days,
      impact: -(fedChange * 2000 + unemploymentShock * 50000),
      stressScore: Math.abs(fedChange) / 25 + unemploymentShock * 2,
    })
  }

  return (
    <div style={{
      background: 'var(--bg-card)',
      border: '1px solid var(--border)',
      borderRadius: 16,
      padding: 24,
    }}>
      <h3 style={{ fontSize: 14, fontWeight: 600, color: 'var(--text-secondary)', marginBottom: 20 }}>
        Stress Testing & Scenario Analysis
      </h3>

      {/* Controls */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16, marginBottom: 20 }}>
        <div>
          <label style={{ fontSize: 11, color: 'var(--text-muted)', display: 'block', marginBottom: 6 }}>
            Fed Rate Change (bp)
          </label>
          <input
            type="range" min={-200} max={200} step={25} value={fedChange}
            onChange={e => setFedChange(Number(e.target.value))}
            style={{ width: '100%', accentColor: 'var(--primis-green)' }}
          />
          <span style={{ fontSize: 12, color: 'var(--text-primary)', fontWeight: 600 }}>{fedChange}bp</span>
        </div>
        <div>
          <label style={{ fontSize: 11, color: 'var(--text-muted)', display: 'block', marginBottom: 6 }}>
            Unemployment Shock (pp)
          </label>
          <input
            type="range" min={0} max={5} step={0.5} value={unemploymentShock}
            onChange={e => setUnemploymentShock(Number(e.target.value))}
            style={{ width: '100%', accentColor: 'var(--primis-green)' }}
          />
          <span style={{ fontSize: 12, color: 'var(--text-primary)', fontWeight: 600 }}>{unemploymentShock}pp</span>
        </div>
        <div>
          <label style={{ fontSize: 11, color: 'var(--text-muted)', display: 'block', marginBottom: 6 }}>
            Horizon (days)
          </label>
          <input
            type="range" min={30} max={504} step={30} value={horizon}
            onChange={e => setHorizon(Number(e.target.value))}
            style={{ width: '100%', accentColor: 'var(--primis-green)' }}
          />
          <span style={{ fontSize: 12, color: 'var(--text-primary)', fontWeight: 600 }}>{horizon}d</span>
        </div>
      </div>

      <button
        onClick={runScenario}
        style={{
          background: 'var(--primis-green)',
          color: '#0F1118',
          border: 'none',
          borderRadius: 8,
          padding: '10px 24px',
          fontSize: 13,
          fontWeight: 600,
          cursor: 'pointer',
          transition: 'all 0.15s ease',
          marginBottom: 20,
        }}
        onMouseEnter={e => e.currentTarget.style.background = 'var(--primis-green-light)'}
        onMouseLeave={e => e.currentTarget.style.background = 'var(--primis-green)'}
      >
        Run Scenario
      </button>

      {results && (
        <>
          {/* Impact Summary */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12, marginBottom: 20 }}>
            <div style={{
              background: 'var(--bg-primary)',
              borderRadius: 8,
              padding: '12px 14px',
              border: '1px solid var(--border)',
            }}>
              <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 4 }}>P&L Impact</div>
              <div style={{ fontSize: 16, fontWeight: 700, color: results.impact > 0 ? 'var(--success)' : 'var(--danger)' }}>
                ${(results.impact / 1000).toFixed(0)}K
              </div>
            </div>
            <div style={{
              background: 'var(--bg-primary)',
              borderRadius: 8,
              padding: '12px 14px',
              border: '1px solid var(--border)',
            }}>
              <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 4 }}>Peak Delinquency</div>
              <div style={{ fontSize: 16, fontWeight: 700, color: 'var(--warning)' }}>
                {results.delinq[results.delinq.length - 1].toFixed(2)}%
              </div>
            </div>
            <div style={{
              background: 'var(--bg-primary)',
              borderRadius: 8,
              padding: '12px 14px',
              border: `1px solid ${results.stressScore > 5 ? 'rgba(255,77,106,0.3)' : 'var(--border)'}`,
            }}>
              <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 4 }}>Stress Score</div>
              <div style={{
                fontSize: 16,
                fontWeight: 700,
                color: results.stressScore > 5 ? 'var(--danger)' : results.stressScore > 3 ? 'var(--warning)' : 'var(--success)',
              }}>
                {results.stressScore.toFixed(1)} / 10
              </div>
            </div>
          </div>

          {/* Chart */}
          <ResponsiveContainer width="100%" height={180}>
            <LineChart data={results.days.map((d, i) => ({
              day: d,
              nim: results.nims[i],
              delinq: results.delinq[i],
            }))} margin={{ top: 5, right: 10, left: -10, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
              <XAxis dataKey="day" tick={{ fontSize: 10, fill: 'var(--text-muted)' }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 10, fill: 'var(--text-muted)' }} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: 8, fontSize: 11 }}
                labelStyle={{ color: 'var(--text-muted)' }}
              />
              <Line type="monotone" dataKey="nim" stroke="#84BD00" strokeWidth={2} dot={false} name="NIM (%)" />
              <Line type="monotone" dataKey="delinq" stroke="#FF4D6A" strokeWidth={2} dot={false} name="Delinquency (%)" />
            </LineChart>
          </ResponsiveContainer>
        </>
      )}
    </div>
  )
}
