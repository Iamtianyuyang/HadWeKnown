import { useEffect, useMemo, useState, useCallback, useRef } from 'react'

import { Box, Chip, IconButton, Typography } from '@mui/material'
import { ArrowsClockwise, Funnel, ChartLine, Users, TrendUp } from '@phosphor-icons/react'

import { agentsApi, simulationApi } from '../api/client'
import { BentoGrid, BentoCard } from '../components/BentoGrid'
import { DayStoryCard } from '../components/DayStoryCard'
import { ClassOverviewCard } from '../components/ClassOverviewCard'
import { StudentInteractionCard } from '../components/StudentInteractionCard'
import { TrendComparisonCard } from '../components/TrendComparisonCard'
import { SkeletonCard } from '../design-system'

/**
 * 故事驱动的主页面
 *
 * 以卡片流形式展示学生成长故事：
 * - Bento Box 动态网格布局
 * - 拟物化卡片设计
 * - 班级对比、学生互动、趋势对比
 */
export function StoryPage({ dayData, daySummary, events, status, compareData }) {
  const [agents, setAgents] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedAgent, setSelectedAgent] = useState(null)
  const [filter, setFilter] = useState('all') // all, positive, negative, neutral
  const feedRef = useRef(null)

  // 获取学生数据
  useEffect(() => {
    setLoading(true)
    agentsApi.list()
      .then((r) => {
        setAgents(r.data || [])
        setLoading(false)
      })
      .catch(() => setLoading(false))
  }, [dayData])

  // 生成每日故事卡片数据
  const storyCards = useMemo(() => {
    if (!dayData?.agents || dayData.agents.length === 0) return []

    const cards = dayData.agents.map((agent) => {
      const mood = agent.mood || 0.5
      const anxiety = agent.anxiety_level || 0.5
      const score = agent.score || 0
      const scoreDelta = agent.score_delta || 0
      const decision = agent.decision || ''
      const sleep = agent.sleep_hours || 6.5

      // 计算卡片重要性（决定卡片大小）
      let importance = 0.5
      if (Math.abs(scoreDelta) > 10) importance += 0.3
      if (mood < 0.3 || mood > 0.8) importance += 0.2
      if (anxiety > 0.7) importance += 0.2
      if (decision.includes('崩溃') || decision.includes('突破')) importance += 0.3
      if (agent.exam_score) importance += 0.2

      // 计算情绪标签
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
        day: dayData.day || 0,
        timeline: dayData.timeline || 'A',
      }
    })

    // 按重要性排序
    return cards.sort((a, b) => b.importance - a.importance)
  }, [dayData])

  // 过滤卡片
  const filteredCards = useMemo(() => {
    if (filter === 'all') return storyCards
    return storyCards.filter((card) => card.moodTag === filter)
  }, [storyCards, filter])

  // 处理卡片点击
  const handleCardClick = useCallback((agent) => {
    setSelectedAgent(agent)
  }, [])

  // 统计数据
  const stats = useMemo(() => {
    const agents = dayData?.agents || []
    const avgMood = agents.reduce((sum, a) => sum + (a.mood || 0), 0) / (agents.length || 1)
    const avgAnxiety = agents.reduce((sum, a) => sum + (a.anxiety_level || 0), 0) / (agents.length || 1)
    const avgScore = agents.reduce((sum, a) => sum + (a.score || 0), 0) / (agents.length || 1)
    const positiveCount = storyCards.filter((c) => c.moodTag === 'positive').length
    const negativeCount = storyCards.filter((c) => c.moodTag === 'negative').length

    return { avgMood, avgAnxiety, avgScore, positiveCount, negativeCount }
  }, [dayData, storyCards])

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
              学生成长故事
            </Typography>
            <Chip
              label={`Day ${dayData?.day || 0}`}
              size="small"
              sx={{
                bgcolor: 'var(--color-accent-light)',
                color: 'var(--color-accent)',
                fontWeight: 600,
              }}
            />
            <Chip
              label={`TL ${dayData?.timeline || 'A'}`}
              size="small"
              sx={{
                bgcolor: dayData?.timeline === 'A' ? 'var(--color-timeline-a-light)' : 'var(--color-timeline-b-light)',
                color: dayData?.timeline === 'A' ? 'var(--color-timeline-a)' : 'var(--color-timeline-b)',
                fontWeight: 600,
              }}
            />
          </Box>

          {/* 过滤器 */}
          <Box sx={{ display: 'flex', gap: 1 }}>
            {[
              { key: 'all', label: '全部', count: storyCards.length },
              { key: 'positive', label: '积极', count: stats.positiveCount },
              { key: 'negative', label: '消极', count: stats.negativeCount },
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
        {/* Bento Box 网格 */}
        <BentoGrid>
          {/* 班级概览卡片 - 大卡片 */}
          <BentoCard size="large">
            <ClassOverviewCard
              agents={dayData?.agents || []}
              daySummary={daySummary}
              status={status}
            />
          </BentoCard>

          {/* 学生互动卡片 - 中卡片 */}
          <BentoCard size="medium">
            <StudentInteractionCard
              agents={dayData?.agents || []}
              events={events}
            />
          </BentoCard>

          {/* 趋势对比卡片 - 中卡片 */}
          <BentoCard size="medium">
            <TrendComparisonCard
              compareData={compareData}
              agents={dayData?.agents || []}
            />
          </BentoCard>

          {/* 每日故事卡片 - 动态大小 */}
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
                <DayStoryCard
                  card={card}
                  onClick={() => handleCardClick(card.agent)}
                />
              </BentoCard>
            ))
          )}
        </BentoGrid>
      </Box>
    </Box>
  )
}
