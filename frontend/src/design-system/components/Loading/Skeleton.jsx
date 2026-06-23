/**
 * HadWeKnown Design System - Skeleton Component
 *
 * 骨架屏组件
 * - 支持多种形状（text, circle, rect）
 * - 支持动画
 * - 支持自定义尺寸
 */

import { forwardRef } from 'react'

import { Box, Skeleton as MuiSkeleton } from '@mui/material'

export const Skeleton = forwardRef(function Skeleton(
  {
    variant = 'text',
    width,
    height,
    animation = 'pulse',
    sx = {},
    ...props
  },
  ref
) {
  return (
    <MuiSkeleton
      ref={ref}
      variant={variant}
      width={width}
      height={height}
      animation={animation}
      sx={{
        bgcolor: 'var(--color-surface-muted)',
        borderRadius: variant === 'circle' ? '50%' : 'var(--radius-sm)',
        ...sx,
      }}
      {...props}
    />
  )
})

Skeleton.displayName = 'Skeleton'

export const SkeletonText = forwardRef(function SkeletonText(
  { lines = 3, sx = {}, ...props },
  ref
) {
  return (
    <Box ref={ref} sx={{ display: 'flex', flexDirection: 'column', gap: 1, ...sx }} {...props}>
      {Array.from({ length: lines }).map((_, i) => (
        <Skeleton
          key={i}
          variant="text"
          width={i === lines - 1 ? '60%' : '100%'}
          height={16}
        />
      ))}
    </Box>
  )
})

SkeletonText.displayName = 'SkeletonText'

export const SkeletonCard = forwardRef(function SkeletonCard(
  { sx = {}, ...props },
  ref
) {
  return (
    <Box
      ref={ref}
      sx={{
        p: 2,
        borderRadius: 'var(--radius-lg)',
        border: '1px solid var(--color-border)',
        bgcolor: 'var(--color-surface)',
        ...sx,
      }}
      {...props}
    >
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mb: 2 }}>
        <Skeleton variant="circle" width={40} height={40} />
        <Box sx={{ flex: 1 }}>
          <Skeleton variant="text" width="60%" height={16} />
          <Skeleton variant="text" width="40%" height={12} sx={{ mt: 0.5 }} />
        </Box>
      </Box>
      <Skeleton variant="text" width="100%" height={12} />
      <Skeleton variant="text" width="80%" height={12} sx={{ mt: 0.5 }} />
      <Skeleton variant="text" width="90%" height={12} sx={{ mt: 0.5 }} />
    </Box>
  )
})

SkeletonCard.displayName = 'SkeletonCard'

export const SkeletonTable = forwardRef(function SkeletonTable(
  { rows = 5, columns = 4, sx = {}, ...props },
  ref
) {
  return (
    <Box ref={ref} sx={{ ...sx }} {...props}>
      {/* 表头 */}
      <Box sx={{ display: 'flex', gap: 2, mb: 2, px: 2 }}>
        {Array.from({ length: columns }).map((_, i) => (
          <Skeleton
            key={i}
            variant="text"
            width={100}
            height={16}
          />
        ))}
      </Box>
      {/* 表格行 */}
      {Array.from({ length: rows }).map((_, rowIndex) => (
        <Box
          key={rowIndex}
          sx={{
            display: 'flex',
            gap: 2,
            px: 2,
            py: 1.5,
            borderBottom: '1px solid var(--color-border-light)',
          }}
        >
          {Array.from({ length: columns }).map((_, colIndex) => (
            <Skeleton
              key={colIndex}
              variant="text"
              width={colIndex === 0 ? 120 : 80}
              height={14}
            />
          ))}
        </Box>
      ))}
    </Box>
  )
})

SkeletonTable.displayName = 'SkeletonTable'
