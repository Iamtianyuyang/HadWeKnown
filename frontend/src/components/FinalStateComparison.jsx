import { Box, Paper, Typography } from '@mui/material'

import { formatMood, formatScore, getTierColor, getTierLabel, roundToHalf } from '../utils/format'

function TimelineColumn({ label, color, data }) {
  if (!data) return null
  const score = data.score || 0
  const tier = getTierLabel(score)
  const tierColor = getTierColor(tier)

  return (
    <Box sx={{ p: 2, borderRadius: 2, border: `1px solid ${color}40`, borderLeft: `3px solid ${color}`, bgcolor: '#fafaf8' }}>
      <Typography variant="subtitle2" sx={{ fontWeight: 700, color, mb: 1 }}>{label}</Typography>

      <Box sx={{ display: 'grid', gap: 1 }}>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Typography variant="body2">总分</Typography>
          <Typography variant="h6" sx={{ fontWeight: 700 }}>{formatScore(roundToHalf(score))}</Typography>
        </Box>
        <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
          <Typography variant="caption">情绪</Typography>
          <Typography variant="body2" sx={{ fontWeight: 600 }}>{formatMood(data.mood || 0)}</Typography>
        </Box>
        <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
          <Typography variant="caption">焦虑</Typography>
          <Typography variant="body2" sx={{ fontWeight: 600 }}>{formatMood(data.anxiety_level || 0)}</Typography>
        </Box>
        <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
          <Typography variant="caption">档位</Typography>
          <Typography variant="body2" sx={{ fontWeight: 700, color: tierColor }}>{tier}</Typography>
        </Box>
      </Box>

      <Typography variant="caption" sx={{ fontWeight: 600, color: '#888', display: 'block', mt: 1.5, mb: 0.5 }}>
        各科成绩
      </Typography>
      <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 0.5 }}>
        {Object.entries(data.subject_scores || {}).slice(0, 6).map(([sub, val]) => (
          <Box key={sub} sx={{ textAlign: 'center', p: 0.5, borderRadius: 1, bgcolor: '#f5f5f5' }}>
            <Typography variant="caption" sx={{ color: '#888' }}>{sub}</Typography>
            <Typography variant="body2" sx={{ fontWeight: 700 }}>{formatScore(roundToHalf(typeof val === 'object' ? val.score : val))}</Typography>
          </Box>
        ))}
      </Box>
    </Box>
  )
}

export function FinalStateComparison({ timeline }) {
  const timelineA = timeline?.timeline_a || []
  const timelineB = timeline?.timeline_b || []
  const lastA = timelineA.length > 0 ? timelineA[timelineA.length - 1] : null
  const lastB = timelineB.length > 0 ? timelineB[timelineB.length - 1] : null

  if (!lastA && !lastB) {
    return <Typography variant="body2" sx={{ color: '#6b645c', textAlign: 'center', py: 4 }}>无对比数据</Typography>
  }

  const delta = lastA && lastB ? (lastB.score || 0) - (lastA.score || 0) : null

  return (
    <Box>
      {delta != null && (
        <Paper sx={{ p: 1.5, mb: 2, borderRadius: 2, bgcolor: delta >= 0 ? '#e8f5e9' : '#ffebee', textAlign: 'center' }}>
          <Typography variant="body1" sx={{ fontWeight: 700, color: delta >= 0 ? '#2e7d32' : '#c62828' }}>
            B 相比 A {delta >= 0 ? '提升' : '下降'} {formatScore(Math.abs(delta))}
          </Typography>
        </Paper>
      )}
      <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2 }}>
        <TimelineColumn label="Timeline A" color="#6b7fd3" data={lastA} />
        <TimelineColumn label="Timeline B" color="#d97757" data={lastB} />
      </Box>
    </Box>
  )
}
