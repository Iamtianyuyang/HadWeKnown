import { Box, Paper, Typography } from '@mui/material'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

import { formatScore, getTierColor, getTierLabel } from '../utils/format'
import { ScoreDistribution } from './ScoreDistribution'
import { SoftStateGauge } from './SoftStateGauge'
import { SubjectRadarChart } from './SubjectRadarChart'

export function ChartsGroup({ agents, daySummary }) {
  const avgScore = daySummary?.avg_score ?? 0
  const avgMood = daySummary?.avg_mood ?? 0
  const avgAnxiety = daySummary?.avg_anxiety ?? 0
  const avgSleep = daySummary?.avg_sleep_hours ?? 0
  const avgStudy = daySummary?.avg_study_hours ?? 0

  const summaryData = [
    { label: '均分', value: formatScore(avgScore), color: '#d97757' },
    { label: '情绪', value: avgMood.toFixed(2), color: '#5b8a72' },
    { label: '焦虑', value: avgAnxiety.toFixed(2), color: '#6b7fd3' },
    { label: '睡眠', value: `${avgSleep.toFixed(1)}h`, color: '#b98538' },
    { label: '学习', value: `${avgStudy.toFixed(1)}h`, color: '#1a1a1a' },
    { label: '人数', value: (agents || []).length, color: '#6b645c' },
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
  ;(agents || []).forEach((a) => {
    if (a?.subject_scores) Object.assign(liveScores, a.subject_scores)
  })

  // 计算软状态平均值
  const avgMotivation = (agents || []).reduce((sum, a) => sum + (a?.motivation || 0), 0) / Math.max(1, (agents || []).length)
  const avgConfidence = (agents || []).reduce((sum, a) => sum + (a?.confidence || 0), 0) / Math.max(1, (agents || []).length)
  const avgFatigue = (agents || []).reduce((sum, a) => sum + (a?.fatigue || 0), 0) / Math.max(1, (agents || []).length)
  const avgStrategy = (agents || []).reduce((sum, a) => sum + (a?.strategy_clarity || 0), 0) / Math.max(1, (agents || []).length)

  return (
    <Box>
      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: 1.5, mb: 2 }}>
        {summaryData.map((d) => (
          <Paper key={d.label} sx={{ p: 1.5, borderRadius: 2, bgcolor: '#fafaf8', textAlign: 'center' }}>
            <Typography variant="caption" sx={{ color: '#6b645c' }}>{d.label}</Typography>
            <Typography variant="h6" sx={{ fontWeight: 700, color: d.color }}>{d.value}</Typography>
          </Paper>
        ))}
      </Box>

      {/* 软状态平均值 */}
      <Paper sx={{ p: 2, borderRadius: 3, border: '1px solid #e8e5e0', bgcolor: '#fff', mb: 2 }}>
        <Typography variant="subtitle2" sx={{ fontWeight: 600, color: '#1a1a1a', mb: 1.5 }}>
          班级软状态均值
        </Typography>
        <Box sx={{ display: 'flex', justifyContent: 'space-around' }}>
          <SoftStateGauge stateKey="motivation" value={avgMotivation} size={56} />
          <SoftStateGauge stateKey="confidence" value={avgConfidence} size={56} />
          <SoftStateGauge stateKey="strategy_clarity" value={avgStrategy} size={56} />
          <SoftStateGauge stateKey="fatigue" value={avgFatigue} size={56} />
        </Box>
      </Paper>

      <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2 }}>
        <Paper sx={{ p: 2, borderRadius: 3, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
          <Typography variant="subtitle2" sx={{ fontWeight: 600, color: '#1a1a1a', mb: 1 }}>
            平均分趋势
          </Typography>
          <Box sx={{ height: 200 }}>
            <ResponsiveContainer>
              <BarChart data={[{ name: '当前', score: avgScore }]}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0efec" />
                <XAxis dataKey="name" tick={{ fill: '#6b645c', fontSize: 12 }} />
                <YAxis domain={[0, 750]} tick={{ fill: '#6b645c', fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="score" fill="#d97757" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </Box>
        </Paper>

        <ScoreDistribution agents={agents} />

        <Paper sx={{ p: 2, borderRadius: 3, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
          <Typography variant="subtitle2" sx={{ fontWeight: 600, color: '#1a1a1a', mb: 1 }}>
            档位分布
          </Typography>
          <Box sx={{ height: 200 }}>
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

        <Paper sx={{ p: 2, borderRadius: 3, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
          <Typography variant="subtitle2" sx={{ fontWeight: 600, color: '#1a1a1a', mb: 1 }}>
            学科雷达
          </Typography>
          <SubjectRadarChart baseScores={{}} liveScores={liveScores} />
        </Paper>
      </Box>
    </Box>
  )
}
