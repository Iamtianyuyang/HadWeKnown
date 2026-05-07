import { useMemo } from 'react'

import { Box, Paper, Typography } from '@mui/material'

import { useMode } from '../hooks/useMode'
import { SankeyFlow } from './SankeyFlow'
import { theme } from '../theme'
import { formatScore } from '../utils/format'

const t = theme.color

export function CompareOverview({ compareData, sankeyData }) {
  const { isProfessional } = useMode()
  const summary = compareData?.summary || {}
  const agents = compareData?.agents || []

  const improved = summary.improved || 0
  const worsened = summary.worsened || 0
  const unchanged = summary.unchanged || 0
  const total = improved + worsened + unchanged

  const stats = useMemo(() => {
    if (agents.length === 0) return null

    const deltas = agents.map((a) => (a?.score_b || 0) - (a?.score_a || 0))
    const avgDelta = deltas.reduce((sum, d) => sum + d, 0) / deltas.length
    const maxDelta = Math.max(...deltas)
    const minDelta = Math.min(...deltas)
    const stdDev = Math.sqrt(deltas.reduce((sum, d) => sum + (d - avgDelta) ** 2, 0) / deltas.length)

    const moodDeltas = agents.map((a) => (a?.mood_b || 0) - (a?.mood_a || 0))
    const avgMoodDelta = moodDeltas.reduce((sum, d) => sum + d, 0) / moodDeltas.length

    const anxietyDeltas = agents.map((a) => (a?.anxiety_b || 0) - (a?.anxiety_a || 0))
    const avgAnxietyDelta = anxietyDeltas.reduce((sum, d) => sum + d, 0) / anxietyDeltas.length

    return {
      avgDelta,
      maxDelta,
      minDelta,
      stdDev,
      avgMoodDelta,
      avgAnxietyDelta,
      improvedPercent: total > 0 ? (improved / total) * 100 : 0,
      worsenedPercent: total > 0 ? (worsened / total) * 100 : 0,
    }
  }, [agents, improved, worsened, total])

  const statsCards = [
    { label: '进步', value: improved, color: '#5b8a72', bg: '#e8f5e9', percent: stats?.improvedPercent },
    { label: '退步', value: worsened, color: '#c9554d', bg: '#ffebee', percent: stats?.worsenedPercent },
    { label: '不变', value: unchanged, color: '#9e9e9e', bg: '#f5f5f5', percent: total > 0 ? (unchanged / total) * 100 : 0 },
  ]

  return (
    <Box>
      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 2, mb: 2 }}>
        {statsCards.map((s) => (
          <Paper
            key={s.label}
            sx={{
              p: 2,
              borderRadius: 3,
              border: `1px solid ${t.border}`,
              bgcolor: s.bg,
              textAlign: 'center',
              position: 'relative',
              overflow: 'hidden',
            }}
          >
            <Box sx={{
              position: 'absolute',
              bottom: 0,
              left: 0,
              right: 0,
              height: `${s.percent || 0}%`,
              bgcolor: s.color,
              opacity: 0.08,
              transition: 'height 0.6s ease',
            }} />
            <Typography variant="h4" sx={{ fontWeight: 700, color: s.color, position: 'relative' }}>
              {s.value}
            </Typography>
            <Typography variant="body2" sx={{ color: t.textMuted, position: 'relative' }}>
              {s.label} ({(s.percent || 0).toFixed(0)}%)
            </Typography>
          </Paper>
        ))}
      </Box>

      {stats && (
        <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 1.5, mb: 2 }}>
          <Paper sx={{ p: 1.5, borderRadius: 2, bgcolor: '#fafaf8', border: `1px solid ${t.border}`, textAlign: 'center' }}>
            <Typography sx={{ fontSize: 11, color: t.textMuted }}>均分变化</Typography>
            <Typography sx={{ fontWeight: 700, color: stats.avgDelta >= 0 ? '#5b8a72' : '#c9554d', fontSize: 16 }}>
              {stats.avgDelta >= 0 ? '+' : ''}{formatScore(stats.avgDelta)}
            </Typography>
          </Paper>
          <Paper sx={{ p: 1.5, borderRadius: 2, bgcolor: '#fafaf8', border: `1px solid ${t.border}`, textAlign: 'center' }}>
            <Typography sx={{ fontSize: 11, color: t.textMuted }}>最大进步</Typography>
            <Typography sx={{ fontWeight: 700, color: '#5b8a72', fontSize: 16 }}>
              +{formatScore(stats.maxDelta)}
            </Typography>
          </Paper>
          <Paper sx={{ p: 1.5, borderRadius: 2, bgcolor: '#fafaf8', border: `1px solid ${t.border}`, textAlign: 'center' }}>
            <Typography sx={{ fontSize: 11, color: t.textMuted }}>最大退步</Typography>
            <Typography sx={{ fontWeight: 700, color: '#c9554d', fontSize: 16 }}>
              {formatScore(stats.minDelta)}
            </Typography>
          </Paper>
          <Paper sx={{ p: 1.5, borderRadius: 2, bgcolor: '#fafaf8', border: `1px solid ${t.border}`, textAlign: 'center' }}>
            <Typography sx={{ fontSize: 11, color: t.textMuted }}>标准差</Typography>
            <Typography sx={{ fontWeight: 700, color: t.text, fontSize: 16 }}>
              {formatScore(stats.stdDev)}
            </Typography>
          </Paper>
        </Box>
      )}

      {stats && (
        <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1.5, mb: 2 }}>
          <Paper sx={{ p: 1.5, borderRadius: 2, bgcolor: '#fafaf8', border: `1px solid ${t.border}`, textAlign: 'center' }}>
            <Typography sx={{ fontSize: 11, color: t.textMuted }}>情绪变化</Typography>
            <Typography sx={{ fontWeight: 700, color: stats.avgMoodDelta >= 0 ? '#5b8a72' : '#c9554d', fontSize: 16 }}>
              {stats.avgMoodDelta >= 0 ? '+' : ''}{stats.avgMoodDelta.toFixed(3)}
            </Typography>
          </Paper>
          <Paper sx={{ p: 1.5, borderRadius: 2, bgcolor: '#fafaf8', border: `1px solid ${t.border}`, textAlign: 'center' }}>
            <Typography sx={{ fontSize: 11, color: t.textMuted }}>焦虑变化</Typography>
            <Typography sx={{ fontWeight: 700, color: stats.avgAnxietyDelta <= 0 ? '#5b8a72' : '#c9554d', fontSize: 16 }}>
              {stats.avgAnxietyDelta >= 0 ? '+' : ''}{stats.avgAnxietyDelta.toFixed(3)}
            </Typography>
          </Paper>
        </Box>
      )}

      {isProfessional && <SankeyFlow data={sankeyData} />}
    </Box>
  )
}
