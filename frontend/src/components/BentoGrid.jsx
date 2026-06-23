import { forwardRef } from 'react'

import { Box } from '@mui/material'

/**
 * Bento Box 网格布局
 *
 * 动态网格布局，卡片大小根据内容重要性自动调整。
 * 灵感来自 Apple 的 Bento Box 设计。
 */

const sizeStyles = {
  small: {
    gridColumn: 'span 1',
    gridRow: 'span 1',
    minHeight: 200,
  },
  medium: {
    gridColumn: 'span 1',
    gridRow: 'span 1',
    minHeight: 280,
  },
  large: {
    gridColumn: 'span 2',
    gridRow: 'span 1',
    minHeight: 320,
  },
  wide: {
    gridColumn: 'span 2',
    gridRow: 'span 1',
    minHeight: 240,
  },
  tall: {
    gridColumn: 'span 1',
    gridRow: 'span 2',
    minHeight: 400,
  },
  hero: {
    gridColumn: 'span 2',
    gridRow: 'span 2',
    minHeight: 400,
  },
}

export const BentoGrid = forwardRef(function BentoGrid(
  { children, columns = 3, gap = 2, sx = {}, ...props },
  ref
) {
  return (
    <Box
      ref={ref}
      sx={{
        display: 'grid',
        gridTemplateColumns: `repeat(${columns}, 1fr)`,
        gap,
        // 响应式：小屏幕单列，中屏幕两列
        '@media (max-width: 768px)': {
          gridTemplateColumns: '1fr',
        },
        '@media (min-width: 769px) and (max-width: 1024px)': {
          gridTemplateColumns: 'repeat(2, 1fr)',
        },
        ...sx,
      }}
      {...props}
    >
      {children}
    </Box>
  )
})

BentoGrid.displayName = 'BentoGrid'

export const BentoCard = forwardRef(function BentoCard(
  { children, size = 'medium', sx = {}, ...props },
  ref
) {
  const sizeStyle = sizeStyles[size] || sizeStyles.medium

  return (
    <Box
      ref={ref}
      sx={{
        ...sizeStyle,
        borderRadius: 'var(--radius-xl)',
        overflow: 'hidden',
        transition: 'all 300ms cubic-bezier(0.22, 1, 0.36, 1)',
        '&:hover': {
          transform: 'translateY(-2px)',
          boxShadow: 'var(--shadow-elevated)',
        },
        ...sx,
      }}
      {...props}
    >
      {children}
    </Box>
  )
})

BentoCard.displayName = 'BentoCard'
