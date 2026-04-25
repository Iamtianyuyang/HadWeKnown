import { Box, Paper, Typography } from '@mui/material'

import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

import { useMode } from '../hooks/useMode'
import { getTierColor, getTierLabel } from '../utils/format'
import { SubjectRadarChart } from './SubjectRadarChart'

export function ChartsGroup({ agents, daySummary }) {
  const { isProfessional } = useMode()

  // Mock trend data - in real app, this would come from historical data
  const trendData = [
    { day: 1, score: daySummary?.avg_score ? daySummary.avg_score - 2 : 65 },
    { day: 2, score: daySummary?.avg_score ? daySummary.avg_score - 1 : 66 },
    { day: 3, score: daySummary?.avg_score ? daySummary.avg_score - 0.5 : 67 },
    { day: 4, score: daySummary?.avg_score || 68 },
  ]

  const tierCounts = { S: 0, A: 0, B: 0, C: 0, D: 0, F: 0 }
  ;(agents || []).forEach((a) => {
    const tier = getTierLabel(a?.score || 0)
    tierCounts[tier] = (tierCounts[tier] || 0) + 1
  })
  const tierData = Object.entries(tierCounts).map(([tier, count]) => ({
    tier,
    count,
    color: getTierColor(tier),
  }))

  const liveScores = {}
  const baseScores = {}
  ;(agents || []).forEach((a) => {
    if (a?.subject_scores) {
      Object.assign(liveScores, a.subject_scores)
    }
  })

  return (
    <Box sx={{ display: 'grid', gridTemplateColumns: isProfessional ? '2fr 1fr' : '1fr', gap: 2 }}>
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
        <Paper sx={{ p: 2, borderRadius: 3, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
          <Typography variant="subtitle2" sx={{ fontWeight: 600, color: '#1a1a1a', mb: 1 }}>
            平均分趋势
          </Typography>
          <Box sx={{ height: 200 }}>
            <ResponsiveContainer>
              <AreaChart data={trendData}>
                <defs>
                  <linearGradient id="scoreFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#5b8a72" stopOpacity={0.2} />
                    <stop offset="95%" stopColor="#5b8a72" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0efec" />
                <XAxis dataKey="day" tick={{ fill: '#6b645c', fontSize: 12 }} />
                <YAxis domain={[0, 100]} tick={{ fill: '#6b645c', fontSize: 12 }} />
                <Tooltip />
                <Area type="monotone" dataKey="score" stroke="#5b8a72" fill="url(#scoreFill)" />
              </AreaChart>
            </ResponsiveContainer>
          </Box>
        </Paper>

        <Paper sx={{ p: 2, borderRadius: 3, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
          <Typography variant="subtitle2" sx={{ fontWeight: 600, color: '#1a1a1a', mb: 1 }}>
            档位分布
          </Typography>
          <Box sx={{ height: 180 }}>
            <ResponsiveContainer>
              <BarChart data={tierData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0efec" />
                <XAxis dataKey="tier" tick={{ fill: '#6b645c', fontSize: 12 }} />
                <YAxis tick={{ fill: '#6b645c', fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                  {tierData.map((entry, index) => (
                    <cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </Box>
        </Paper>
      </Box>

      {isProfessional && (
        <Paper sx={{ p: 2, borderRadius: 3, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
          <Typography variant="subtitle2" sx={{ fontWeight: 600, color: '#1a1a1a', mb: 1 }}>
            学科雷达
          </Typography>
          <SubjectRadarChart baseScores={baseScores} liveScores={liveScores} />
        </Paper>
      )}
    </Box>
  )
}
