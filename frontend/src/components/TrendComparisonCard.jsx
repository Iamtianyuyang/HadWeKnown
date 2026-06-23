import { forwardRef, useMemo } from 'react'

import { Box, Typography } from '@mui/material'
import { TrendUp, TrendDown, Minus, Trophy, Warning } from '@phosphor-icons/react'

import { formatScore } from '../utils/format'

/**
 * 趋势对比卡片
 *
 * 展示学生之间的趋势对比：
 * - 谁在进步
 * - 谁在退步
 * - 进步/退步幅度
 *
 * 拟物化设计：排行榜质感
 */
export const TrendComparisonCard = forwardRef(function TrendComparisonCard(
  { compareData, agents, sx = {}, ...props },
  ref
) {
  // 计算趋势数据
  const trends = useMemo(() => {
    if (!agents || agents.length === 0) return { top: [], bottom: [] }

    // 计算每个学生的分数变化
    const changes = agents.map((agent) => ({
      id: agent.id,
      name: agent.name || agent.id,
      score: agent.score || 0,
      delta: agent.score_delta || 0,
      mood: agent.mood || 0.5,
    }))

    // 排序
    changes.sort((a, b) => b.delta - a.delta)

    return {
      top: changes.filter((c) => c.delta > 0).slice(0, 3),
      bottom: changes.filter((c) => c.delta < 0).slice(-3).reverse(),
    }
  }, [agents])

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
        boxShadow: 'var(--shadow-card)',
        backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,0.4) 0%, transparent 100%)',
        p: 2,
        ...sx,
      }}
      {...props}
    >
      {/* 标题 */}
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1.5 }}>
        <TrendUp size={18} style={{ color: 'var(--color-success)' }} />
        <Typography variant="subtitle2" sx={{ fontWeight: 700, color: 'var(--color-text)' }}>
          趋势对比
        </Typography>
      </Box>

      {/* 进步榜 */}
      <Box sx={{ mb: 2 }}>
        <Typography variant="caption" sx={{ color: 'var(--color-success)', fontWeight: 600, mb: 0.5, display: 'block' }}>
          进步榜
        </Typography>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.5 }}>
          {trends.top.map((student, i) => (
            <Box
              key={student.id}
              sx={{
                display: 'flex',
                alignItems: 'center',
                gap: 1,
                p: 0.75,
                borderRadius: 'var(--radius-md)',
                bgcolor: i === 0 ? 'var(--color-success-light)' : 'transparent',
              }}
            >
              <Box sx={{
                width: 20,
                height: 20,
                borderRadius: '50%',
                bgcolor: i === 0 ? 'var(--color-success)' : 'var(--color-surface-muted)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: 10,
                fontWeight: 700,
                color: i === 0 ? '#fff' : 'var(--color-text-muted)',
              }}>
                {i + 1}
              </Box>
              <Typography variant="caption" sx={{ flex: 1, fontWeight: 600, color: 'var(--color-text)' }}>
                {student.name}
              </Typography>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.25, color: 'var(--color-success)' }}>
                <TrendUp size={12} />
                <Typography variant="caption" sx={{ fontWeight: 600 }}>
                  +{formatScore(student.delta)}
                </Typography>
              </Box>
            </Box>
          ))}
        </Box>
      </Box>

      {/* 退步榜 */}
      <Box>
        <Typography variant="caption" sx={{ color: 'var(--color-danger)', fontWeight: 600, mb: 0.5, display: 'block' }}>
          需关注
        </Typography>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.5 }}>
          {trends.bottom.map((student, i) => (
            <Box
              key={student.id}
              sx={{
                display: 'flex',
                alignItems: 'center',
                gap: 1,
                p: 0.75,
                borderRadius: 'var(--radius-md)',
                bgcolor: i === 0 ? 'var(--color-danger-light)' : 'transparent',
              }}
            >
              <Warning size={14} style={{ color: 'var(--color-danger)' }} />
              <Typography variant="caption" sx={{ flex: 1, fontWeight: 600, color: 'var(--color-text)' }}>
                {student.name}
              </Typography>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.25, color: 'var(--color-danger)' }}>
                <TrendDown size={12} />
                <Typography variant="caption" sx={{ fontWeight: 600 }}>
                  {formatScore(student.delta)}
                </Typography>
              </Box>
            </Box>
          ))}
        </Box>
      </Box>
    </Box>
  )
})

TrendComparisonCard.displayName = 'TrendComparisonCard'
