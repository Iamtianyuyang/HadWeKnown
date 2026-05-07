import { Box, Chip, Paper, Typography } from '@mui/material'

import { useMode } from '../hooks/useMode'
import { formatScore, getMoodColor, getTierColor, getTierLabel } from '../utils/format'
import { band } from '../utils/studentState'
import { SoftStateGauge } from './SoftStateGauge'

export function StudentCard({ agent, selected, onClick }) {
  const { isProfessional } = useMode()
  const name = agent?.name || agent?.id || '未知'
  const archetype = agent?.archetype || ''
  const score = agent?.score ?? 0
  const mood = agent?.mood ?? 0
  const delta = agent?.score_delta ?? 0
  const tier = getTierLabel(score)
  const tierColor = getTierColor(tier)
  const isAnomaly = Boolean(agent?.cheating_result) || mood < 0.3

  return (
    <Paper
      onClick={() => onClick?.(agent)}
      sx={{
        p: 2,
        borderRadius: 3,
        border: selected ? '2px solid #d97757' : '1px solid #e8e5e0',
        borderLeft: isAnomaly ? '4px solid #c9554d' : undefined,
        bgcolor: '#fff',
        cursor: 'pointer',
        transition: 'transform 0.15s ease',
        '&:hover': { transform: 'translateY(-2px)' },
      }}
    >
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mb: 1 }}>
        <Box
          sx={{
            width: 40,
            height: 40,
            borderRadius: '50%',
            bgcolor: '#f0efec',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontWeight: 700,
            fontSize: 14,
            color: '#1a1a1a',
          }}
        >
          {name.charAt(0)}
        </Box>
        <Box sx={{ flex: 1 }}>
          <Typography variant="body1" sx={{ fontWeight: 600, color: '#1a1a1a', lineHeight: 1.2 }}>
            {name}
          </Typography>
          <Typography variant="caption" sx={{ color: '#6b645c' }}>
            {archetype}
          </Typography>
        </Box>
        <Chip
          label={tier}
          size="small"
          sx={{
            bgcolor: tierColor + '18',
            color: tierColor,
            fontWeight: 700,
            borderRadius: 1,
          }}
        />
      </Box>

      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 1 }}>
        <Typography variant="h6" sx={{ fontWeight: 700, color: '#1a1a1a' }}>
          {formatScore(score)}
        </Typography>
        <Typography variant="body2" sx={{ color: delta >= 0 ? '#5b8a72' : '#c9554d', fontWeight: 600 }}>
          {delta >= 0 ? '+' : ''}{formatScore(delta)}
        </Typography>
      </Box>

      <Box sx={{ width: '100%', height: 6, borderRadius: 3, bgcolor: '#f0efec', overflow: 'hidden' }}>
        <Box
          sx={{
            width: `${Math.max(0, Math.min(1, mood)) * 100}%`,
            height: '100%',
            bgcolor: getMoodColor(mood),
            borderRadius: 3,
          }}
        />
      </Box>

      <Box sx={{ display: 'flex', justifyContent: 'space-around', mt: 1 }}>
        <SoftStateGauge stateKey="motivation" value={agent?.motivation || 0} size={36} />
        <SoftStateGauge stateKey="confidence" value={agent?.confidence || 0} size={36} />
        <SoftStateGauge stateKey="strategy_clarity" value={agent?.strategy_clarity || 0} size={36} />
      </Box>

      {isAnomaly && (
        <Typography variant="caption" sx={{ color: '#c9554d', mt: 0.5, display: 'block' }}>
          {agent?.cheating_result ? '作弊检测' : '情绪低落'}
        </Typography>
      )}

      {isProfessional && (
        <Box sx={{ mt: 1, display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
          {(agent?.weak_subjects || []).map((s) => (
            <Chip key={s} label={s} size="small" sx={{ bgcolor: '#ffebee', color: '#c62828', fontSize: 10 }} />
          ))}
        </Box>
      )}
    </Paper>
  )
}
