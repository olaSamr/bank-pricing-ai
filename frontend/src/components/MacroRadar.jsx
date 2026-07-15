import React from 'react'
import { RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer } from 'recharts'

export default function MacroRadar({ marketData }) {
  const macro = marketData?.macro || {}

  const data = [
    { metric: 'Inflation', value: (macro.inflation || 0.032) * 100 * 1.5, fullMark: 10 },
    { metric: 'Unemployment', value: (macro.unemployment || 0.038) * 100 * 2, fullMark: 10 },
    { metric: 'GDP Growth', value: (macro.gdp_growth || 0.021) * 100 * 3, fullMark: 10 },
    { metric: 'Confidence', value: (macro.consumer_confidence || 102) / 15, fullMark: 10 },
    { metric: 'Housing', value: (macro.housing_index || 310) / 60, fullMark: 10 },
    { metric: 'Volatility', value: (macro.vix || 18) / 8, fullMark: 10 },
  ]

  return (
    <div style={{
      background: 'var(--bg-card)',
      border: '1px solid var(--border)',
      borderRadius: 16,
      padding: 24,
    }}>
      <h3 style={{ fontSize: 14, fontWeight: 600, color: 'var(--text-secondary)', marginBottom: 8 }}>
        Macro Environment
      </h3>
      <ResponsiveContainer width="100%" height={220}>
        <RadarChart data={data}>
          <PolarGrid stroke="var(--border)" />
          <PolarAngleAxis
            dataKey="metric"
            tick={{ fontSize: 10, fill: 'var(--text-muted)' }}
          />
          <PolarRadiusAxis
            angle={90}
            domain={[0, 10]}
            tick={false}
            axisLine={false}
          />
          <Radar
            name="Current"
            dataKey="value"
            stroke="#84BD00"
            fill="#84BD00"
            fillOpacity={0.2}
            strokeWidth={2}
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  )
}
