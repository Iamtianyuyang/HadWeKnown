import { Box, Chip, Paper, Typography } from '@mui/material'

import { useMode } from '../hooks/useMode'
import { formatHours, formatMood, formatScore } from '../utils/format'
import { ScoreTimeline } from './ScoreTimeline'
import { SubjectRadarChart } from './SubjectRadarChart'
import { theme } from '../theme'

const t = theme.color

function CompareBar({ label, valueA, valueB, max, colorA = '#6b7fd3', colorB = '#d97757', format = (v) => v }) {
  const percentA = max > 0 ? (valueA / max) * 100 : 0
  const percentB = max > 0 ? (valueB / max) * 100 : 0
  const delta = valueB - valueA

  return (
    <Box sx={{ mb: 1.5 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
        <Typography variant="caption" sx={{ color: t.textMuted, fontWeight: 600 }}>{label}</Typography>
        <Typography variant="caption" sx={{ color: delta >= 0 ? '#5b8a72' : '#c9554d', fontWeight: 600 }}>
          {delta >= 0 ? '+' : ''}{format(delta)}
        </Typography>
      </Box>
      <Box sx={{ display: 'flex', gap: 0.5, alignItems: 'center' }}>
        <Box sx={{ flex: 1, height: 8, borderRadius: 4, bgcolor: '#f0efec', overflow: 'hidden', position: 'relative' }}>
          <Box sx={{ position: 'absolute', right: '50%', width: `${percentA / 2}%`, height: '100%', bgcolor: colorA, borderRadius: '4px 0 0 4px', transition: 'width 0.6s ease' }} />
          <Box sx={{ position: 'absolute', left: '50%', width: `${percentB / 2}%`, height: '100%', bgcolor: colorB, borderRadius: '0 4px 4px 0', transition: 'width 0.6s ease' }} />
          <Box sx={{ position: 'absolute', left: '50%', width: 1, height: '100%', bgcolor: t.border }} />
        </Box>
      </Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mt: 0.3 }}>
        <Typography sx={{ fontSize: 10, color: colorA }}>{format(valueA)}</Typography>
        <Typography sx={{ fontSize: 10, color: colorB }}>{format(valueB)}</Typography>
      </Box>
    </Box>
  )
}

export function CompareIndividual({ compareData, selectedAgentId }) {
  const { isProfessional } = useMode()
  const agent = (compareData?.agents || []).find((a) => a?.id === selectedAgentId)

  if (!agent) {
    return (
      <Paper sx={{ p: 3, borderRadius: 3, border: `1px solid ${t.border}`, bgcolor: '#fff', textAlign: 'center' }}>
        <Typography variant="body2" sx={{ color: t.textMuted }}>
          选择一名学生查看个体对比
        </Typography>
      </Paper>
    )
  }

  const scoreDelta = (agent?.score_b || 0) - (agent?.score_a || 0)
  const moodDelta = (agent?.mood_b || 0) - (agent?.mood_a || 0)
  const anxietyDelta = (agent?.anxiety_b || 0) - (agent?.anxiety_a || 0)
  const sleepDelta = (agent?.sleep_b || 0) - (agent?.sleep_a || 0)

  const metrics = [
    { label: '分数 A', value: formatScore(agent?.score_a), color: '#6b7fd3' },
    { label: '分数 B', value: formatScore(agent?.score_b), color: '#d97757' },
    { label: '情绪 A', value: formatMood(agent?.mood_a), color: '#6b7fd3' },
    { label: '情绪 B', value: formatMood(agent?.mood_b), color: '#d97757' },
    { label: '焦虑 A', value: formatMood(agent?.anxiety_a), color: '#6b7fd3' },
    { label: '焦虑 B', value: formatMood(agent?.anxiety_b), color: '#d97757' },
    { label: '睡眠 A', value: formatHours(agent?.sleep_a), color: '#6b7fd3' },
    { label: '睡眠 B', value: formatHours(agent?.sleep_b), color: '#d97757' },
  ]

  return (
    <Paper sx={{ p: 3, borderRadius: 3, border: `1px solid ${t.border}`, bgcolor: '#fff' }}>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
        <Typography variant="h6" sx={{ fontWeight: 700, color: t.text }}>
          {agent?.name} 的 A/B 对比
        </Typography>
        <Box sx={{ display: 'flex', gap: 1 }}>
          <Chip
            label={`分数 ${scoreDelta >= 0 ? '+' : ''}${formatScore(scoreDelta)}`}
            size="small"
            sx={{
              bgcolor: scoreDelta >= 0 ? '#e8f5e9' : '#ffebee',
              color: scoreDelta >= 0 ? '#2e7d32' : '#c62828',
              fontWeight: 600,
            }}
          />
          <Chip
            label={`情绪 ${moodDelta >= 0 ? '+' : ''}${moodDelta.toFixed(2)}`}
            size="small"
            sx={{
              bgcolor: moodDelta >= 0 ? '#e8f5e9' : '#ffebee',
              color: moodDelta >= 0 ? '#2e7d32' : '#c62828',
              fontWeight: 600,
            }}
          />
        </Box>
      </Box>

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

      {/* 对比条形图 */}
      <Paper sx={{ p: 2, borderRadius: 2, border: `1px solid ${t.border}`, mt: 2, bgcolor: '#fafaf8' }}>
        <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 2, color: t.text }}>指标对比</Typography>
        <Box sx={{ display: 'flex', gap: 2 }}>
          <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', gap: 0.5, mb: 1 }}>
            <Box sx={{ width: 8, height: 8, borderRadius: '50%', bgcolor: '#6b7fd3' }} />
            <Typography sx={{ fontSize: 11, color: '#6b7fd3' }}>Timeline A</Typography>
          </Box>
          <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', gap: 0.5, mb: 1 }}>
            <Box sx={{ width: 8, height: 8, borderRadius: '50%', bgcolor: '#d97757' }} />
            <Typography sx={{ fontSize: 11, color: '#d97757' }}>Timeline B</Typography>
          </Box>
        </Box>
        <CompareBar label="分数" valueA={agent?.score_a || 0} valueB={agent?.score_b || 0} max={750} format={(v) => formatScore(v)} />
        <CompareBar label="情绪" valueA={agent?.mood_a || 0} valueB={agent?.mood_b || 0} max={1} format={(v) => v.toFixed(2)} />
        <CompareBar label="焦虑" valueA={agent?.anxiety_a || 0} valueB={agent?.anxiety_b || 0} max={1} format={(v) => v.toFixed(2)} />
        <CompareBar label="睡眠" valueA={agent?.sleep_a || 0} valueB={agent?.sleep_b || 0} max={10} format={(v) => `${v.toFixed(1)}h`} />
      </Paper>

      {/* 数值卡片 */}
      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 2, mt: 2 }}>
        {metrics.map((m) => (
          <Box key={m.label} sx={{ textAlign: 'center', p: 1, borderRadius: 2, bgcolor: '#fafaf8', border: `1px solid ${t.border}` }}>
            <Typography variant="caption" sx={{ color: t.textMuted }}>{m.label}</Typography>
            <Typography variant="h6" sx={{ fontWeight: 700, color: m.color }}>{m.value}</Typography>
          </Box>
        ))}
      </Box>
    </Paper>
  )
}
