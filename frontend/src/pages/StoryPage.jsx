import { useEffect, useMemo, useState, useCallback } from 'react'

import { Box, Chip, Dialog, DialogContent, DialogTitle, IconButton, Typography } from '@mui/material'
import { X, TrendUp, TrendDown, Brain, Moon, BookOpen, Users } from '@phosphor-icons/react'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'

import { agentsApi, resultsApi, simulationApi } from '../api/client'
import { BentoGrid, BentoCard } from '../components/BentoGrid'
import { DayStoryCard } from '../components/DayStoryCard'
import { ClassOverviewCard } from '../components/ClassOverviewCard'
import { StudentInteractionCard } from '../components/StudentInteractionCard'
import { TrendComparisonCard } from '../components/TrendComparisonCard'
import { ProgressBar, StatusBadge } from '../components/ui'
import { SkeletonCard } from '../design-system'
import { extractNarrative, formatScore } from '../utils/format'

/**
 * 故事驱动的主页面
 *
 * 展示方式：
 * - Timeline A/B 切换
 * - Bento Box 动态网格布局
 * - 大卡片：班级概览、趋势对比
 * - 小卡片：单个学生故事
 * - 点击卡片展开详情
 */
export function StoryPage({ dayData, daySummary, events, status: wsStatus, compareData: wsCompareData }) {
  const [agentsA, setAgentsA] = useState([])
  const [agentsB, setAgentsB] = useState([])
  const [compareData, setCompareData] = useState({ summary: {}, agents: [] })
  const [loading, setLoading] = useState(true)
  const [selectedAgent, setSelectedAgent] = useState(null)
  const [agentHistory, setAgentHistory] = useState({ A: [], B: [] })
  const [filter, setFilter] = useState('all')
  const [timeline, setTimeline] = useState('A')  // 'A' 或 'B'
  const [simStatus, setSimStatus] = useState(null)
  const [timelineBAvailable, setTimelineBAvailable] = useState(false)

  // 获取初始数据
  useEffect(() => {
    setLoading(true)
    Promise.all([
      agentsApi.list(),
      simulationApi.getStatus(),
    ]).then(([agentsRes, statusRes]) => {
      const status = statusRes.data || {}
      setSimStatus(status)

      // Timeline A 数据（当前学生状态）
      setAgentsA(agentsRes.data || [])

      // 检查 Timeline B 是否可用
      const isDoneAll = status.status === 'done'
      const isDoneA = status.status === 'done_a'
      setTimelineBAvailable(isDoneAll || isDoneA)

      // 只有仿真完成时才获取对比数据
      if (isDoneAll || isDoneA) {
        resultsApi.getCompare().then((compareRes) => {
          setCompareData(compareRes.data || { summary: {}, agents: [] })
        }).catch(() => {})

        // B 线优先拉取真实状态（后端 replay 恢复），失败时回退 compare 合成
        agentsApi.list({ timeline: 'B' }).then((res) => {
          if (Array.isArray(res.data) && res.data.length > 0) {
            setAgentsB(res.data)
          }
        }).catch(() => {})
      } else {
        setAgentsB([])
        setCompareData({ summary: {}, agents: [] })
      }

      setLoading(false)
    }).catch(() => setLoading(false))
  }, [])

  // 当收到WebSocket数据时，更新本地状态（按 timeline 分流，避免 B 线覆盖 A 线）
  useEffect(() => {
    if (dayData?.agents && Array.isArray(dayData.agents)) {
      // 从WebSocket数据中提取最新的学生状态
      const updatedAgents = dayData.agents.map(agent => ({
        id: agent.id,
        name: agent.name,
        score: agent.score,
        mood: agent.mood,
        anxiety_level: agent.anxiety_level,
        sleep_hours: agent.sleep_hours,
        study_hours: agent.study_hours,
        last_decision: agent.last_decision,
        archetype: agent.archetype,
        exam_score: agent.exam_score,
        score_delta: agent.score_delta,
        had_future_memory: agent.had_future_memory,
      }))
      const tl = String(dayData.timeline || 'A').toUpperCase()
      if (tl === 'B') {
        setAgentsB(updatedAgents)
      } else {
        setAgentsA(updatedAgents)
      }
    }
  }, [dayData])

  // 更新模拟状态
  useEffect(() => {
    if (wsStatus) {
      setSimStatus(wsStatus)
      const isDoneAll = wsStatus.status === 'done'
      const isDoneA = wsStatus.status === 'done_a'
      setTimelineBAvailable(isDoneAll || isDoneA)
    }
  }, [wsStatus])

  // 更新对比数据
  useEffect(() => {
    if (wsCompareData && wsCompareData.agents) {
      setCompareData(wsCompareData)
    }
  }, [wsCompareData])

  // 当前时间线的 agents
  const currentAgents = timeline === 'A' ? agentsA : agentsB

  // 生成故事卡片数据
  const storyCards = useMemo(() => {
    if (currentAgents.length === 0) return []

    return currentAgents.map((agent) => {
      const mood = agent.mood || 0.5
      const anxiety = agent.anxiety_level || 0.5
      const score = agent.score || 0
      const scoreDelta = agent.score_delta || 0
      const decision = agent.last_decision || ''
      const decisionText = extractNarrative(decision)

      // 计算重要性
      let importance = 0.5
      if (Math.abs(scoreDelta) > 10) importance += 0.3
      if (mood < 0.3 || mood > 0.8) importance += 0.2
      if (anxiety > 0.7) importance += 0.2
      if (decisionText.includes('崩溃') || decisionText.includes('突破')) importance += 0.3
      if (agent.exam_score) importance += 0.2
      if (agent.had_future_memory) importance += 0.15  // 有未来记忆的更重要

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
        timeline,
      }
    }).sort((a, b) => b.importance - a.importance)
  }, [currentAgents, timeline])

  // 过滤卡片
  const filteredCards = useMemo(() => {
    if (filter === 'all') return storyCards
    return storyCards.filter((card) => card.moodTag === filter)
  }, [storyCards, filter])

  // 统计数据
  const stats = useMemo(() => {
    const avgMood = currentAgents.reduce((sum, a) => sum + (a.mood || 0), 0) / (currentAgents.length || 1)
    const avgAnxiety = currentAgents.reduce((sum, a) => sum + (a.anxiety_level || 0), 0) / (currentAgents.length || 1)
    const avgScore = currentAgents.reduce((sum, a) => sum + (a.score || 0), 0) / (currentAgents.length || 1)
    const positiveCount = storyCards.filter((c) => c.moodTag === 'positive').length
    const negativeCount = storyCards.filter((c) => c.moodTag === 'negative').length
    return { avgMood, avgAnxiety, avgScore, positiveCount, negativeCount }
  }, [currentAgents, storyCards])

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
  const handleCardClick = useCallback(async (agent) => {
    // 尝试获取最新的学生数据
    try {
      const res = await agentsApi.get(agent.id)
      if (res.data) {
        setSelectedAgent(res.data)
      } else {
        setSelectedAgent(agent)
      }
    } catch (err) {
      // 如果API调用失败（如仿真未运行），使用现有数据
      setSelectedAgent(agent)
    }
    fetchAgentHistory(agent.id)
  }, [fetchAgentHistory])

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'var(--color-canvas)' }}>
      {/* 顶部状态栏 */}
      <Box sx={{
        position: 'sticky', top: 0, zIndex: 100,
        bgcolor: 'var(--color-surface)',
        borderBottom: '1px solid var(--color-border)',
        px: 3, py: 1.5,
      }}>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', maxWidth: 1400, mx: 'auto' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, minWidth: 0 }}>
            <Typography variant="h6" sx={{ fontWeight: 700, color: 'var(--color-text)', whiteSpace: 'nowrap' }}>
              若知如此
            </Typography>
            <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', display: { xs: 'none', md: 'block' } }}>
              学生成长故事
            </Typography>
            <StatusBadge status={simStatus?.status} />
            <Chip
              label={`${currentAgents.length} 名学生`}
              size="small"
              sx={{ bgcolor: 'var(--color-accent-light)', color: 'var(--color-accent)', fontWeight: 600 }}
            />
          </Box>

          {/* Timeline 切换 + 过滤器 */}
          <Box sx={{ display: 'flex', gap: 1 }}>
            {/* Timeline 切换 */}
            {['A', 'B'].map((tl) => {
              const isAvailable = tl === 'A' || timelineBAvailable
              return (
                <Chip
                  key={tl}
                  label={`Timeline ${tl}${!isAvailable ? ' (未开始)' : ''}`}
                  size="small"
                  onClick={() => isAvailable && setTimeline(tl)}
                  sx={{
                    cursor: isAvailable ? 'pointer' : 'not-allowed',
                    bgcolor: timeline === tl
                      ? (tl === 'A' ? 'var(--color-timeline-a)' : 'var(--color-timeline-b)')
                      : 'var(--color-surface-muted)',
                    color: timeline === tl ? '#fff' : 'var(--color-text-muted)',
                    fontWeight: 600,
                    opacity: isAvailable ? 1 : 0.5,
                    '&:hover': {
                      bgcolor: timeline === tl
                        ? (tl === 'A' ? 'var(--color-timeline-a)' : 'var(--color-timeline-b)')
                        : isAvailable ? 'var(--color-border)' : 'var(--color-surface-muted)',
                    },
                  }}
                />
              )
            })}

            {/* 分隔线 */}
            <Box sx={{ width: 1, height: 24, bgcolor: 'var(--color-border)', alignSelf: 'center' }} />

            {/* 情绪过滤 */}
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
        {/* 模拟进度条（未启动时不显示） */}
        {simStatus?.status && simStatus?.status !== 'idle' && simStatus?.total_days > 0 && (
          <Box sx={{
            mb: 2, px: 2.5, py: 1.5,
            bgcolor: 'var(--color-surface)', border: '1px solid var(--color-border)',
            borderRadius: 'var(--radius-xl)', boxShadow: 'var(--shadow-card)',
          }}>
            <ProgressBar
              current={simStatus?.current_day ?? 0}
              total={simStatus?.total_days ?? 1}
              timeline={timeline}
            />
          </Box>
        )}
        <BentoGrid>
          {/* 班级概览 - 大卡片 */}
          <BentoCard size="large">
            <ClassOverviewCard
              agents={currentAgents}
              timeline={timeline}
            />
          </BentoCard>

          {/* 学生互动 - 中卡片 */}
          <BentoCard size="medium">
            <StudentInteractionCard agents={currentAgents} events={events} />
          </BentoCard>

          {/* 趋势对比 - 中卡片 */}
          <BentoCard size="medium">
            <TrendComparisonCard compareData={compareData} agents={currentAgents} />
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
                key={`${card.id}-${timeline}`}
                size="medium"
                sx={card.importance > 0.7 ? {
                  border: '1.5px solid var(--color-accent)',
                  boxShadow: 'var(--shadow-elevated)',
                } : card.importance > 0.4 ? {
                  border: '1.5px solid var(--color-accent-light)',
                } : {}}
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
        timelineBAvailable={timelineBAvailable}
        onClose={() => setSelectedAgent(null)}
      />
    </Box>
  )
}


/**
 * 学生详情弹窗 - 优化版
 */
function StudentDetailDialog({ open, agent, history, compareData, timelineBAvailable, onClose }) {
  // 所有 hooks 必须在条件 return 之前（React Hooks 规则）
  const agentCompare = compareData?.agents?.find((a) => a.agent_id === agent?.id)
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

  if (!agent) return null

  // 计算情绪状态
  const mood = agent.mood || 0.5
  const anxiety = agent.anxiety_level || 0.5
  const getMoodColor = (m) => m > 0.7 ? 'var(--color-success)' : m > 0.4 ? 'var(--color-warning)' : 'var(--color-danger)'
  const getAnxietyColor = (a) => a > 0.7 ? 'var(--color-danger)' : a > 0.4 ? 'var(--color-warning)' : 'var(--color-success)'
  const getMoodLabel = (m) => m > 0.7 ? '积极' : m > 0.4 ? '平稳' : '低落'
  const getAnxietyLabel = (a) => a > 0.7 ? '高焦虑' : a > 0.4 ? '中等' : '放松'

  // 计算成绩等级
  const score = agent.score || 0
  const getScoreGrade = (s) => {
    if (s >= 650) return { label: 'S级', color: 'var(--color-success)' }
    if (s >= 600) return { label: 'A级', color: 'var(--color-info)' }
    if (s >= 550) return { label: 'B级', color: 'var(--color-warning)' }
    if (s >= 480) return { label: 'C级', color: 'var(--color-text-muted)' }
    return { label: 'D级', color: 'var(--color-danger)' }
  }
  const scoreGrade = getScoreGrade(score)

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
          maxHeight: '85vh',
          overflow: 'hidden',
        },
      }}
    >
      {/* 头部 - 学生信息卡片 */}
      <Box sx={{
        p: 3, pb: 2,
        background: 'linear-gradient(135deg, var(--color-accent-light) 0%, var(--color-surface) 100%)',
        borderBottom: '1px solid var(--color-border)',
      }}>
        <Box sx={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            {/* 头像 */}
            <Box sx={{
              width: 56, height: 56, borderRadius: '16px',
              bgcolor: getMoodColor(mood),
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              fontWeight: 700, fontSize: 22, color: '#fff',
              boxShadow: '0 4px 12px rgba(0,0,0,0.15)',
            }}>
              {agent.name?.charAt(0) || '?'}
            </Box>
            <Box>
              <Typography variant="h5" sx={{ fontWeight: 700, color: 'var(--color-text)' }}>
                {agent.name}
              </Typography>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mt: 0.5 }}>
                <Chip
                  label={agent.archetype || '学生'}
                  size="small"
                  sx={{
                    height: 22,
                    fontSize: 11,
                    fontWeight: 600,
                    bgcolor: 'var(--color-surface)',
                    color: 'var(--color-text-secondary)',
                  }}
                />
                {agent.had_future_memory && (
                  <Chip
                    label="有未来记忆"
                    size="small"
                    sx={{
                      height: 22,
                      fontSize: 11,
                      fontWeight: 600,
                      bgcolor: 'var(--color-info-light)',
                      color: 'var(--color-info)',
                    }}
                  />
                )}
              </Box>
            </Box>
          </Box>
          <IconButton onClick={onClose} sx={{ mt: -1 }}>
            <X size={20} />
          </IconButton>
        </Box>

        {/* 成绩等级徽章 */}
        <Box sx={{ mt: 2, display: 'flex', alignItems: 'center', gap: 2 }}>
          <Box sx={{
            px: 2, py: 1, borderRadius: 'var(--radius-md)',
            bgcolor: scoreGrade.color,
            color: '#fff',
            fontWeight: 700,
            fontSize: 14,
            boxShadow: '0 2px 8px rgba(0,0,0,0.15)',
          }}>
            {scoreGrade.label}
          </Box>
          <Typography variant="h4" sx={{ fontWeight: 700, color: 'var(--color-text)' }}>
            {formatScore(score)}
          </Typography>
          <Typography variant="body2" sx={{ color: 'var(--color-text-muted)' }}>
            分
          </Typography>
        </Box>
      </Box>

      <DialogContent sx={{ p: 3, overflow: 'auto' }}>
        {/* A/B 对比 - Timeline 卡片 */}
        {agentCompare ? (
          <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2, mb: 3 }}>
            <CompareCard
              label="Timeline A"
              color="var(--color-timeline-a)"
              score={agentCompare.score_a}
              tier={agentCompare.university_tier_a}
              note="无未来记忆"
            />
            <CompareCard
              label="Timeline B"
              color="var(--color-timeline-b)"
              score={agentCompare.score_b}
              tier={agentCompare.university_tier_b}
              delta={agentCompare.score_delta}
              note="有未来记忆"
            />
          </Box>
        ) : (
          <Box sx={{
            p: 2.5, mb: 3, borderRadius: 'var(--radius-lg)',
            bgcolor: 'linear-gradient(135deg, var(--color-surface-muted) 0%, var(--color-surface) 100%)',
            border: '1px dashed var(--color-border)',
            textAlign: 'center',
          }}>
            <Typography variant="body2" sx={{ color: 'var(--color-text-muted)', fontWeight: 500 }}>
              Timeline B 尚未开始运行
            </Typography>
            <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', display: 'block', mt: 0.5 }}>
              完成 Timeline A 后将自动生成对比数据
            </Typography>
          </Box>
        )}

        {/* 成绩曲线 */}
        {chartData.length > 0 && timelineBAvailable && (
          <Box sx={{ mb: 3 }}>
            <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1, color: 'var(--color-text)' }}>
              成绩趋势
            </Typography>
            <Box sx={{
              width: '100%', height: 200,
              bgcolor: 'var(--color-surface-muted)',
              borderRadius: 'var(--radius-md)',
              p: 1,
            }}>
              <ResponsiveContainer>
                <LineChart data={chartData}>
                  <XAxis dataKey="day" tick={{ fontSize: 11 }} stroke="var(--color-border)" />
                  <YAxis tick={{ fontSize: 11 }} stroke="var(--color-border)" />
                  <Tooltip
                    contentStyle={{
                      bgcolor: 'var(--color-surface)',
                      border: '1px solid var(--color-border)',
                      borderRadius: 'var(--radius-md)',
                    }}
                  />
                  <Line type="monotone" dataKey="scoreA" stroke="var(--color-timeline-a)" dot={false} strokeWidth={2} name="Timeline A" />
                  <Line type="monotone" dataKey="scoreB" stroke="var(--color-timeline-b)" dot={false} strokeWidth={2} name="Timeline B" strokeDasharray="5 5" />
                </LineChart>
              </ResponsiveContainer>
            </Box>
          </Box>
        )}

        {/* 状态指标卡片 - 优化版 */}
        <Box sx={{ mb: 3 }}>
          <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1.5, color: 'var(--color-text)' }}>
            当前状态
          </Typography>
          <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 1.5 }}>
            {/* 情绪指标 */}
            <StatCard
              label="情绪"
              value={getMoodLabel(mood)}
              detail={(mood * 100).toFixed(0) + '%'}
              color={getMoodColor(mood)}
              progress={mood}
            />
            {/* 焦虑指标 */}
            <StatCard
              label="焦虑"
              value={getAnxietyLabel(anxiety)}
              detail={(anxiety * 100).toFixed(0) + '%'}
              color={getAnxietyColor(anxiety)}
              progress={anxiety}
            />
            {/* 睡眠 */}
            <StatCard
              label="睡眠"
              value={`${(agent.sleep_hours || 0).toFixed(1)}h`}
              detail="每日"
              color="var(--color-info)"
              progress={(agent.sleep_hours || 0) / 10}
            />
            {/* 学习 */}
            <StatCard
              label="学习"
              value={`${(agent.study_hours || 0).toFixed(1)}h`}
              detail="每日"
              color="var(--color-accent)"
              progress={(agent.study_hours || 0) / 12}
            />
            {/* 考试 */}
            <StatCard
              label="考试"
              value={agent.exam_score ? formatScore(agent.exam_score) : '暂无'}
              detail={agent.exam_score ? '最近一次' : '未考试'}
              color="var(--color-text-secondary)"
              progress={agent.exam_score ? agent.exam_score / 750 : 0}
            />
            {/* 学生ID */}
            <StatCard
              label="ID"
              value={agent.id || '-'}
              detail="唯一标识"
              color="var(--color-text-muted)"
              progress={0}
            />
          </Box>
        </Box>

        {/* 最近决策（显示叙事文本而非原始 JSON） */}
        {agent.last_decision && agent.last_decision !== '尚未开始模拟' && (
          <Box>
            <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1, color: 'var(--color-text)' }}>
              最近决策
            </Typography>
            <Box sx={{
              p: 2.5, borderRadius: 'var(--radius-lg)',
              bgcolor: 'var(--color-surface-muted)',
              border: '1px solid var(--color-border-light)',
              borderLeft: '3px solid var(--color-accent)',
            }}>
              <Typography variant="body2" sx={{ color: 'var(--color-text)', lineHeight: 1.8 }}>
                {extractNarrative(agent.last_decision)}
              </Typography>
            </Box>
          </Box>
        )}

        {/* 背景故事（如果有） */}
        {agent.background && (
          <Box sx={{ mt: 2 }}>
            <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1, color: 'var(--color-text)' }}>
              背景故事
            </Typography>
            <Box sx={{
              p: 2.5, borderRadius: 'var(--radius-lg)',
              bgcolor: 'var(--color-surface-muted)',
              border: '1px solid var(--color-border-light)',
            }}>
              <Typography variant="body2" sx={{ color: 'var(--color-text-secondary)', lineHeight: 1.8 }}>
                {agent.background}
              </Typography>
            </Box>
          </Box>
        )}
      </DialogContent>
    </Dialog>
  )
}


function CompareCard({ label, color, score, tier, delta, note }) {
  return (
    <Box sx={{
      p: 2, borderRadius: 'var(--radius-md)',
      border: `2px solid ${color}`,
      bgcolor: 'var(--color-surface-muted)',
    }}>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <Typography variant="caption" sx={{ fontWeight: 600, color }}>{label}</Typography>
        {note && <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', fontSize: 10 }}>{note}</Typography>}
      </Box>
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


/**
 * 统计卡片组件 - 优化版
 */
function StatCard({ label, value, detail, color, progress }) {
  return (
    <Box sx={{
      p: 2, borderRadius: 'var(--radius-lg)',
      bgcolor: 'var(--color-surface-muted)',
      border: '1px solid var(--color-border-light)',
      transition: 'all 200ms ease',
      '&:hover': {
        transform: 'translateY(-2px)',
        boxShadow: 'var(--shadow-md)',
      },
    }}>
      <Typography variant="caption" sx={{
        color: 'var(--color-text-muted)',
        fontSize: 11,
        fontWeight: 600,
        textTransform: 'uppercase',
        letterSpacing: '0.5px',
      }}>
        {label}
      </Typography>
      <Typography variant="h6" sx={{
        fontWeight: 700,
        color: color || 'var(--color-text)',
        mt: 0.5,
        lineHeight: 1.2,
      }}>
        {value}
      </Typography>
      {detail && (
        <Typography variant="caption" sx={{
          color: 'var(--color-text-muted)',
          fontSize: 10,
          display: 'block',
          mt: 0.5,
        }}>
          {detail}
        </Typography>
      )}
      {/* 进度条 */}
      {progress > 0 && (
        <Box sx={{
          mt: 1,
          height: 4,
          borderRadius: 2,
          bgcolor: 'var(--color-border-light)',
          overflow: 'hidden',
        }}>
          <Box sx={{
            height: '100%',
            width: `${Math.min(100, Math.max(0, progress * 100))}%`,
            bgcolor: color || 'var(--color-accent)',
            borderRadius: 2,
            transition: 'width 500ms ease',
          }} />
        </Box>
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
