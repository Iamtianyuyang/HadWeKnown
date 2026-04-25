import { Box, Paper, Typography } from '@mui/material'

import { getTierColor } from '../utils/format'

export function SankeyFlow({ data }) {
  const flows = data?.flows || []
  const tierCounts = data?.tier_counts || { A: {}, B: {} }

  const tiers = ['S', 'A', 'B', 'C', 'D', 'F']
  const leftCounts = tiers.map((t) => tierCounts.A?.[t] || 0)
  const rightCounts = tiers.map((t) => tierCounts.B?.[t] || 0)
  const maxCount = Math.max(...leftCounts, ...rightCounts, 1)

  const leftX = 80
  const rightX = 420
  const barWidth = 24
  const barGap = 48
  const startY = 40

  return (
    <Paper sx={{ p: 2, borderRadius: 3, border: '1px solid #e8e5e0', bgcolor: '#fff', overflow: 'hidden' }}>
      <Typography variant="subtitle2" sx={{ fontWeight: 600, color: '#1a1a1a', mb: 2 }}>
        档位流向 A → B
      </Typography>
      <Box sx={{ overflowX: 'auto' }}>
        <svg width={520} height={360}>
          {/* Left bars (A) */}
          {tiers.map((tier, i) => {
            const h = (leftCounts[i] / maxCount) * 200
            const y = startY + i * barGap + (200 - h) / 2
            return (
              <g key={`left-${tier}`}>
                <rect x={leftX - barWidth} y={y} width={barWidth} height={h} rx={4} fill={getTierColor(tier)} opacity={0.7} />
                <text x={leftX - barWidth - 8} y={y + h / 2 + 4} fontSize={12} fill="#1a1a1a" textAnchor="end">{tier}</text>
                <text x={leftX - barWidth - 8} y={y + h / 2 + 18} fontSize={10} fill="#6b645c" textAnchor="end">{leftCounts[i]}</text>
              </g>
            )
          })}

          {/* Right bars (B) */}
          {tiers.map((tier, i) => {
            const h = (rightCounts[i] / maxCount) * 200
            const y = startY + i * barGap + (200 - h) / 2
            return (
              <g key={`right-${tier}`}>
                <rect x={rightX} y={y} width={barWidth} height={h} rx={4} fill={getTierColor(tier)} opacity={0.7} />
                <text x={rightX + barWidth + 8} y={y + h / 2 + 4} fontSize={12} fill="#1a1a1a">{tier}</text>
                <text x={rightX + barWidth + 8} y={y + h / 2 + 18} fontSize={10} fill="#6b645c">{rightCounts[i]}</text>
              </g>
            )
          })}

          {/* Flow lines */}
          {flows.slice(0, 30).map((flow, idx) => {
            const fromIdx = tiers.indexOf(flow.from_tier)
            const toIdx = tiers.indexOf(flow.to_tier)
            if (fromIdx < 0 || toIdx < 0) return null
            const fromH = (leftCounts[fromIdx] / maxCount) * 200
            const toH = (rightCounts[toIdx] / maxCount) * 200
            const fromY = startY + fromIdx * barGap + (200 - fromH) / 2 + (idx % 5) * (fromH / 5)
            const toY = startY + toIdx * barGap + (200 - toH) / 2 + (idx % 5) * (toH / 5)
            const color = flow.to_tier > flow.from_tier ? '#c9554d' : flow.to_tier < flow.from_tier ? '#5b8a72' : '#9e9e9e'
            return (
              <path
                key={idx}
                d={`M ${leftX} ${fromY} C ${leftX + 80} ${fromY}, ${rightX - 80} ${toY}, ${rightX} ${toY}`}
                fill="none"
                stroke={color}
                strokeWidth={1.5}
                opacity={0.5}
              />
            )
          })}
        </svg>
      </Box>
    </Paper>
  )
}
