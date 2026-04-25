import { Box, Paper, Typography } from '@mui/material'

import { useMode } from '../hooks/useMode'
import { formatHours, formatMood, formatScore } from '../utils/format'
import { ScoreTimeline } from './ScoreTimeline'
import { SubjectRadarChart } from './SubjectRadarChart'

export function CompareIndividual({ compareData, selectedAgentId }) {
  const { isProfessional } = useMode()
  const agent = (compareData?.agents || []).find((a) => a?.id === selectedAgentId)

  if (!agent) {
    return (
      <Paper sx={{ p: 3, borderRadius: 3, border: '1px solid #e8e5e0', bgcolor: '#fff', textAlign: 'center' }}>
        <Typography variant="body2" sx={{ color: '#6b645c' }}>
          选择一名学生查看个体对比
        </Typography>
      </Paper>
    )
  }

  const metrics = [
    { label: '分数 A', value: formatScore(agent?.score_a), color: '#6b7fd3' },
    { label: '分数 B', value: formatScore(agent?.score_b), color: '#5b8a72' },
    { label: '情绪 A', value: formatMood(agent?.mood_a), color: '#6b7fd3' },
    { label: '情绪 B', value: formatMood(agent?.mood_b), color: '#5b8a72' },
    { label: '焦虑 A', value: formatMood(agent?.anxiety_a), color: '#6b7fd3' },
    { label: '焦虑 B', value: formatMood(agent?.anxiety_b), color: '#5b8a72' },
    { label: '睡眠 A', value: formatHours(agent?.sleep_a), color: '#6b7fd3' },
    { label: '睡眠 B', value: formatHours(agent?.sleep_b), color: '#5b8a72' },
  ]

  return (
    <Paper sx={{ p: 3, borderRadius: 3, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
      <Typography variant="h6" sx={{ fontWeight: 700, color: '#1a1a1a', mb: 2 }}>
        {agent?.name} 的 A/B 对比
      </Typography>

      <Box sx={{ display: 'grid', gridTemplateColumns: isProfessional ? '1fr 1fr' : '1fr', gap: 3 }}>
        <Box>
          <ScoreTimeline
            data={{
              timeline_a: agent?.timeline_a || [],
              timeline_b: agent?.timeline_b || [],
              rewind_day: agent?.rewind_day,
            }}
          />
        </Box>

        {isProfessional && (
          <Box>
            <SubjectRadarChart
              baseScores={agent?.subject_scores_a}
              liveScores={agent?.subject_scores_b}
            />
          </Box>
        )}
      </Box>

      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 2, mt: 2 }}>
        {metrics.map((m) => (
          <Box key={m.label} sx={{ textAlign: 'center', p: 1, borderRadius: 2, bgcolor: '#fafaf8' }}>
            <Typography variant="caption" sx={{ color: '#6b645c' }}>{m.label}</Typography>
            <Typography variant="h6" sx={{ fontWeight: 700, color: m.color }}>{m.value}</Typography>
          </Box>
        ))}
      </Box>
    </Paper>
  )
}
