import { Box, Paper, Typography } from '@mui/material'
import { Scatter, ScatterChart, ResponsiveContainer, Tooltip, XAxis, YAxis, ZAxis } from 'recharts'

import { formatScore, getMoodColor } from '../utils/format'

export function ScoreDistribution({ agents = [] }) {
  const data = agents.map((a, i) => ({
    id: i,
    name: a.name || a.id,
    score: a.score || 0,
    mood: a.mood || 0,
  }))

  if (data.length === 0) {
    return (
      <Paper sx={{ p: 2, borderRadius: 3, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
        <Typography variant="subtitle2" sx={{ fontWeight: 600, color: '#1a1a1a', mb: 1 }}>分数分布</Typography>
        <Typography variant="body2" sx={{ color: '#6b645c', textAlign: 'center', py: 4 }}>暂无数据</Typography>
      </Paper>
    )
  }

  return (
    <Paper sx={{ p: 2, borderRadius: 3, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
      <Typography variant="subtitle2" sx={{ fontWeight: 600, color: '#1a1a1a', mb: 1 }}>分数分布</Typography>
      <Box sx={{ height: 200 }}>
        <ResponsiveContainer>
          <ScatterChart>
            <XAxis dataKey="id" tick={{ fill: '#6b645c', fontSize: 11 }} tickFormatter={() => ''} />
            <YAxis dataKey="score" domain={[0, 10]} tick={{ fill: '#6b645c', fontSize: 11 }} />
            <ZAxis range={[60, 60]} />
            <Tooltip
              cursor={{ strokeDasharray: '3 3' }}
              formatter={(value, name) => [name === 'score' ? formatScore(value) : value.toFixed(2), name === 'score' ? '分数' : '情绪']}
              labelFormatter={() => ''}
            />
            {data.map((d) => (
              <Scatter key={d.id} data={[d]} fill={getMoodColor(d.mood)} />
            ))}
          </ScatterChart>
        </ResponsiveContainer>
      </Box>
    </Paper>
  )
}
