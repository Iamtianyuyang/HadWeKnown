import { Box, Typography } from '@mui/material'

const STATE_COLORS = {
  motivation: { high: '#5b8a72', mid: '#b98538', low: '#c9554d' },
  confidence: { high: '#5b8a72', mid: '#b98538', low: '#c9554d' },
  fatigue: { high: '#c9554d', mid: '#b98538', low: '#5b8a72' },
  discipline_risk: { high: '#c9554d', mid: '#b98538', low: '#5b8a72' },
  teacher_trust: { high: '#5b8a72', mid: '#b98538', low: '#c9554d' },
  strategy_clarity: { high: '#5b8a72', mid: '#b98538', low: '#c9554d' },
  support_need: { high: '#c9554d', mid: '#b98538', low: '#5b8a72' },
}

const STATE_LABELS = {
  motivation: '动机',
  confidence: '信心',
  fatigue: '疲劳',
  discipline_risk: '纪律',
  teacher_trust: '信任',
  strategy_clarity: '策略',
  support_need: '支持',
}

function getColor(stateKey, value) {
  const colors = STATE_COLORS[stateKey] || { high: '#5b8a72', mid: '#b98538', low: '#c9554d' }
  const isInverted = stateKey === 'fatigue' || stateKey === 'discipline_risk' || stateKey === 'support_need'
  if (isInverted) {
    if (value > 0.7) return colors.high
    if (value > 0.4) return colors.mid
    return colors.low
  }
  if (value > 0.7) return colors.high
  if (value > 0.4) return colors.mid
  return colors.low
}

export function SoftStateGauge({ stateKey, value, size = 44, showLabel = true }) {
  const label = STATE_LABELS[stateKey] || stateKey
  const color = getColor(stateKey, value)
  const percentage = Math.round(value * 100)
  const radius = (size - 4) / 2
  const circumference = 2 * Math.PI * radius
  const offset = circumference - (value * circumference)

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 0.3 }}>
      <Box sx={{ position: 'relative', width: size, height: size }}>
        <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="#f0efec"
            strokeWidth={3}
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke={color}
            strokeWidth={3}
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            transform={`rotate(-90 ${size / 2} ${size / 2})`}
            style={{ transition: 'stroke-dashoffset 0.6s ease, stroke 0.3s ease' }}
          />
        </svg>
        <Box
          sx={{
            position: 'absolute',
            inset: 0,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <Typography sx={{ fontSize: size * 0.22, fontWeight: 700, color, lineHeight: 1 }}>
            {percentage}
          </Typography>
        </Box>
      </Box>
      {showLabel && (
        <Typography sx={{ fontSize: 10, color: '#6b645c', lineHeight: 1 }}>
          {label}
        </Typography>
      )}
    </Box>
  )
}

export function SoftStateBar({ stateKey, value, width = '100%' }) {
  const label = STATE_LABELS[stateKey] || stateKey
  const color = getColor(stateKey, value)
  const percentage = Math.round(value * 100)

  return (
    <Box sx={{ width }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.3 }}>
        <Typography sx={{ fontSize: 11, color: '#6b645c' }}>{label}</Typography>
        <Typography sx={{ fontSize: 11, fontWeight: 600, color }}>{percentage}%</Typography>
      </Box>
      <Box sx={{ width: '100%', height: 4, borderRadius: 2, bgcolor: '#f0efec', overflow: 'hidden' }}>
        <Box
          sx={{
            width: `${percentage}%`,
            height: '100%',
            borderRadius: 2,
            bgcolor: color,
            transition: 'width 0.6s ease, background-color 0.3s ease',
          }}
        />
      </Box>
    </Box>
  )
}
