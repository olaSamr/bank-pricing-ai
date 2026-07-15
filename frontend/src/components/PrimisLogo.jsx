import React from 'react'

export default function PrimisLogo({ size = 'md' }) {
  const sizes = {
    sm: { height: 28, fontSize: 16, wordmark: 12 },
    md: { height: 38, fontSize: 20, wordmark: 15 },
    lg: { height: 52, fontSize: 28, wordmark: 20 },
  }
  const s = sizes[size] || sizes.md

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
      <svg width={s.height} height={s.height} viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg">
        {/* Shield / badge shape */}
        <rect width="40" height="40" rx="8" fill="#84BD00" />
        <path
          d="M12 10h10c3.3 0 6 2.7 6 6s-2.7 6-6 6h-6v8h-4V10zm4 8h6c1.1 0 2-.9 2-2s-.9-2-2-2h-6v4z"
          fill="white"
        />
      </svg>
      <span style={{
        fontSize: s.wordmark,
        fontWeight: 700,
        letterSpacing: '0.08em',
        color: '#F8F9FA',
      }}>
        PRIMIS
      </span>
      <span style={{
        fontSize: s.wordmark * 0.7,
        fontWeight: 400,
        color: '#84BD00',
        marginLeft: -4,
        opacity: 0.9,
      }}>
        BANK
      </span>
    </div>
  )
}
