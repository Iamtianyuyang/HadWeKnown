import { useCallback, useEffect, useMemo, useState } from 'react'

import { Box, Button, Chip, IconButton, Tooltip, Typography } from '@mui/material'
import { Eye, EyeClosed, ChartLine, TrendUp, Brain, Moon, BookOpen, Users, ArrowsLeftRight } from '@phosphor-icons/react'
import {
  LineChart, Line, BarChart, Bar, AreaChart, Area, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer, Legend,
} from 'recharts'

import { agentsApi, resultsApi, simulationApi } from '../api/client'
import { CausalChainCard } from '../components/CausalChainCard'
import { EventAnnotationCard } from '../components/EventAnnotationCard'
import { GroupStatsCard } from '../components/GroupStatsCard'
import { HeatmapCard } from '../components/HeatmapCard'
import { SankeyChartCard } from '../components/SankeyChartCard'
import { StudentComparison } from '../components/StudentComparison'
import { StudentRelationshipGraph } from '../components/StudentRelationshipGraph'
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
  const [timelineData, setTimelineData] = useState({ A: [], B: [] })
  const [causalData, setCausalData] = useState({ summary: {}, chains: [] })
  const [groupData, setGroupData] = useState({ groups: [], tier_a: [], tier_b: [] })
  const [keyEventsData, setKeyEventsData] = useState({ events: [], total_count: 0, event_type_counts: {} })
  const [heatmapData, setHeatmapData] = useState({ agents: [], metric: 'score', timeline: 'A' })
  const [sankeyData, setSankeyData] = useState({ nodes: [], links: [] })
  const [relationshipData, setRelationshipData] = useState({ students: [], relationships: [] })
  const [loading, setLoading] = useState(true)
  const [visibleCharts, setVisibleCharts] = useState(new Set([
    'scoreDist', 'moodAnxiety', 'abCompare', 'abDelta', 'subjects', 'trend', 'tierFlow', 'timelineTrend', 'heatmap', 'sankey', 'relationships',
  ]))

  const [refreshKey, setRefreshKey] = useState(0)

  // === 数据契约适配（后端 -> 卡片期望格式） ===
  // 后端 heatmap 返回 {agents:[{id,name,days,values}]}，HeatmapCard 期望 {students:[...]}
  const heatmapToStudents = (data) => {
    if (!data) return { students: [] }
    if (Array.isArray(data.agents)) return { ...data, students: data.agents }
    return { students: [] }
  }

  // 后端 sankey 返回 {flows:[{tier_a,tier_b,...}], tier_counts}，
  // SankeyChartCard 期望 d3-sankey 的 {nodes:[{id}], links:[{source,target,value}]}
  const sankeyToNodesLinks = (data) => {
    if (!data || !Array.isArray(data.flows)) return { nodes: [], links: [] }
    const tiers = new Set()
    data.flows.forEach((f) => {
      if (f.tier_a) tiers.add(f.tier_a)
      if (f.tier_b) tiers.add(f.tier_b)
    })
    return {
      nodes: [...tiers].map((t) => ({ id: t, name: t })),
      links: data.flows
        .filter((f) => f.tier_a && f.tier_b)
        .map((f) => ({ source: f.tier_a, target: f.tier_b, value: 1 })),
    }
  }

  const loadAll = useCallback(() => {
    setLoading(true)
    Promise.all([
      agentsApi.list(),
      resultsApi.getCompare(),
      resultsApi.getReplayDays('A'),
      resultsApi.getCausalChains(3),
      resultsApi.getGroupStats(),
      resultsApi.getKeyEvents(20),
      simulationApi.getHeatmapData({ metric: 'score' }),
      resultsApi.getSankey(),
      agentsApi.getRelationships(),
    ]).then(([agentsRes, compareRes, replayDaysRes, causalRes, groupRes, eventsRes, heatmapRes, sankeyRes, relationshipsRes]) => {
      setAgents(agentsRes.data || [])
      setCompareData(compareRes.data || { summary: {}, agents: [] })
      setCausalData(causalRes.data || { summary: {}, chains: [] })
      setGroupData(groupRes.data || { groups: [], tier_a: [], tier_b: [] })
      setKeyEventsData(eventsRes.data || { events: [], total_count: 0, event_type_counts: {} })
      setHeatmapData(heatmapRes.data || { agents: [], metric: 'score', timeline: 'A' })
      setSankeyData(sankeyRes.data || { nodes: [], links: [] })
      setRelationshipData(relationshipsRes.data || { students: [], relationships: [] })

      // 获取最近 14 天的趋势数据（按需限制，避免 60+ 并发请求）
      const days = (replayDaysRes.data?.days || []).slice(-14)
      if (days.length > 0) {
        const fetchDay = (timeline, day) =>
          resultsApi.getReplayDay(timeline, day).then(r => r.data).catch(() => null)

        Promise.all(
          days.map(d => Promise.all([fetchDay('A', d), fetchDay('B', d)]))
        ).then(results => {
          const timelineA = results.map(([a]) => a).filter(Boolean)
          const timelineB = results.map(([, b]) => b).filter(Boolean)
          setTimelineData({ A: timelineA, B: timelineB })
        }).catch(() => {})
      }

      setLoading(false)
    }).catch(() => setLoading(false))
  }, [refreshKey])

  useEffect(() => {
    loadAll()
  }, [loadAll])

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

  // A/B 分差分布
  const abDeltaData = useMemo(() => {
    const deltas = (compareData.agents || []).map(a => ({
      name: a.name || a.agent_id,
      delta: a.score_delta || 0,
    })).sort((a, b) => b.delta - a.delta)

    const buckets = [
      { range: '< -50', count: 0, color: '#c9554d' },
      { range: '-50 ~ -20', count: 0, color: '#d97757' },
      { range: '-20 ~ 0', count: 0, color: '#b98538' },
      { range: '0 ~ 20', count: 0, color: '#5b8a72' },
      { range: '20 ~ 50', count: 0, color: '#4a8b6b' },
      { range: '> 50', count: 0, color: '#6b7fd3' },
    ]
    deltas.forEach(d => {
      const v = d.delta
      if (v < -50) buckets[0].count++
      else if (v < -20) buckets[1].count++
      else if (v < 0) buckets[2].count++
      else if (v < 20) buckets[3].count++
      else if (v < 50) buckets[4].count++
      else buckets[5].count++
    })
    return buckets
  }, [compareData])

  // 时间线趋势数据（按天聚合）
  const timelineTrendData = useMemo(() => {
    if (timelineData.A.length === 0) return []
    return timelineData.A.map((dayA, i) => {
      const dayB = timelineData.B[i]
      const avgScoreA = dayA.agents
        ? dayA.agents.reduce((s, a) => s + (a.score || 0), 0) / dayA.agents.length
        : 0
      const avgScoreB = dayB?.agents
        ? dayB.agents.reduce((s, a) => s + (a.score || 0), 0) / dayB.agents.length
        : null
      return {
        day: dayA.day,
        avgA: Math.round(avgScoreA),
        avgB: avgScoreB !== null ? Math.round(avgScoreB) : null,
      }
    })
  }, [timelineData])

  const charts = [
    { key: 'scoreDist', label: '成绩分布', icon: <ChartLine size={14} /> },
    { key: 'moodAnxiety', label: '情绪焦虑', icon: <Brain size={14} /> },
    { key: 'abCompare', label: 'A/B 对比', icon: <TrendUp size={14} /> },
    { key: 'abDelta', label: '分差分布', icon: <ArrowsLeftRight size={14} /> },
    { key: 'subjects', label: '各科成绩', icon: <BookOpen size={14} /> },
    { key: 'scatter', label: '情绪-成绩', icon: <Users size={14} /> },
    { key: 'tierFlow', label: '等级分布', icon: <Moon size={14} /> },
    { key: 'timelineTrend', label: '趋势对比', icon: <TrendUp size={14} /> },
    { key: 'studentCompare', label: '学生对比', icon: <Users size={14} /> },
    { key: 'heatmap', label: '热力图', icon: <ChartLine size={14} /> },
    { key: 'sankey', label: '流向分析', icon: <TrendUp size={14} /> },
    { key: 'relationships', label: '关系网络', icon: <Users size={14} /> },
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
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
            <Typography variant="h6" sx={{ fontWeight: 700, color: 'var(--color-text)' }}>
              数据分析
            </Typography>
            <Button
              size="small"
              variant="outlined"
              onClick={() => setRefreshKey((k) => k + 1)}
              disabled={loading}
              sx={{ minWidth: 0, px: 1.5, textTransform: 'none' }}
            >
              {loading ? '加载中…' : '刷新'}
            </Button>
          </Box>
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
        {agents.length === 0 ? (
          <EmptyState
            message="暂无学生数据"
            hint="请先在控制台启动模拟，或加载一个会话"
            icon="📊"
          />
        ) : (
        <Box>
        {/* 概览 */}
        <Typography variant="subtitle2" sx={{
          fontWeight: 700, color: 'var(--color-text-muted)', letterSpacing: '0.08em',
          textTransform: 'uppercase', fontSize: 11, mb: 1.5, mt: 1,
        }}>
          概览
        </Typography>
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

        {/* 对比分析 */}
        <Typography variant="subtitle2" sx={{
          fontWeight: 700, color: 'var(--color-text-muted)', letterSpacing: '0.08em',
          textTransform: 'uppercase', fontSize: 11, mb: 1.5, mt: 4,
        }}>
          对比分析
        </Typography>
        <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))', gap: 3 }}>

          {/* A/B 分差分布 */}
          {visibleCharts.has('abDelta') && (
            <ChartCard title="A/B 分差分布" subtitle={`共 ${compareData.agents?.length || 0} 名学生`}>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={abDeltaData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border-light)" />
                  <XAxis dataKey="range" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <RechartsTooltip />
                  <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                    {abDeltaData.map((entry, i) => (
                      <Cell key={i} fill={entry.color} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          )}

          {/* 时间线趋势对比 */}
          {visibleCharts.has('timelineTrend') && timelineTrendData.length > 0 && (
            <ChartCard title="时间线趋势对比" subtitle="A/B 平均分变化">
              <ResponsiveContainer width="100%" height={250}>
                <LineChart data={timelineTrendData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border-light)" />
                  <XAxis dataKey="day" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <RechartsTooltip />
                  <Legend />
                  <Line
                    type="monotone"
                    dataKey="avgA"
                    stroke="var(--color-timeline-a)"
                    strokeWidth={2}
                    dot={false}
                    name="Timeline A"
                  />
                  {timelineTrendData.some(d => d.avgB !== null) && (
                    <Line
                      type="monotone"
                      dataKey="avgB"
                      stroke="var(--color-timeline-b)"
                      strokeWidth={2}
                      dot={false}
                      name="Timeline B"
                      strokeDasharray="5 5"
                    />
                  )}
                </LineChart>
              </ResponsiveContainer>
            </ChartCard>
          )}
        </Box>

        </Box>
        )}

        {/* 明细区（仅在模拟完成后展示） */}
        {agents.length > 0 && (
        <Box sx={{ mt: 4 }}>
        <Typography variant="subtitle2" sx={{
          fontWeight: 700, color: 'var(--color-text-muted)', letterSpacing: '0.08em',
          textTransform: 'uppercase', fontSize: 11, mb: 1.5,
        }}>
          深度分析
        </Typography>

        {/* 学生全面对比 */}
        {visibleCharts.has('studentCompare') && (
          <Box sx={{ mt: 3 }}>
            <StudentComparison agents={agents} />
          </Box>
        )}

        {/* 热力图 */}
        {visibleCharts.has('heatmap') && (
          <Box sx={{ mt: 3 }}>
            <HeatmapCard data={heatmapToStudents(heatmapData)} metric="score" title="成绩热力图" />
          </Box>
        )}

        {/* Sankey图 */}
        {visibleCharts.has('sankey') && (
          <Box sx={{ mt: 3 }}>
            <SankeyChartCard data={sankeyToNodesLinks(sankeyData)} title="学生流向分析" />
          </Box>
        )}

        {/* 学生关系图 */}
        {visibleCharts.has('relationships') && (
          <Box sx={{ mt: 3 }}>
            <StudentRelationshipGraph data={relationshipData} title="学生关系网络" />
          </Box>
        )}

        {/* 因果链分析 */}
        {causalData.chains && causalData.chains.length > 0 && (
          <Box sx={{ mt: 3 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 1.5 }}>
              <Box>
                <Typography variant="h6" sx={{ fontWeight: 700, color: 'var(--color-text)' }}>
                  因果链分析
                </Typography>
                <Typography variant="caption" sx={{ color: 'var(--color-text-muted)' }}>
                  {causalData.methodology || '基于 A/B 对比识别关键转折点'}
                </Typography>
              </Box>
              <Box sx={{ display: 'flex', gap: 1 }}>
                <Chip label={`Top ${causalData.chains.length}`} size="small" sx={{ fontWeight: 600 }} />
                {causalData.summary?.paradox_count > 0 && (
                  <Chip label={`${causalData.summary.paradox_count} 悖论`} size="small" color="warning" variant="outlined" />
                )}
              </Box>
            </Box>
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
              {causalData.chains.map((chain, i) => (
                <CausalChainCard key={chain.agent_id} chain={chain} index={i} />
              ))}
            </Box>
          </Box>
        )}

        {/* 群体统计 */}
        {groupData.groups && groupData.groups.length > 0 && (
          <Box sx={{ mt: 3 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 1.5 }}>
              <Box>
                <Typography variant="h6" sx={{ fontWeight: 700, color: 'var(--color-text)' }}>
                  群体统计
                </Typography>
                <Typography variant="caption" sx={{ color: 'var(--color-text-muted)' }}>
                  按成绩段 S/A/B/C/D/F 分组对比
                </Typography>
              </Box>
              <Chip label={`${groupData.groups.length} 个成绩段`} size="small" sx={{ fontWeight: 600 }} />
            </Box>
            <GroupStatsCard data={groupData} />
          </Box>
        )}

        {/* 关键事件标注 */}
        {keyEventsData.events && keyEventsData.events.length > 0 && (
          <Box sx={{ mt: 3 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 1.5 }}>
              <Box>
                <Typography variant="h6" sx={{ fontWeight: 700, color: 'var(--color-text)' }}>
                  关键事件标注
                </Typography>
                <Typography variant="caption" sx={{ color: 'var(--color-text-muted)' }}>
                  共 {keyEventsData.total_count} 个事件
                </Typography>
              </Box>
              <Box sx={{ display: 'flex', gap: 0.5 }}>
                {Object.entries(keyEventsData.event_type_counts || {}).map(([type, count]) => (
                  <Chip key={type} label={`${type}: ${count}`} size="small" variant="outlined" sx={{ fontSize: '0.65rem' }} />
                ))}
              </Box>
            </Box>
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
              {keyEventsData.events.map((event, i) => (
                <EventAnnotationCard key={`${event.agent_id}-${event.day}-${event.event_type}`} event={event} index={i} />
              ))}
            </Box>
          </Box>
        )}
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
