/**
 * HadWeKnown Design System - StatCard Component
 *
 * 统计卡片组件
 * - 显示单个统计指标
 * - 支持趋势指示
 * - 支持自定义颜色
 * - 支持图标
 */

import { forwardRef } from 'react'

import { Box, Typography } from '@mui/material'

export const StatCard = forwardRef(function StatCard(
  {
    label,
    value,
    subValue,
    trend,
    trendValue,
    icon: Icon,
    color = 'var(--color-text)',
    sx = {},
    ...props
  },
  ref
) {
  const trendColor = trend === 'up'
    ? 'var(--color-success)'
    : trend === 'down'
      ? 'var(--color-danger)'
      : 'var(--color-text-muted)'

  return (
    <Box
      ref={ref}
      sx={{
        p: 2,
        borderRadius: 'var(--radius-lg)',
        border: '1px solid var(--color-border)',
        bgcolor: 'var(--color-surface)',
        boxShadow: 'var(--shadow-card)',
        backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,0.5) 0%, transparent 100%)',
        transition: 'all 200ms ease',
        '&:hover': {
          borderColor: 'var(--color-border-hover)',
          boxShadow: 'var(--shadow-elevated)',
          transform: 'translateY(-2px)',
        },
        '&:active': {
          transform: 'translateY(0)',
          boxShadow: 'var(--shadow-pressed)',
        },
        ...sx,
      }}
      {...props}
    >
      <Box sx={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', mb: 1 }}>
        <Typography
          variant="caption"
          sx={{ color: 'var(--color-text-muted)', fontWeight: 500 }}
        >
          {label}
        </Typography>
        {Icon && (
          <Icon
            size={20}
            style={{ color: 'var(--color-text-muted)', opacity: 0.7 }}
          />
        )}
      </Box>
      <Typography
        variant="h4"
        sx={{
          fontWeight: 700,
          color,
          lineHeight: 1.2,
          mb: 0.5,
        }}
      >
        {value}
      </Typography>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
        {subValue && (
          <Typography
            variant="caption"
            sx={{ color: 'var(--color-text-muted)' }}
          >
            {subValue}
          </Typography>
        )}
        {trendValue && (
          <Typography
            variant="caption"
            sx={{
              color: trendColor,
              fontWeight: 600,
              display: 'flex',
              alignItems: 'center',
              gap: 0.25,
            }}
          >
            {trend === 'up' ? '↑' : trend === 'down' ? '↓' : '→'}
            {trendValue}
          </Typography>
        )}
      </Box>
    </Box>
  )
})

StatCard.displayName = 'StatCard'
