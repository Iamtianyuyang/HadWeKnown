import { forwardRef, useState, useEffect, useMemo } from 'react'

import { Box, Chip, Typography } from '@mui/material'
import { TrendUp, TrendDown, Minus, Brain, Moon, BookOpen, Bed, Clock } from '@phosphor-icons/react'
import { AreaChart, Area, ResponsiveContainer } from 'recharts'

import { agentsApi } from '../api/client'
import { extractNarrative, formatScore, getMoodColor } from '../utils/format'

/**
 * 每日故事卡片
 *
 * 展示一个学生一天的完整故事：
 * - 决策内容
 * - 情绪状态
 * - 成绩变化
 * - 迷你趋势图（sparkline）
 * - 关键指标
 */
export const DayStoryCard = forwardRef(function DayStoryCard(
  { card, onClick, sx = {}, ...props },
  ref
) {
  const { agent, moodTag, scoreDelta, decision, day, timeline } = card
  const narrative = extractNarrative(decision)
  const [history, setHistory] = useState([])

  const mood = agent.mood || 0.5
  const anxiety = agent.anxiety_level || 0.5
  const score = agent.score || 0
  const sleep = agent.sleep_hours || 6.5
  const study = agent.study_hours || 8
  const name = agent.name || agent.id || '未知'

  // 获取历史数据用于 sparkline
  useEffect(() => {
    if (agent.id) {
      agentsApi.history(agent.id, {
        timeline: timeline,
        metrics: 'score,mood,anxiety_level,sleep_hours',
        limit: 10,
      }).then((r) => {
        setHistory(Array.isArray(r.data) ? r.data : [])
      }).catch(() => setHistory([]))
    }
  }, [agent.id, timeline])

  // 计算趋势数据
  const trends = useMemo(() => {
    if (history.length < 2) return null
    const scores = history.map((h) => h.score || 0)
    const moods = history.map((h) => h.mood || 0.5)
    const anxieties = history.map((h) => h.anxiety_level || 0.5)
    const sleeps = history.map((h) => h.sleep_hours || 6.5)
    return { scores, moods, anxieties, sleeps }
  }, [history])

  // 情绪颜色
  const moodColor = getMoodColor(mood)
  const moodLabel = mood > 0.7 ? '心情好' : mood > 0.4 ? '一般' : '心情差'

  // 成绩变化
  const deltaIcon = scoreDelta > 0 ? <TrendUp size={14} /> : scoreDelta < 0 ? <TrendDown size={14} /> : <Minus size={14} />
  const deltaColor = scoreDelta > 0 ? 'var(--color-success)' : scoreDelta < 0 ? 'var(--color-danger)' : 'var(--color-text-muted)'

  return (
    <Box
      ref={ref}
      onClick={onClick}
      sx={{
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        bgcolor: 'var(--color-surface)',
        border: '1px solid var(--color-border)',
        borderRadius: 'var(--radius-xl)',
        boxShadow: 'var(--shadow-card)',
        backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,0.5) 0%, transparent 100%)',
        cursor: 'pointer',
        transition: 'all 300ms cubic-bezier(0.22, 1, 0.36, 1)',
        overflow: 'hidden',
        '&:hover': {
          transform: 'translateY(-4px)',
          boxShadow: 'var(--shadow-elevated)',
          borderColor: 'var(--color-accent)',
        },
        '&:active': {
          transform: 'translateY(0)',
          boxShadow: 'var(--shadow-pressed)',
        },
        ...sx,
      }}
      {...props}
    >
      {/* 头部：学生信息 */}
      <Box sx={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        p: 2,
        pb: 1,
        borderBottom: '1px solid var(--color-border-light)',
      }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <Box sx={{
            width: 40, height: 40, borderRadius: '50%',
            bgcolor: moodColor + '20',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontWeight: 700, fontSize: 16, color: moodColor,
            border: `2px solid ${moodColor}`,
          }}>
            {name.charAt(0)}
          </Box>
          <Box>
            <Typography variant="subtitle2" sx={{ fontWeight: 700, color: 'var(--color-text)', lineHeight: 1.2 }}>
              {name}
            </Typography>
            <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', fontSize: 10 }}>
              Day {day} · TL {timeline}
            </Typography>
          </Box>
        </Box>
        <Chip
          label={moodLabel}
          size="small"
          sx={{
            bgcolor: moodColor + '20',
            color: moodColor,
            fontWeight: 600,
            fontSize: 10,
            height: 22,
          }}
        />
      </Box>

      {/* 内容区：决策 */}
      <Box sx={{ flex: 1, p: 2, pt: 1.5 }}>
        <Typography variant="body2" sx={{
          color: 'var(--color-text)',
          lineHeight: 1.6,
          display: '-webkit-box',
          WebkitLineClamp: 3,
          WebkitBoxOrient: 'vertical',
          overflow: 'hidden',
        }}>
          {narrative || '今天没有特别的决策...'}
        </Typography>
      </Box>

      {/* 迷你趋势图 */}
      {trends && (
        <Box sx={{ px: 2, pb: 1 }}>
          <MiniSparkline
            data={trends.scores}
            color="var(--color-accent)"
            label="成绩"
          />
        </Box>
      )}

      {/* 底部：关键指标 */}
      <Box sx={{
        display: 'grid',
        gridTemplateColumns: 'repeat(4, 1fr)',
        gap: 0.5,
        px: 2,
        py: 1.5,
        borderTop: '1px solid var(--color-border-light)',
        bgcolor: 'var(--color-surface-muted)',
      }}>
        <MetricMini
          icon={<BookOpen size={12} />}
          label="分数"
          value={formatScore(score)}
          delta={scoreDelta}
          color={scoreDelta > 0 ? 'var(--color-success)' : scoreDelta < 0 ? 'var(--color-danger)' : undefined}
        />
        <MetricMini
          icon={<Brain size={12} />}
          label="焦虑"
          value={anxiety > 0.7 ? '高' : anxiety > 0.4 ? '中' : '低'}
          color={anxiety > 0.7 ? 'var(--color-danger)' : anxiety > 0.4 ? 'var(--color-warning)' : 'var(--color-success)'}
        />
        <MetricMini
          icon={<Moon size={12} />}
          label="睡眠"
          value={`${sleep.toFixed(1)}h`}
          color={sleep < 6 ? 'var(--color-warning)' : undefined}
        />
        <MetricMini
          icon={<Clock size={12} />}
          label="学习"
          value={`${study.toFixed(1)}h`}
          color={study > 10 ? 'var(--color-info)' : undefined}
        />
      </Box>
    </Box>
  )
})

DayStoryCard.displayName = 'DayStoryCard'


/**
 * 迷你趋势图（Sparkline）
 */
function MiniSparkline({ data, color, label }) {
  if (!data || data.length < 2) return null

  const chartData = data.map((v, i) => ({ x: i, y: v }))
  const trend = data[data.length - 1] - data[0]

  return (
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
      <Box sx={{ flex: 1, height: 24 }}>
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={chartData} margin={{ top: 0, right: 0, left: 0, bottom: 0 }}>
            <defs>
              <linearGradient id={`gradient-${label}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={color} stopOpacity={0.3} />
                <stop offset="100%" stopColor={color} stopOpacity={0} />
              </linearGradient>
            </defs>
            <Area
              type="monotone"
              dataKey="y"
              stroke={color}
              strokeWidth={1.5}
              fill={`url(#gradient-${label})`}
              dot={false}
            />
          </AreaChart>
        </ResponsiveContainer>
      </Box>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.25, color: trend >= 0 ? 'var(--color-success)' : 'var(--color-danger)' }}>
        {trend >= 0 ? <TrendUp size={10} /> : <TrendDown size={10} />}
        <Typography variant="caption" sx={{ fontSize: 9, fontWeight: 600 }}>
          {trend >= 0 ? '+' : ''}{trend.toFixed(0)}
        </Typography>
      </Box>
    </Box>
  )
}


/**
 * 迷你指标
 */
function MetricMini({ icon, label, value, delta, color }) {
  return (
    <Box sx={{ textAlign: 'center' }}>
      <Box sx={{ color: 'var(--color-text-muted)', mb: 0.25, display: 'flex', justifyContent: 'center' }}>
        {icon}
      </Box>
      <Typography variant="caption" sx={{
        fontWeight: 600,
        fontSize: 11,
        color: color || 'var(--color-text)',
        display: 'block',
      }}>
        {value}
      </Typography>
      <Typography variant="caption" sx={{ fontSize: 9, color: 'var(--color-text-muted)' }}>
        {label}
      </Typography>
    </Box>
  )
}
