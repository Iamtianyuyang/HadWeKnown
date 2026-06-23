import { useEffect, useMemo, useState } from 'react'

import { Box, Chip, IconButton, Tooltip, Typography } from '@mui/material'
import { Eye, EyeClosed, ChartLine, TrendUp, Brain, Moon, BookOpen, Users } from '@phosphor-icons/react'
import {
  LineChart, Line, BarChart, Bar, AreaChart, Area, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer, Legend,
} from 'recharts'

import { agentsApi, resultsApi } from '../api/client'
import { StudentComparison } from '../components/StudentComparison'
import { formatScore } from '../utils/format'

/**
 * 数据分析页面
 *
 * 展示所有可用数据的图表，支持选择性显示：
 * - 成绩分布
 * - 情绪/焦虑分布
 * - A/B 对比
 * - 各科成绩
 * - 趋势分析
 */

const CHART_COLORS = [
  '#6b7fd3', '#d97757', '#5b8a72', '#c9554d', '#b98538',
  '#8b5a5a', '#7c6b8a', '#4a8b6b', '#d4a76a', '#6b8b8b',
]

export function AnalyticsPage() {
  const [agents, setAgents] = useState([])
  const [compareData, setCompareData] = useState({ summary: {}, agents: [] })
  const [loading, setLoading] = useState(true)
  const [visibleCharts, setVisibleCharts] = useState(new Set([
    'scoreDist', 'moodAnxiety', 'abCompare', 'subjects', 'trend', 'tierFlow',
  ]))

  useEffect(() => {
    setLoading(true)
    Promise.all([
      agentsApi.list(),
      resultsApi.getCompare(),
    ]).then(([agentsRes, compareRes]) => {
      setAgents(agentsRes.data || [])
      setCompareData(compareRes.data || { summary: {}, agents: [] })
      setLoading(false)
    }).catch(() => setLoading(false))
  }, [])

  const toggleChart = (key) => {
    setVisibleCharts((prev) => {
      const next = new Set(prev)
      if (next.has(key)) next.delete(key)
      else next.add(key)
      return next
    })
  }

  // 成绩分布数据
  const scoreDistData = useMemo(() => {
    const buckets = [
      { range: '200-300', count: 0 },
      { range: '300-400', count: 0 },
      { range: '400-500', count: 0 },
      { range: '500-600', count: 0 },
      { range: '600-700', count: 0 },
      { range: '700+', count: 0 },
    ]
    agents.forEach((a) => {
      const s = a.score || 0
      if (s < 300) buckets[0].count++
      else if (s < 400) buckets[1].count++
      else if (s < 500) buckets[2].count++
      else if (s < 600) buckets[3].count++
      else if (s < 700) buckets[4].count++
      else buckets[5].count++
    })
    return buckets
  }, [agents])

  // 情绪/焦虑分布数据
  const moodAnxietyData = useMemo(() => {
    return agents.map((a) => ({
      name: a.name || a.id,
      mood: Number((a.mood || 0).toFixed(2)),
      anxiety: Number((a.anxiety_level || 0).toFixed(2)),
    })).sort((a, b) => b.mood - a.mood)
  }, [agents])

  // A/B 对比数据
  const abCompareData = useMemo(() => {
    return (compareData.agents || []).map((a) => ({
      name: a.name || a.agent_id,
      scoreA: a.score_a || 0,
      scoreB: a.score_b || 0,
      delta: a.score_delta || 0,
    })).sort((a, b) => b.delta - a.delta)
  }, [compareData])

  // 各科平均成绩
  const subjectData = useMemo(() => {
    const subjects = {}
    agents.forEach((a) => {
      const scores = a.subject_scores || {}
      Object.entries(scores).forEach(([subj, val]) => {
        const score = typeof val === 'object' ? val.score : val
        if (!subjects[subj]) subjects[subj] = { total: 0, count: 0 }
        subjects[subj].total += score
        subjects[subj].count++
      })
    })
    return Object.entries(subjects).map(([name, data]) => ({
      name,
      avg: Math.round(data.total / data.count),
    }))
  }, [agents])

  // 情绪-焦虑散点数据
  const scatterData = useMemo(() => {
    return agents.map((a) => ({
      name: a.name || a.id,
      mood: Number((a.mood || 0).toFixed(2)),
      anxiety: Number((a.anxiety_level || 0).toFixed(2)),
      score: a.score || 0,
    }))
  }, [agents])

  // 等级分布
  const tierData = useMemo(() => {
    const tiers = { S: 0, A: 0, B: 0, C: 0, D: 0, F: 0 }
    agents.forEach((a) => {
      const s = a.score || 0
      if (s >= 650) tiers.S++
      else if (s >= 600) tiers.A++
      else if (s >= 550) tiers.B++
      else if (s >= 480) tiers.C++
      else if (s >= 400) tiers.D++
      else tiers.F++
    })
    return Object.entries(tiers).map(([name, value]) => ({ name, value }))
  }, [agents])

  const charts = [
    { key: 'scoreDist', label: '成绩分布', icon: <ChartLine size={14} /> },
    { key: 'moodAnxiety', label: '情绪焦虑', icon: <Brain size={14} /> },
    { key: 'abCompare', label: 'A/B 对比', icon: <TrendUp size={14} /> },
    { key: 'subjects', label: '各科成绩', icon: <BookOpen size={14} /> },
    { key: 'scatter', label: '情绪-成绩', icon: <Users size={14} /> },
    { key: 'tierFlow', label: '等级分布', icon: <Moon size={14} /> },
    { key: 'studentCompare', label: '学生对比', icon: <Users size={14} /> },
  ]

  if (loading) {
    return (
      <Box sx={{ p: 3, textAlign: 'center' }}>
        <Typography sx={{ color: 'var(--color-text-muted)' }}>加载中...</Typography>
      </Box>
    )
  }

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'var(--color-canvas)' }}>
      {/* 标题栏 */}
      <Box sx={{
        position: 'sticky', top: 0, zIndex: 100,
        bgcolor: 'var(--color-surface)',
        borderBottom: '1px solid var(--color-border)',
        px: 3, py: 1.5,
      }}>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', maxWidth: 1400, mx: 'auto' }}>
          <Typography variant="h6" sx={{ fontWeight: 700, color: 'var(--color-text)' }}>
            数据分析
          </Typography>
          <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap' }}>
            {charts.map((c) => (
              <Chip
                key={c.key}
                icon={c.icon}
                label={c.label}
                size="small"
                onClick={() => toggleChart(c.key)}
                sx={{
                  cursor: 'pointer',
                  bgcolor: visibleCharts.has(c.key) ? 'var(--color-accent-light)' : 'var(--color-surface-muted)',
                  color: visibleCharts.has(c.key) ? 'var(--color-accent)' : 'var(--color-text-muted)',
                  fontWeight: 600,
                  '& .MuiChip-icon': {
                    color: visibleCharts.has(c.key) ? 'var(--color-accent)' : 'var(--color-text-muted)',
                  },
                }}
              />
            ))}
          </Box>
        </Box>
      </Box>

      {/* 图表区域 */}
      <Box sx={{ maxWidth: 1400, mx: 'auto', px: 3, py: 3 }}>
        <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))', gap: 3 }}>

          {/* 成绩分布 */}
          {visibleCharts.has('scoreDist') && (
            <ChartCard title="成绩分布" subtitle={`${agents.length} 名学生`}>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={scoreDistData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border-light)" />
                  <XAxis dataKey="range" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <RechartsTooltip />
                  <Bar dataKey="count" fill="var(--color-accent)" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          )}

          {/* 情绪焦虑分布 */}
          {visibleCharts.has('moodAnxiety') && (
            <ChartCard title="情绪 vs 焦虑" subtitle="每个学生的状态">
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={moodAnxietyData} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border-light)" />
                  <XAxis type="number" domain={[0, 1]} tick={{ fontSize: 11 }} />
                  <YAxis type="category" dataKey="name" width={60} tick={{ fontSize: 10 }} />
                  <RechartsTooltip />
                  <Bar dataKey="mood" fill="var(--color-success)" radius={[0, 4, 4, 0]} name="情绪" />
                  <Bar dataKey="anxiety" fill="var(--color-danger)" radius={[0, 4, 4, 0]} name="焦虑" />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          )}

          {/* A/B 对比 */}
          {visibleCharts.has('abCompare') && (
            <ChartCard title="A/B 分数对比" subtitle={`进步 ${compareData.summary?.better || 0} / 退步 ${compareData.summary?.worse || 0}`}>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={abCompareData.slice(0, 10)}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border-light)" />
                  <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <RechartsTooltip />
                  <Bar dataKey="scoreA" fill="var(--color-timeline-a)" name="Timeline A" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="scoreB" fill="var(--color-timeline-b)" name="Timeline B" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          )}

          {/* 各科平均成绩 */}
          {visibleCharts.has('subjects') && (
            <ChartCard title="各科平均成绩" subtitle="全班平均">
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={subjectData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border-light)" />
                  <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <RechartsTooltip />
                  <Bar dataKey="avg" radius={[4, 4, 0, 0]}>
                    {subjectData.map((_, i) => (
                      <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          )}

          {/* 情绪-成绩散点 */}
          {visibleCharts.has('scatter') && (
            <ChartCard title="情绪 vs 成绩" subtitle="相关性分析">
              <ResponsiveContainer width="100%" height={250}>
                <LineChart data={scatterData.sort((a, b) => a.mood - b.mood)}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border-light)" />
                  <XAxis dataKey="mood" tick={{ fontSize: 11 }} label={{ value: '情绪', position: 'insideBottom', offset: -5 }} />
                  <YAxis dataKey="score" tick={{ fontSize: 11 }} />
                  <RechartsTooltip />
                  <Line type="monotone" dataKey="score" stroke="var(--color-accent)" dot={{ fill: 'var(--color-accent)', r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </ChartCard>
          )}

          {/* 等级分布 */}
          {visibleCharts.has('tierFlow') && (
            <ChartCard title="等级分布" subtitle="S/A/B/C/D/F">
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie
                    data={tierData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={90}
                    paddingAngle={3}
                    dataKey="value"
                    label={({ name, value }) => `${name} (${value})`}
                  >
                    {tierData.map((_, i) => (
                      <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                    ))}
                  </Pie>
                  <RechartsTooltip />
                </PieChart>
              </ResponsiveContainer>
            </ChartCard>
          )}
        </Box>

        {/* 学生全面对比 */}
        {visibleCharts.has('studentCompare') && (
          <Box sx={{ mt: 3 }}>
            <StudentComparison agents={agents} />
          </Box>
        )}
      </Box>
    </Box>
  )
}


/**
 * 图表卡片容器
 */
function ChartCard({ title, subtitle, children }) {
  return (
    <Box sx={{
      bgcolor: 'var(--color-surface)',
      border: '1px solid var(--color-border)',
      borderRadius: 'var(--radius-xl)',
      boxShadow: 'var(--shadow-card)',
      backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,0.5) 0%, transparent 100%)',
      overflow: 'hidden',
      transition: 'all 200ms ease',
      '&:hover': {
        boxShadow: 'var(--shadow-elevated)',
      },
    }}>
      <Box sx={{ px: 2, pt: 2, pb: 1 }}>
        <Typography variant="subtitle2" sx={{ fontWeight: 700, color: 'var(--color-text)' }}>
          {title}
        </Typography>
        {subtitle && (
          <Typography variant="caption" sx={{ color: 'var(--color-text-muted)' }}>
            {subtitle}
          </Typography>
        )}
      </Box>
      <Box sx={{ px: 1, pb: 1 }}>
        {children}
      </Box>
    </Box>
  )
}
