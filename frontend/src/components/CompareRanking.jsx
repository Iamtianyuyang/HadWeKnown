import { useEffect, useMemo, useState } from 'react'

import { Box, Paper, Typography } from '@mui/material'

import { simulationApi } from '../api/client'
import { useMode } from '../hooks/useMode'
import { formatDelta, getMoodColor } from '../utils/format'
import { HeatmapChart } from './HeatmapChart'

export function CompareRanking({ compareData, onSelectAgent, selectedAgentId }) {
  const { isProfessional } = useMode()
  const [heatmapData, setHeatmapData] = useState(null)
  const [sortBy, setSortBy] = useState('score')

  useEffect(() => {
    simulationApi.getHeatmapData({ metric: 'mood', timeline: 'A' }).then((r) => setHeatmapData(r.data))
  }, [compareData])

  const agents = useMemo(() => {
    const list = [...(compareData?.agents || [])]
    switch (sortBy) {
      case 'mood':
        return list.sort((a, b) => (b?.mood_b || 0) - (a?.mood_a || 0))
      case 'anxiety':
        return list.sort((a, b) => (b?.anxiety_b || 0) - (a?.anxiety_a || 0))
      default:
        return list.sort((a, b) => (b?.score_b || 0) - (a?.score_a || 0))
    }
  }, [compareData, sortBy])

  const pills = [
    { key: 'score', label: '分数变化' },
    { key: 'mood', label: '情绪变化' },
    { key: 'anxiety', label: '焦虑变化' },
  ]

  return (
    <Box>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
        <Typography variant="h6" sx={{ fontWeight: 700, color: '#1a1a1a' }}>
          排名对比
        </Typography>
        <Box sx={{ display: 'flex', gap: 1 }}>
          {pills.map((p) => (
            <Box
              key={p.key}
              onClick={() => setSortBy(p.key)}
              sx={{
                px: 1.5,
                py: 0.5,
                borderRadius: 999,
                fontSize: 12,
                fontWeight: 600,
                cursor: 'pointer',
                bgcolor: sortBy === p.key ? '#1a1a1a' : 'transparent',
                color: sortBy === p.key ? '#fff' : '#6b645c',
                '&:hover': { bgcolor: sortBy === p.key ? '#1a1a1a' : '#f0efec' },
              }}
            >
              {p.label}
            </Box>
          ))}
        </Box>
      </Box>

      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
        {agents.map((agent) => {
          const delta = (agent?.score_b || 0) - (agent?.score_a || 0)
          const isSelected = selectedAgentId === agent?.id
          return (
            <Paper
              key={agent?.id}
              onClick={() => onSelectAgent?.(agent?.id)}
              sx={{
                p: 1.5,
                borderRadius: 2,
                border: isSelected ? '2px solid #d97757' : '1px solid #e8e5e0',
                bgcolor: '#fff',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: 2,
              }}
            >
              <Typography variant="body2" sx={{ fontWeight: 600, color: '#1a1a1a', minWidth: 80 }}>
                {agent?.name}
              </Typography>
              {isProfessional && heatmapData && (
                <Box sx={{ flex: 1, height: 30 }}>
                  <HeatmapChart
                    data={{
                      agents: heatmapData.agents?.filter((a) => a.id === agent?.id),
                    }}
                    metric="mood"
                  />
                </Box>
              )}
              <Typography
                variant="body2"
                sx={{
                  fontWeight: 700,
                  color: delta >= 0 ? '#5b8a72' : '#c9554d',
                  minWidth: 60,
                  textAlign: 'right',
                }}
              >
                {formatDelta(delta)}
              </Typography>
            </Paper>
          )
        })}
      </Box>
    </Box>
  )
}
