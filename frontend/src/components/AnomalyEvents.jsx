import { useState } from 'react'

import { Box, Chip, Paper, Typography } from '@mui/material'

import { useMode } from '../hooks/useMode'

export function AnomalyEvents({ agents }) {
  const { isProfessional } = useMode()
  const [expanded, setExpanded] = useState(null)

  const anomalies = (agents || [])
    .filter((a) => Boolean(a?.cheating_result) || (a?.mood || 1) < 0.3)
    .map((a) => ({
      id: a.id,
      name: a.name,
      type: a.cheating_result ? 'cheating' : 'low_mood',
      day: a.day,
      description: a.cheating_result
        ? `检测到异常行为：${JSON.stringify(a.cheating_result)}`
        : `情绪低落：${a.mood?.toFixed(2)}`,
      severity: a.cheating_result ? 'high' : 'medium',
    }))

  if (anomalies.length === 0) return null

  return (
    <Box>
      <Typography variant="h6" sx={{ fontWeight: 700, color: '#1a1a1a', mb: 2 }}>
        异常事件
      </Typography>
      <Box sx={{ display: 'flex', gap: 2, overflowX: 'auto', pb: 1 }}>
        {anomalies.map((item) => (
          <Paper
            key={item.id}
            onClick={() => setExpanded(expanded === item.id ? null : item.id)}
            sx={{
              minWidth: 240,
              p: 2,
              borderRadius: 3,
              border: '1px solid #e8e5e0',
              borderLeft: item.severity === 'high' ? '4px solid #c9554d' : '4px solid #b98538',
              bgcolor: '#fff',
              cursor: 'pointer',
              flexShrink: 0,
            }}
          >
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
              <Typography variant="body2" sx={{ fontWeight: 700, color: '#1a1a1a' }}>
                {item.name}
              </Typography>
              <Chip
                label={item.type === 'cheating' ? '作弊' : '情绪低落'}
                size="small"
                sx={{
                  bgcolor: item.type === 'cheating' ? '#ffebee' : '#fff3e0',
                  color: item.type === 'cheating' ? '#c62828' : '#e65100',
                  fontSize: 10,
                }}
              />
            </Box>
            <Typography variant="caption" sx={{ color: '#6b645c' }}>
              Day {item.day}
            </Typography>
            {expanded === item.id && (
              <Typography variant="body2" sx={{ color: '#1a1a1a', mt: 1 }}>
                {item.description}
              </Typography>
            )}
          </Paper>
        ))}
      </Box>
    </Box>
  )
}
