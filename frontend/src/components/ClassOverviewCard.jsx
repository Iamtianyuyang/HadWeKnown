import { forwardRef, useMemo } from 'react'

import { Box, Typography } from '@mui/material'
import { Users, TrendUp, Brain, Moon } from '@phosphor-icons/react'

import { formatScore } from '../utils/format'

/**
 * 班级概览卡片
 *
 * 展示班级整体数据：
 * - 学生数量
 * - 平均分
 * - 平均情绪
 * - 平均焦虑
 * - 进步/退步人数
 *
 * 拟物化设计：仪表盘质感
 */
export const ClassOverviewCard = forwardRef(function ClassOverviewCard(
  { agents, daySummary, status, sx = {}, ...props },
  ref
) {
  // 计算统计数据
  const stats = useMemo(() => {
    if (!agents || agents.length === 0) {
      return { avgScore: 0, avgMood: 0, avgAnxiety: 0, avgSleep: 0, positive: 0, negative: 0 }
    }

    const avgScore = agents.reduce((sum, a) => sum + (a.score || 0), 0) / agents.length
    const avgMood = agents.reduce((sum, a) => sum + (a.mood || 0), 0) / agents.length
    const avgAnxiety = agents.reduce((sum, a) => sum + (a.anxiety_level || 0), 0) / agents.length
    const avgSleep = agents.reduce((sum, a) => sum + (a.sleep_hours || 0), 0) / agents.length
    const positive = agents.filter((a) => (a.mood || 0) > 0.6 && (a.anxiety_level || 0) < 0.5).length
    const negative = agents.filter((a) => (a.mood || 0) < 0.4 || (a.anxiety_level || 0) > 0.7).length

    return { avgScore, avgMood, avgAnxiety, avgSleep, positive, negative }
  }, [agents])

  const metrics = [
    { label: '学生数', value: agents.length, icon: <Users size={18} />, color: 'var(--color-info)' },
    { label: '平均分', value: formatScore(stats.avgScore), icon: <TrendUp size={18} />, color: 'var(--color-accent)' },
    { label: '情绪指数', value: stats.avgMood.toFixed(2), icon: <Brain size={18} />, color: stats.avgMood > 0.6 ? 'var(--color-success)' : 'var(--color-warning)' },
    { label: '睡眠时长', value: `${stats.avgSleep.toFixed(1)}h`, icon: <Moon size={18} />, color: stats.avgSleep < 6 ? 'var(--color-danger)' : 'var(--color-success)' },
  ]

  return (
    <Box
      ref={ref}
      sx={{
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        bgcolor: 'var(--color-surface)',
        border: '1px solid var(--color-border)',
        borderRadius: 'var(--radius-xl)',
        boxShadow: 'var(--shadow-ambient)',
        backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,0.6) 0%, transparent 100%)',
        p: 2.5,
        ...sx,
      }}
      {...props}
    >
      {/* 标题 */}
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
        <Typography variant="subtitle2" sx={{ fontWeight: 700, color: 'var(--color-text)' }}>
          班级概览
        </Typography>
        <Chip
          label={`Day ${daySummary?.day || 0}`}
          size="small"
          sx={{
            bgcolor: 'var(--color-accent-light)',
            color: 'var(--color-accent)',
            fontWeight: 600,
          }}
        />
      </Box>

      {/* 指标网格 */}
      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 1.5, flex: 1 }}>
        {metrics.map((metric) => (
          <Box
            key={metric.label}
            sx={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              p: 1.5,
              borderRadius: 'var(--radius-lg)',
              bgcolor: 'var(--color-surface-muted)',
              border: '1px solid var(--color-border-light)',
              boxShadow: 'var(--shadow-inset)',
            }}
          >
            <Box sx={{ color: metric.color, mb: 0.5 }}>
              {metric.icon}
            </Box>
            <Typography variant="h6" sx={{ fontWeight: 700, color: 'var(--color-text)', lineHeight: 1.2 }}>
              {metric.value}
            </Typography>
            <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', fontSize: 10 }}>
              {metric.label}
            </Typography>
          </Box>
        ))}
      </Box>

      {/* 进步/退步统计 */}
      <Box sx={{
        display: 'flex',
        justifyContent: 'space-around',
        mt: 2,
        pt: 1.5,
        borderTop: '1px solid var(--color-border-light)',
      }}>
        <Box sx={{ textAlign: 'center' }}>
          <Typography variant="h6" sx={{ fontWeight: 700, color: 'var(--color-success)' }}>
            {stats.positive}
          </Typography>
          <Typography variant="caption" sx={{ color: 'var(--color-text-muted)' }}>
            积极
          </Typography>
        </Box>
        <Box sx={{ textAlign: 'center' }}>
          <Typography variant="h6" sx={{ fontWeight: 700, color: 'var(--color-danger)' }}>
            {stats.negative}
          </Typography>
          <Typography variant="caption" sx={{ color: 'var(--color-text-muted)' }}>
            需关注
          </Typography>
        </Box>
      </Box>
    </Box>
  )
})

// 内联 Chip 组件（避免引入整个 MUI Chip）
function Chip({ label, size, sx }) {
  return (
    <Box
      component="span"
      sx={{
        display: 'inline-flex',
        alignItems: 'center',
        px: 1,
        py: 0.25,
        borderRadius: 'var(--radius-pill)',
        fontSize: size === 'small' ? 10 : 12,
        fontWeight: 600,
        lineHeight: 1,
        ...sx,
      }}
    >
      {label}
    </Box>
  )
}

ClassOverviewCard.displayName = 'ClassOverviewCard'
