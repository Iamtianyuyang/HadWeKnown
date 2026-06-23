import { useEffect, useMemo, useState, useCallback } from 'react'

import { Box, Chip, Dialog, DialogContent, DialogTitle, IconButton, Typography } from '@mui/material'
import { X, TrendUp, TrendDown, Brain, Moon, BookOpen, Users } from '@phosphor-icons/react'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'

import { agentsApi, resultsApi } from '../api/client'
import { BentoGrid, BentoCard } from '../components/BentoGrid'
import { DayStoryCard } from '../components/DayStoryCard'
import { ClassOverviewCard } from '../components/ClassOverviewCard'
import { StudentInteractionCard } from '../components/StudentInteractionCard'
import { TrendComparisonCard } from '../components/TrendComparisonCard'
import { SkeletonCard } from '../design-system'
import { formatScore } from '../utils/format'

/**
 * 故事驱动的主页面
 *
 * 展示方式：
 * - Bento Box 动态网格布局
 * - 大卡片：班级概览、趋势对比
 * - 小卡片：单个学生故事
 * - 点击卡片展开详情（成绩曲线、关系、决策历史）
 */
export function StoryPage() {
  const [agents, setAgents] = useState([])
  const [compareData, setCompareData] = useState({ summary: {}, agents: [] })
  const [loading, setLoading] = useState(true)
  const [selectedAgent, setSelectedAgent] = useState(null)
  const [agentHistory, setAgentHistory] = useState({ A: [], B: [] })
  const [filter, setFilter] = useState('all')
  const [daySummary, setDaySummary] = useState(null)
  const [status, setStatus] = useState(null)

  // 获取数据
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

  // 生成故事卡片数据
  const storyCards = useMemo(() => {
    if (agents.length === 0) return []

    return agents.map((agent) => {
      const mood = agent.mood || 0.5
      const anxiety = agent.anxiety_level || 0.5
      const score = agent.score || 0
      const scoreDelta = agent.score_delta || 0
      const decision = agent.last_decision || ''
      const sleep = agent.sleep_hours || 6.5

      // 计算重要性
      let importance = 0.5
      if (Math.abs(scoreDelta) > 10) importance += 0.3
      if (mood < 0.3 || mood > 0.8) importance += 0.2
      if (anxiety > 0.7) importance += 0.2
      if (decision.includes('崩溃') || decision.includes('突破')) importance += 0.3
      if (agent.exam_score) importance += 0.2

      // 情绪标签
      let moodTag = 'neutral'
      if (mood > 0.7 && anxiety < 0.4) moodTag = 'positive'
      else if (mood < 0.4 || anxiety > 0.7) moodTag = 'negative'

      return {
        id: agent.id,
        agent,
        importance: Math.min(importance, 1),
        moodTag,
        scoreDelta,
        decision,
        day: agent.day || 0,
        timeline: 'A',
      }
    }).sort((a, b) => b.importance - a.importance)
  }, [agents])

  // 过滤卡片
  const filteredCards = useMemo(() => {
    if (filter === 'all') return storyCards
    return storyCards.filter((card) => card.moodTag === filter)
  }, [storyCards, filter])

  // 统计数据
  const stats = useMemo(() => {
    const avgMood = agents.reduce((sum, a) => sum + (a.mood || 0), 0) / (agents.length || 1)
    const avgAnxiety = agents.reduce((sum, a) => sum + (a.anxiety_level || 0), 0) / (agents.length || 1)
    const avgScore = agents.reduce((sum, a) => sum + (a.score || 0), 0) / (agents.length || 1)
    const positiveCount = storyCards.filter((c) => c.moodTag === 'positive').length
    const negativeCount = storyCards.filter((c) => c.moodTag === 'negative').length
    return { avgMood, avgAnxiety, avgScore, positiveCount, negativeCount }
  }, [agents, storyCards])

  // 获取学生历史
  const fetchAgentHistory = useCallback(async (agentId) => {
    try {
      const [resA, resB] = await Promise.all([
        agentsApi.history(agentId, { timeline: 'A', metrics: 'score,mood,anxiety_level,day', limit: 30 }),
        agentsApi.history(agentId, { timeline: 'B', metrics: 'score,mood,anxiety_level,day', limit: 30 }),
      ])
      setAgentHistory({
        A: Array.isArray(resA.data) ? resA.data : [],
        B: Array.isArray(resB.data) ? resB.data : [],
      })
    } catch {
      setAgentHistory({ A: [], B: [] })
    }
  }, [])

  // 处理卡片点击
  const handleCardClick = useCallback((agent) => {
    setSelectedAgent(agent)
    fetchAgentHistory(agent.id)
  }, [fetchAgentHistory])

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'var(--color-canvas)' }}>
      {/* 顶部状态栏 */}
      <Box sx={{
        position: 'sticky',
        top: 0,
        zIndex: 100,
        bgcolor: 'var(--color-surface)',
        borderBottom: '1px solid var(--color-border)',
        px: 3,
        py: 1.5,
      }}>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', maxWidth: 1400, mx: 'auto' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            <Typography variant="h6" sx={{ fontWeight: 700, color: 'var(--color-text)' }}>
              若知如此 — 学生成长故事
            </Typography>
            <Chip
              label={`${agents.length} 名学生`}
              size="small"
              sx={{ bgcolor: 'var(--color-accent-light)', color: 'var(--color-accent)', fontWeight: 600 }}
            />
          </Box>

          {/* 过滤器 */}
          <Box sx={{ display: 'flex', gap: 1 }}>
            {[
              { key: 'all', label: '全部', count: storyCards.length },
              { key: 'positive', label: '积极', count: stats.positiveCount },
              { key: 'negative', label: '需关注', count: stats.negativeCount },
            ].map((f) => (
              <Chip
                key={f.key}
                label={`${f.label} ${f.count}`}
                size="small"
                onClick={() => setFilter(f.key)}
                sx={{
                  cursor: 'pointer',
                  bgcolor: filter === f.key ? 'var(--color-text)' : 'var(--color-surface-muted)',
                  color: filter === f.key ? 'var(--color-surface)' : 'var(--color-text-muted)',
                  fontWeight: 600,
                  '&:hover': { bgcolor: filter === f.key ? 'var(--color-text)' : 'var(--color-border)' },
                }}
              />
            ))}
          </Box>
        </Box>
      </Box>

      {/* 主内容区 */}
      <Box sx={{ maxWidth: 1400, mx: 'auto', px: 3, py: 3 }}>
        <BentoGrid>
          {/* 班级概览 - 大卡片 */}
          <BentoCard size="large">
            <ClassOverviewCard
              agents={agents}
              daySummary={daySummary}
              status={status}
            />
          </BentoCard>

          {/* 学生互动 - 中卡片 */}
          <BentoCard size="medium">
            <StudentInteractionCard agents={agents} />
          </BentoCard>

          {/* 趋势对比 - 中卡片 */}
          <BentoCard size="medium">
            <TrendComparisonCard compareData={compareData} agents={agents} />
          </BentoCard>

          {/* 学生故事卡片 */}
          {loading ? (
            <>
              <BentoCard size="small"><SkeletonCard /></BentoCard>
              <BentoCard size="small"><SkeletonCard /></BentoCard>
              <BentoCard size="small"><SkeletonCard /></BentoCard>
            </>
          ) : (
            filteredCards.map((card) => (
              <BentoCard
                key={card.id}
                size={card.importance > 0.7 ? 'large' : card.importance > 0.4 ? 'medium' : 'small'}
              >
                <DayStoryCard card={card} onClick={() => handleCardClick(card.agent)} />
              </BentoCard>
            ))
          )}
        </BentoGrid>
      </Box>

      {/* 学生详情弹窗 */}
      <StudentDetailDialog
        open={Boolean(selectedAgent)}
        agent={selectedAgent}
        history={agentHistory}
        compareData={compareData}
        onClose={() => setSelectedAgent(null)}
      />
    </Box>
  )
}


/**
 * 学生详情弹窗
 *
 * 展示：
 * - 成绩曲线（A/B 对比）
 * - 决策历史
 * - 关系信息
 */
function StudentDetailDialog({ open, agent, history, compareData, onClose }) {
  if (!agent) return null

  const agentCompare = compareData?.agents?.find((a) => a.agent_id === agent.id)
  const chartData = useMemo(() => {
    const maxLen = Math.max(history.A.length, history.B.length)
    return Array.from({ length: maxLen }, (_, i) => ({
      day: i + 1,
      scoreA: Number(history.A[i]?.score || 0),
      scoreB: Number(history.B[i]?.score || 0),
      moodA: Number(history.A[i]?.mood || 0),
      moodB: Number(history.B[i]?.mood || 0),
    }))
  }, [history])

  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth="md"
      fullWidth
      PaperProps={{
        sx: {
          borderRadius: 'var(--radius-xl)',
          bgcolor: 'var(--color-surface)',
          border: '1px solid var(--color-border)',
          maxHeight: '80vh',
        },
      }}
    >
      <DialogTitle sx={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        borderBottom: '1px solid var(--color-border)',
        pb: 2,
      }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <Box sx={{
            width: 40, height: 40, borderRadius: '50%',
            bgcolor: 'var(--color-accent-light)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontWeight: 700, fontSize: 16, color: 'var(--color-accent)',
          }}>
            {agent.name?.charAt(0) || '?'}
          </Box>
          <Box>
            <Typography variant="h6" sx={{ fontWeight: 700 }}>{agent.name}</Typography>
            <Typography variant="caption" sx={{ color: 'var(--color-text-muted)' }}>
              {agent.archetype || ''}
            </Typography>
          </Box>
        </Box>
        <IconButton onClick={onClose}><X size={20} /></IconButton>
      </DialogTitle>

      <DialogContent sx={{ p: 3 }}>
        {/* A/B 对比 */}
        {agentCompare && (
          <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2, mb: 3 }}>
            <CompareCard
              label="Timeline A"
              color="var(--color-timeline-a)"
              score={agentCompare.score_a}
              tier={agentCompare.university_tier_a}
            />
            <CompareCard
              label="Timeline B"
              color="var(--color-timeline-b)"
              score={agentCompare.score_b}
              tier={agentCompare.university_tier_b}
              delta={agentCompare.score_delta}
            />
          </Box>
        )}

        {/* 成绩曲线 */}
        {chartData.length > 0 && (
          <Box sx={{ mb: 3 }}>
            <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>成绩趋势</Typography>
            <Box sx={{ width: '100%', height: 200 }}>
              <ResponsiveContainer>
                <LineChart data={chartData}>
                  <XAxis dataKey="day" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Line type="monotone" dataKey="scoreA" stroke="var(--color-timeline-a)" dot={false} strokeWidth={2} name="A" />
                  <Line type="monotone" dataKey="scoreB" stroke="var(--color-timeline-b)" dot={false} strokeWidth={2} name="B" />
                </LineChart>
              </ResponsiveContainer>
            </Box>
          </Box>
        )}

        {/* 当前状态 */}
        <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 1.5, mb: 3 }}>
          <StatMini label="分数" value={formatScore(agent.score || 0)} />
          <StatMini label="情绪" value={(agent.mood || 0).toFixed(2)} />
          <StatMini label="焦虑" value={(agent.anxiety_level || 0).toFixed(2)} />
          <StatMini label="睡眠" value={`${(agent.sleep_hours || 0).toFixed(1)}h`} />
          <StatMini label="学习" value={`${(agent.study_hours || 0).toFixed(1)}h`} />
          <StatMini label="考试" value={agent.exam_score ? formatScore(agent.exam_score) : '-'} />
        </Box>

        {/* 最近决策 */}
        {agent.last_decision && agent.last_decision !== '尚未开始模拟' && (
          <Box>
            <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>最近决策</Typography>
            <Box sx={{
              p: 2, borderRadius: 'var(--radius-md)',
              bgcolor: 'var(--color-surface-muted)',
              border: '1px solid var(--color-border-light)',
            }}>
              <Typography variant="body2" sx={{ color: 'var(--color-text)', lineHeight: 1.6 }}>
                {agent.last_decision}
              </Typography>
            </Box>
          </Box>
        )}
      </DialogContent>
    </Dialog>
  )
}


function CompareCard({ label, color, score, tier, delta }) {
  return (
    <Box sx={{
      p: 2, borderRadius: 'var(--radius-md)',
      border: `2px solid ${color}`,
      bgcolor: 'var(--color-surface-muted)',
    }}>
      <Typography variant="caption" sx={{ fontWeight: 600, color }}>{label}</Typography>
      <Typography variant="h5" sx={{ fontWeight: 700, color: 'var(--color-text)', mt: 0.5 }}>
        {formatScore(score || 0)}
        {delta != null && (
          <Typography component="span" variant="caption" sx={{
            ml: 1, color: delta >= 0 ? 'var(--color-success)' : 'var(--color-danger)',
          }}>
            {delta >= 0 ? '+' : ''}{formatScore(delta)}
          </Typography>
        )}
      </Typography>
      {tier && (
        <Chip label={`${tier} 档`} size="small" sx={{ mt: 0.5, fontWeight: 600 }} />
      )}
    </Box>
  )
}


function StatMini({ label, value }) {
  return (
    <Box sx={{
      p: 1, borderRadius: 'var(--radius-sm)',
      bgcolor: 'var(--color-surface-muted)',
      textAlign: 'center',
    }}>
      <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', fontSize: 10 }}>{label}</Typography>
      <Typography variant="body2" sx={{ fontWeight: 700, color: 'var(--color-text)' }}>{value}</Typography>
    </Box>
  )
}
