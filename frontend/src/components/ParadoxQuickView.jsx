import { Box, Chip, Paper, Typography } from '@mui/material'

import { useMode } from '../hooks/useMode'
import { getTierColor, getTierLabel } from '../utils/format'

export function ParadoxQuickView({ compareData, onGoTimeline }) {
  const { isProfessional } = useMode()
  const agents = (compareData?.agents || []).filter((a) => a?.is_paradox)

  if (agents.length === 0) return null

  return (
    <Box>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
        <Typography variant="h6" sx={{ fontWeight: 700, color: '#1a1a1a' }}>
          悖论案例
        </Typography>
        <Typography
          variant="body2"
          sx={{ color: '#d97757', cursor: 'pointer', fontWeight: 600 }}
          onClick={onGoTimeline}
        >
          前往时间线 →
        </Typography>
      </Box>
      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 2 }}>
        {agents.slice(0, 4).map((agent) => {
          const tierA = getTierLabel(agent?.score_a)
          const tierB = getTierLabel(agent?.score_b)
          return (
            <Paper
              key={agent?.id}
              sx={{
                p: 2,
                borderRadius: 3,
                border: '1px solid #e8e5e0',
                bgcolor: '#fff',
              }}
            >
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mb: 1 }}>
                <Box
                  sx={{
                    width: 32,
                    height: 32,
                    borderRadius: '50%',
                    bgcolor: '#f0efec',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontWeight: 700,
                    fontSize: 12,
                  }}
                >
                  {agent?.name?.charAt(0)}
                </Box>
                <Typography variant="body2" sx={{ fontWeight: 600, color: '#1a1a1a' }}>
                  {agent?.name}
                </Typography>
                <Box sx={{ flex: 1 }} />
                <Chip label={`A ${tierA}`} size="small" sx={{ bgcolor: getTierColor(tierA) + '18', color: getTierColor(tierA) }} />
                <Typography variant="body2" sx={{ color: '#6b645c' }}>→</Typography>
                <Chip label={`B ${tierB}`} size="small" sx={{ bgcolor: getTierColor(tierB) + '18', color: getTierColor(tierB) }} />
              </Box>
              <Typography variant="body2" sx={{ color: '#6b645c' }}>
                {agent?.description || '该学生在 A/B 时间线中呈现出悖论性变化轨迹。'}
              </Typography>
              {isProfessional && agent?.analysis && (
                <Typography variant="caption" sx={{ color: '#1a1a1a', mt: 1, display: 'block' }}>
                  {agent.analysis}
                </Typography>
              )}
            </Paper>
          )
        })}
      </Box>
    </Box>
  )
}
