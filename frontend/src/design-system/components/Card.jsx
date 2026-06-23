/**
 * HadWeKnown Design System - Card Component
 *
 * 特性：
 * - 多种变体（default, elevated, outlined）
 * - 可点击支持
 * - 无障碍支持
 * - 设计令牌
 */

import { forwardRef } from 'react'

import { Box, Paper } from '@mui/material'

const variants = {
  default: {
    bgcolor: 'var(--color-surface)',
    border: '1px solid var(--color-border)',
    boxShadow: 'var(--shadow-card)',
    // Skeuomorphic: subtle top highlight
    backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,0.4) 0%, transparent 100%)',
  },
  elevated: {
    bgcolor: 'var(--color-surface)',
    border: '1px solid var(--color-border)',
    boxShadow: 'var(--shadow-elevated)',
    backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,0.5) 0%, transparent 100%)',
  },
  outlined: {
    bgcolor: 'transparent',
    border: '1px solid var(--color-border)',
    boxShadow: 'none',
  },
  filled: {
    bgcolor: 'var(--color-surface-muted)',
    border: '1px solid transparent',
    boxShadow: 'var(--shadow-inset)',
  },
  physical: {
    // Skeuomorphic: looks like a real object resting on a surface
    bgcolor: 'var(--color-surface)',
    border: '1px solid var(--color-border)',
    boxShadow: 'var(--shadow-ambient)',
    backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,0.8) 0%, rgba(255,255,255,0) 50%)',
    // Extra border at bottom for depth
    borderBottom: '1px solid rgba(0,0,0,0.08)',
  },
}

export const Card = forwardRef(function Card(
  {
    children,
    variant = 'default',
    padding = 4,
    radius = 'lg',
    clickable = false,
    selected = false,
    onClick,
    sx = {},
    ...props
  },
  ref
) {
  const variantStyles = variants[variant] || variants.default

  return (
    <Paper
      ref={ref}
      component={clickable ? 'article' : 'div'}
      role={clickable ? 'button' : undefined}
      tabIndex={clickable ? 0 : undefined}
      aria-pressed={clickable ? selected : undefined}
      onClick={clickable ? onClick : undefined}
      onKeyDown={
        clickable
          ? (e) => {
              if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault()
                onClick?.(e)
              }
            }
          : undefined
      }
      sx={{
        p: padding,
        borderRadius: `var(--radius-${radius})`,
        transition: 'all 200ms ease',
        cursor: clickable ? 'pointer' : 'default',

        // Selected state
        ...(selected && {
          border: '2px solid var(--color-primary)',
          bgcolor: 'var(--color-primary-light)',
        }),

        // Hover state for clickable
        ...(clickable && {
          '&:hover': {
            borderColor: 'var(--color-primary)',
            transform: 'translateY(-2px)',
            boxShadow: 'var(--shadow-elevated)',
          },
          '&:active': {
            transform: 'translateY(0)',
            boxShadow: 'var(--shadow-pressed)',
          },
        }),

        // Focus visible
        '&:focus-visible': {
          outline: 'none',
          boxShadow: '0 0 0 3px var(--color-primary-light)',
        },

        // Variant styles
        ...variantStyles,

        // User overrides
        ...sx,
      }}
      {...props}
    >
      {children}
    </Paper>
  )
})

Card.displayName = 'Card'

// Card 子组件
export const CardHeader = forwardRef(function CardHeader(
  { children, sx = {}, ...props },
  ref
) {
  return (
    <Box
      ref={ref}
      sx={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        mb: 2,
        ...sx,
      }}
      {...props}
    >
      {children}
    </Box>
  )
})

CardHeader.displayName = 'CardHeader'

export const CardTitle = forwardRef(function CardTitle(
  { children, sx = {}, ...props },
  ref
) {
  return (
    <Box
      ref={ref}
      component="h3"
      sx={{
        fontSize: 'var(--font-size-lg)',
        fontWeight: 600,
        color: 'var(--color-text)',
        lineHeight: 1.4,
        ...sx,
      }}
      {...props}
    >
      {children}
    </Box>
  )
})

CardTitle.displayName = 'CardTitle'

export const CardContent = forwardRef(function CardContent(
  { children, sx = {}, ...props },
  ref
) {
  return (
    <Box
      ref={ref}
      sx={{
        ...sx,
      }}
      {...props}
    >
      {children}
    </Box>
  )
})

CardContent.displayName = 'CardContent'
