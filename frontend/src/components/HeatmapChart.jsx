import { useMemo } from 'react'

import { Box, Paper, Tooltip, Typography } from '@mui/material'

export function HeatmapChart({ data, metric = 'mood' }) {
  const { agents, minVal, maxVal } = useMemo(() => {
    const agents = data?.agents || []
    let minVal = Infinity
    let maxVal = -Infinity
    agents.forEach((a) => {
      ;(a.values || []).forEach((v) => {
        minVal = Math.min(minVal, v)
        maxVal = Math.max(maxVal, v)
      })
    })
    if (!isFinite(minVal)) { minVal = 0; maxVal = 1 }
    return { agents, minVal, maxVal }
  }, [data])

  const getColor = (value) => {
    if (maxVal === minVal) return '#e8e5e0'
    const t = (value - minVal) / (maxVal - minVal)
    // red (low) -> gray (mid) -> green (high)
    if (t < 0.5) {
      const s = t * 2
      const r = Math.round(201 + (232 - 201) * s)
      const g = Math.round(85 + (229 - 85) * s)
      const b = Math.round(77 + (224 - 77) * s)
      return `rgb(${r},${g},${b})`
    }
    const s = (t - 0.5) * 2
    const r = Math.round(232 + (91 - 232) * s)
    const g = Math.round(229 + (138 - 229) * s)
    const b = Math.round(224 + (114 - 224) * s)
    return `rgb(${r},${g},${b})`
  }

  const maxDays = Math.max(...agents.map((a) => (a.values || []).length), 1)

  return (
    <Box>
      <Typography variant="subtitle2" sx={{ fontWeight: 600, color: '#1a1a1a', mb: 1 }}>
        {metric === 'mood' ? '情绪' : metric} 热力图
      </Typography>
      <Box sx={{ overflowX: 'auto' }}>
        <svg width={Math.max(600, maxDays * 24 + 120)} height={agents.length * 28 + 30}>
          {/* Legend */}
          <defs>
            <linearGradient id="heatLegend" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor="#c9554d" />
              <stop offset="50%" stopColor="#e8e5e0" />
              <stop offset="100%" stopColor="#5b8a72" />
            </linearGradient>
          </defs>
          <rect x={120} y={0} width={200} height={12} fill="url(#heatLegend)" rx={2} />
          <text x={120} y={26} fontSize={10} fill="#6b645c">{minVal.toFixed(1)}</text>
          <text x={320} y={26} fontSize={10} fill="#6b645c" textAnchor="end">{maxVal.toFixed(1)}</text>

          {/* Grid */}
          {agents.map((agent, ri) => (
            <g key={agent.id} transform={`translate(0, ${ri * 28 + 30})`}>
              <text x={110} y={18} fontSize={11} fill="#1a1a1a" textAnchor="end">
                {agent.name}
              </text>
              {(agent.values || []).map((v, ci) => (
                <Tooltip key={ci} title={`${agent.name} · Day ${ci + 1} · ${v.toFixed(2)}`}>
                  <rect
                    x={120 + ci * 24}
                    y={2}
                    width={22}
                    height={22}
                    rx={3}
                    fill={getColor(v)}
                  />
                </Tooltip>
              ))}
            </g>
          ))}
        </svg>
      </Box>
    </Box>
  )
}
