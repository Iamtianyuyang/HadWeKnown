import { forwardRef, useState } from 'react'

import { Box, Chip, Typography } from '@mui/material'
import { TrendUp, TrendDown, Minus, Brain, Moon, BookOpen } from '@phosphor-icons/react'

import { formatScore, getMoodColor } from '../utils/format'

/**
 * 每日故事卡片
 *
 * 展示一个学生一天的完整故事：
 * - 决策内容
 * - 情绪状态
 * - 成绩变化
 * - 关键指标
 *
 * 拟物化设计：纸张质感、物理阴影
 */
export const DayStoryCard = forwardRef(function DayStoryCard(
  { card, onClick, sx = {}, ...props },
  ref
) {
  const [expanded, setExpanded] = useState(false)
  const { agent, moodTag, scoreDelta, decision, day, timeline } = card

  const mood = agent.mood || 0.5
  const anxiety = agent.anxiety_level || 0.5
  const score = agent.score || 0
  const sleep = agent.sleep_hours || 6.5
  const name = agent.name || agent.id || '未知'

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
          {/* 头像 */}
          <Box sx={{
            width: 40,
            height: 40,
            borderRadius: '50%',
            bgcolor: moodColor + '20',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontWeight: 700,
            fontSize: 16,
            color: moodColor,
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

        {/* 情绪标签 */}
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
          WebkitLineClamp: expanded ? 'unset' : 4,
          WebkitBoxOrient: 'vertical',
          overflow: 'hidden',
        }}>
          {decision || '今天没有特别的决策...'}
        </Typography>
      </Box>

      {/* 底部：关键指标 */}
      <Box sx={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        px: 2,
        py: 1.5,
        borderTop: '1px solid var(--color-border-light)',
        bgcolor: 'var(--color-surface-muted)',
      }}>
        {/* 成绩 */}
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
          <BookOpen size={14} style={{ color: 'var(--color-text-muted)' }} />
          <Typography variant="caption" sx={{ fontWeight: 600, color: 'var(--color-text)' }}>
            {formatScore(score)}
          </Typography>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.25, color: deltaColor }}>
            {deltaIcon}
            <Typography variant="caption" sx={{ fontWeight: 600, fontSize: 10 }}>
              {scoreDelta > 0 ? '+' : ''}{formatScore(scoreDelta)}
            </Typography>
          </Box>
        </Box>

        {/* 焦虑 */}
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
          <Brain size={14} style={{ color: anxiety > 0.6 ? 'var(--color-danger)' : 'var(--color-text-muted)' }} />
          <Typography variant="caption" sx={{
            fontWeight: 600,
            color: anxiety > 0.6 ? 'var(--color-danger)' : 'var(--color-text-muted)',
          }}>
            {anxiety > 0.7 ? '高焦虑' : anxiety > 0.4 ? '正常' : '放松'}
          </Typography>
        </Box>

        {/* 睡眠 */}
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
          <Moon size={14} style={{ color: sleep < 6 ? 'var(--color-warning)' : 'var(--color-text-muted)' }} />
          <Typography variant="caption" sx={{
            fontWeight: 600,
            color: sleep < 6 ? 'var(--color-warning)' : 'var(--color-text-muted)',
          }}>
            {sleep.toFixed(1)}h
          </Typography>
        </Box>
      </Box>
    </Box>
  )
})

DayStoryCard.displayName = 'DayStoryCard'
