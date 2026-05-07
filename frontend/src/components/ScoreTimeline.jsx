import { Box, Paper, Typography } from '@mui/material'
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis, ReferenceLine, CartesianGrid } from 'recharts'

import { theme } from '../theme'
import { formatScore } from '../utils/format'

const t = theme.color

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload || payload.length === 0) return null
  return (
    <Paper sx={{ p: 1.5, borderRadius: 2, border: `1px solid ${t.border}`, bgcolor: '#fff', boxShadow: '0 4px 12px rgba(0,0,0,0.1)' }}>
      <Typography sx={{ fontSize: 12, fontWeight: 600, color: t.text, mb: 0.5 }}>Day {label}</Typography>
      {payload.map((entry) => (
        <Box key={entry.dataKey} sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <Box sx={{ width: 8, height: 8, borderRadius: '50%', bgcolor: entry.stroke }} />
          <Typography sx={{ fontSize: 11, color: t.textMuted }}>{entry.name}:</Typography>
          <Typography sx={{ fontSize: 11, fontWeight: 600, color: entry.stroke }}>{formatScore(entry.value)}</Typography>
        </Box>
      ))}
    </Paper>
  )
}

export function ScoreTimeline({ data }) {
  const timelineA = data?.timeline_a || []
  const timelineB = data?.timeline_b || []
  const rewindDay = data?.rewind_day

  // 合并数据
  const maxLen = Math.max(timelineA.length, timelineB.length)
  const chartData = Array.from({ length: maxLen }, (_, i) => ({
    day: i + 1,
    score_a: timelineA[i]?.score ?? null,
    score_b: timelineB[i]?.score ?? null,
  }))

  // 计算回溯点的分数
  const rewindScoreA = rewindDay && timelineA[rewindDay - 1] ? timelineA[rewindDay - 1].score : null

  return (
    <Paper sx={{ p: 2, borderRadius: 3, border: `1px solid ${t.border}`, bgcolor: '#fff' }}>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 1 }}>
        <Typography variant="subtitle2" sx={{ fontWeight: 600, color: t.text }}>成绩变化</Typography>
        <Box sx={{ display: 'flex', gap: 1.5 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
            <Box sx={{ width: 12, height: 2, bgcolor: '#6b7fd3', borderRadius: 1 }} />
            <Typography sx={{ fontSize: 11, color: '#6b7fd3' }}>Timeline A</Typography>
          </Box>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
            <Box sx={{ width: 12, height: 2, bgcolor: '#d97757', borderRadius: 1, borderTop: '1px dashed #d97757' }} />
            <Typography sx={{ fontSize: 11, color: '#d97757' }}>Timeline B</Typography>
          </Box>
        </Box>
      </Box>
      <Box sx={{ width: '100%', height: 260 }}>
        <ResponsiveContainer>
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f0efec" />
            <XAxis dataKey="day" tick={{ fontSize: 11, fill: t.textMuted }} />
            <YAxis domain={[200, 750]} tick={{ fontSize: 11, fill: t.textMuted }} />
            <Tooltip content={<CustomTooltip />} />
            <Line
              type="monotone"
              dataKey="score_a"
              stroke="#6b7fd3"
              dot={false}
              strokeWidth={2}
              name="Timeline A"
              connectNulls={false}
            />
            <Line
              type="monotone"
              dataKey="score_b"
              stroke="#d97757"
              dot={false}
              strokeWidth={2}
              strokeDasharray="5 5"
              name="Timeline B"
              connectNulls={false}
            />
            {rewindDay && (
              <ReferenceLine
                x={rewindDay}
                stroke="#c9554d"
                strokeDasharray="3 3"
                strokeWidth={1.5}
                label={{
                  value: `回溯 Day ${rewindDay}`,
                  position: 'top',
                  fill: '#c9554d',
                  fontSize: 11,
                  fontWeight: 600,
                }}
              />
            )}
            {rewindScoreA && (
              <ReferenceLine
                y={rewindScoreA}
                stroke="#6b7fd3"
                strokeDasharray="3 3"
                strokeWidth={1}
                opacity={0.5}
              />
            )}
          </LineChart>
        </ResponsiveContainer>
      </Box>
      {rewindDay && (
        <Box sx={{ mt: 1, display: 'flex', alignItems: 'center', gap: 1 }}>
          <Box sx={{ width: 16, height: 2, bgcolor: '#c9554d', borderRadius: 1 }} />
          <Typography sx={{ fontSize: 11, color: t.textMuted }}>
            回溯点: Day {rewindDay} (分数: {formatScore(rewindScoreA)})
          </Typography>
        </Box>
      )}
    </Paper>
  )
}
