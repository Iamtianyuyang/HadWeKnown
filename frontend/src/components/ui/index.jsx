import { Box, Chip, LinearProgress, Typography } from '@mui/material'

/**
 * 统一卡片容器 — 替代各处重复的内联 sx。
 * 所有表面样式收敛于此，保证视觉一致。
 */
export function Surface({ title, subtitle, action, children, sx = {}, bodySx = {}, onClick, hoverable = false }) {
  return (
    <Box
      onClick={onClick}
      sx={{
        bgcolor: 'var(--color-surface)',
        border: '1px solid var(--color-border)',
        borderRadius: 'var(--radius-xl)',
        boxShadow: 'var(--shadow-card)',
        overflow: 'hidden',
        display: 'flex',
        flexDirection: 'column',
        transition: 'all 200ms ease',
        '&:hover': hoverable ? { boxShadow: 'var(--shadow-elevated)', transform: 'translateY(-1px)' } : {},
        cursor: hoverable ? 'pointer' : 'default',
        ...sx,
      }}
    >
      {(title || action) && (
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', px: 2, pt: 2, pb: 1 }}>
          <Box>
            {title && (
              <Typography variant="subtitle2" sx={{ fontWeight: 700, color: 'var(--color-text)', lineHeight: 1.3 }}>
                {title}
              </Typography>
            )}
            {subtitle && (
              <Typography variant="caption" sx={{ color: 'var(--color-text-muted)' }}>
                {subtitle}
              </Typography>
            )}
          </Box>
          {action}
        </Box>
      )}
      <Box sx={{ flex: 1, minHeight: 0, ...bodySx }}>{children}</Box>
    </Box>
  )
}

/**
 * 模拟状态徽章 — 运行/暂停/完成/错误/空闲
 */
const STATUS_META = {
  idle: { label: '空闲', color: 'neutral' },
  running: { label: '运行中', color: 'success' },
  paused: { label: '已暂停', color: 'warning' },
  done_a: { label: 'A线完成', color: 'info' },
  done: { label: '已完成', color: 'success' },
  stopped: { label: '已停止', color: 'neutral' },
  error: { label: '错误', color: 'error' },
}

const STATUS_COLORS = {
  success: { bg: 'rgba(16,185,129,0.12)', fg: '#0f9d6e', dot: '#10b981' },
  warning: { bg: 'rgba(245,158,11,0.12)', fg: '#b45309', dot: '#f59e0b' },
  info: { bg: 'rgba(59,130,246,0.12)', fg: '#1d4ed8', dot: '#3b82f6' },
  error: { bg: 'rgba(239,68,68,0.12)', fg: '#b91c1c', dot: '#ef4444' },
  neutral: { bg: 'rgba(100,116,139,0.12)', fg: '#475569', dot: '#94a3b8' },
}

export function StatusBadge({ status, size = 'small' }) {
  const meta = STATUS_META[status] || STATUS_META.idle
  const colors = STATUS_COLORS[meta.color]
  return (
    <Chip
      size={size}
      label={
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.6 }}>
          <Box sx={{
            width: 7, height: 7, borderRadius: '50%',
            bgcolor: colors.dot,
            animation: status === 'running' ? 'pulse 1.6s ease-in-out infinite' : 'none',
          }} />
          {meta.label}
        </Box>
      }
      sx={{
        bgcolor: colors.bg,
        color: colors.fg,
        fontWeight: 600,
        height: size === 'small' ? 24 : 30,
        '& .MuiChip-label': { px: 1.2, fontSize: size === 'small' ? 12 : 13 },
        '@keyframes pulse': { '0%,100%': { opacity: 1 }, '50%': { opacity: 0.3 } },
      }}
    />
  )
}

/**
 * 模拟进度条 — day / total_days
 */
export function ProgressBar({ current, total, timeline, height = 6 }) {
  const pct = total > 0 ? Math.min(100, Math.max(0, (current / total) * 100)) : 0
  const color = timeline === 'B' ? 'var(--color-timeline-b, #f59e0b)' : 'var(--color-timeline-a, #3b82f6)'
  return (
    <Box sx={{ width: '100%' }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.4 }}>
        <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', fontWeight: 600 }}>
          Day {current} / {total}
        </Typography>
        <Typography variant="caption" sx={{ color: 'var(--color-text-muted)' }}>
          {pct.toFixed(0)}%
        </Typography>
      </Box>
      <LinearProgress
        variant="determinate"
        value={pct}
        sx={{
          height,
          borderRadius: height,
          bgcolor: 'var(--color-surface-muted)',
          '& .MuiLinearProgress-bar': {
            borderRadius: height,
            bgcolor: color,
            backgroundImage: 'linear-gradient(90deg, rgba(255,255,255,0.15), transparent)',
          },
        }}
      />
    </Box>
  )
}

/** 空状态 — 无数据时的统一占位 */
export function EmptyState({ message = '暂无数据', hint = '运行模拟后此处将展示数据', icon }) {
  return (
    <Box sx={{
      display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
      py: 5, px: 3, textAlign: 'center', color: 'var(--color-text-muted)',
    }}>
      {icon && <Box sx={{ fontSize: 36, mb: 1, opacity: 0.4 }}>{icon}</Box>}
      <Typography variant="body2" sx={{ fontWeight: 600 }}>{message}</Typography>
      <Typography variant="caption">{hint}</Typography>
    </Box>
  )
}
