import { Box, Chip, LinearProgress, Paper, Typography } from '@mui/material'

import { useMode } from '../hooks/useMode'
import { formatDelta, formatMood, formatScore, getMoodColor } from '../utils/format'

export function HeroCard({ daySummary, events, agents }) {
  const { isProfessional } = useMode()
  const day = daySummary?.day ?? 0
  const timeline = daySummary?.timeline || 'A'

  const examEvents = (events || []).filter((e) => e.name?.includes('考试') || e.name?.includes('exam'))
  const sportEvents = (events || []).filter((e) => e.name?.includes('跑步') || e.name?.includes('run') || e.name?.includes('运动'))

  const avgScore = daySummary?.avg_score ?? 0
  const scoreSpread = daySummary?.score_spread ?? 0
  const avgMood = daySummary?.avg_mood ?? 0
  const anomalyCount = daySummary?.anomaly_count ?? 0

  const metrics = [
    { label: '学生数', value: agents?.length || 0, sub: `Timeline ${timeline}` },
    { label: '平均分', value: formatScore(avgScore), sub: `分差 ${formatScore(scoreSpread)}`, delta: scoreSpread },
    { label: '平均情绪', value: formatMood(avgMood), sub: '情绪指数', color: getMoodColor(avgMood) },
    { label: '异常', value: anomalyCount, sub: '需关注行为' },
  ]

  return (
    <Paper
      sx={{
        p: 3,
        borderRadius: 4,
        border: '1px solid #e8e5e0',
        bgcolor: '#fff',
      }}
    >
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
        <Typography variant="h4" sx={{ fontWeight: 700, color: '#1a1a1a' }}>
          Day {day}
        </Typography>
        <Typography variant="body1" sx={{ color: '#6b645c' }}>
          · Timeline {timeline}
        </Typography>
        <Box sx={{ flex: 1 }} />
        {examEvents.map((e) => (
          <Chip key={e.name} label={e.name} size="small" sx={{ bgcolor: '#fff3e0', color: '#e65100' }} />
        ))}
        {sportEvents.map((e) => (
          <Chip key={e.name} label={e.name} size="small" sx={{ bgcolor: '#e8f5e9', color: '#2e7d32' }} />
        ))}
      </Box>

      {isProfessional && (
        <Box sx={{ mb: 2 }}>
          <LinearProgress
            variant="determinate"
            value={Math.min((day / 365) * 100, 100)}
            sx={{ height: 6, borderRadius: 3, bgcolor: '#f0efec' }}
          />
          <Typography variant="caption" sx={{ color: '#6b645c', mt: 0.5 }}>
            学年进度 {day} / 365
          </Typography>
        </Box>
      )}

      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 2 }}>
        {metrics.map((m) => (
          <Box key={m.label}>
            <Typography variant="caption" sx={{ color: '#6b645c' }}>
              {m.label}
            </Typography>
            <Typography
              variant="h5"
              sx={{
                fontWeight: 700,
                color: m.color || (m.delta > 0 ? '#c9554d' : m.delta < 0 ? '#5b8a72' : '#1a1a1a'),
              }}
            >
              {m.value}
            </Typography>
            <Typography variant="caption" sx={{ color: '#6b645c' }}>
              {m.sub}
            </Typography>
          </Box>
        ))}
      </Box>

      {isProfessional && (
        <Box sx={{ mt: 2 }}>
          <Typography variant="subtitle2" sx={{ color: '#1a1a1a', mb: 1 }}>
            今日事件
          </Typography>
          <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
            {(events || []).length ? (events || []).map((e) => (
              <Chip key={`${e.timeline}-${e.day}-${e.name}`} label={`${e.timeline}·D${e.day}·${e.name}`} size="small" />
            )) : (
              <Typography variant="body2" sx={{ color: '#6b645c' }}>暂无可展示事件</Typography>
            )}
          </Box>
        </Box>
      )}
    </Paper>
  )
}
