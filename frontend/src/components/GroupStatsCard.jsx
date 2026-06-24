import { Box, Typography } from '@mui/material'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip,
  ResponsiveContainer, Legend, RadarChart, PolarGrid, PolarAngleAxis,
  PolarRadiusAxis, Radar,
} from 'recharts'

const TIER_COLORS = {
  S: '#6b7fd3',
  A: '#5b8a72',
  B: '#b98538',
  C: '#d97757',
  D: '#c9554d',
  F: '#8b5a5a',
}

/**
 * 群体统计卡片
 * 展示各成绩段的平均指标对比
 */
export function GroupStatsCard({ data }) {
  if (!data?.groups || data.groups.length === 0) {
    return (
      <Box sx={{ p: 2 }}>
        <Typography variant="caption" sx={{ color: 'var(--color-text-muted)' }}>
          暂无群体统计数据
        </Typography>
      </Box>
    )
  }

  const barData = data.groups.map(g => ({
    tier: g.tier,
    scoreA: g.avg_score_a || 0,
    scoreB: g.avg_score_b || 0,
    moodA: g.avg_mood_a || 0,
    moodB: g.avg_mood_b || 0,
    countA: g.count_a || 0,
    countB: g.count_b || 0,
  }))

  const radarData = data.groups.map(g => ({
    tier: g.tier,
    score: ((g.avg_score_b || g.avg_score_a || 0) / 700 * 100).toFixed(1),
    mood: ((g.avg_mood_b || g.avg_mood_a || 0) * 100).toFixed(1),
    anxiety: ((g.avg_anxiety_b || g.avg_anxiety_a || 0) * 100).toFixed(1),
  }))

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
      {/* Score comparison bar chart */}
      <Box>
        <Typography variant="caption" sx={{ fontWeight: 600, color: 'var(--color-text)', mb: 0.5, display: 'block' }}>
          各成绩段平均分对比
        </Typography>
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={barData}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border-light)" />
            <XAxis dataKey="tier" tick={{ fontSize: 12, fontWeight: 600 }} />
            <YAxis tick={{ fontSize: 11 }} />
            <RechartsTooltip />
            <Legend />
            <Bar dataKey="scoreA" fill="var(--color-timeline-a)" name="Timeline A" radius={[4, 4, 0, 0]} />
            <Bar dataKey="scoreB" fill="var(--color-timeline-b)" name="Timeline B" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </Box>

      {/* Radar chart */}
      <Box>
        <Typography variant="caption" sx={{ fontWeight: 600, color: 'var(--color-text)', mb: 0.5, display: 'block' }}>
          各成绩段指标雷达图
        </Typography>
        <ResponsiveContainer width="100%" height={220}>
          <RadarChart data={radarData}>
            <PolarGrid stroke="var(--color-border-light)" />
            <PolarAngleAxis dataKey="tier" tick={{ fontSize: 12, fontWeight: 600 }} />
            <PolarRadiusAxis tick={{ fontSize: 10 }} />
            <Radar name="分数" dataKey="score" stroke="#6b7fd3" fill="#6b7fd3" fillOpacity={0.3} />
            <Radar name="心情" dataKey="mood" stroke="#5b8a72" fill="#5b8a72" fillOpacity={0.3} />
            <Radar name="焦虑" dataKey="anxiety" stroke="#d97757" fill="#d97757" fillOpacity={0.3} />
            <Legend />
            <RechartsTooltip />
          </RadarChart>
        </ResponsiveContainer>
      </Box>
    </Box>
  )
}
