/**
 * HadWeKnown Design System - Grid Component
 *
 * 响应式网格系统
 * - 基于 CSS Grid
 * - 支持响应式断点
 * - 支持间距配置
 */

import { forwardRef } from 'react'

import { Box } from '@mui/material'

export const Container = forwardRef(function Container(
  { children, maxWidth = 'xl', padding = true, sx = {}, ...props },
  ref
) {
  const maxWidths = {
    sm: '640px',
    md: '768px',
    lg: '1024px',
    xl: '1280px',
    '2xl': '1536px',
    full: '100%',
  }

  return (
    <Box
      ref={ref}
      sx={{
        width: '100%',
        maxWidth: maxWidths[maxWidth] || maxWidths.xl,
        mx: 'auto',
        px: padding ? 3 : 0,
        ...sx,
      }}
      {...props}
    >
      {children}
    </Box>
  )
})

Container.displayName = 'Container'

export const Grid = forwardRef(function Grid(
  {
    children,
    columns = 1,
    gap = 4,
    minChildWidth,
    sx = {},
    ...props
  },
  ref
) {
  const gridTemplateColumns = minChildWidth
    ? `repeat(auto-fill, minmax(${minChildWidth}, 1fr))`
    : typeof columns === 'number'
      ? `repeat(${columns}, 1fr)`
      : columns

  return (
    <Box
      ref={ref}
      sx={{
        display: 'grid',
        gridTemplateColumns,
        gap,
        ...sx,
      }}
      {...props}
    >
      {children}
    </Box>
  )
})

Grid.displayName = 'Grid'

export const Flex = forwardRef(function Flex(
  {
    children,
    direction = 'row',
    align = 'center',
    justify = 'flex-start',
    wrap = 'nowrap',
    gap = 0,
    sx = {},
    ...props
  },
  ref
) {
  return (
    <Box
      ref={ref}
      sx={{
        display: 'flex',
        flexDirection: direction,
        alignItems: align,
        justifyContent: justify,
        flexWrap: wrap,
        gap,
        ...sx,
      }}
      {...props}
    >
      {children}
    </Box>
  )
})

Flex.displayName = 'Flex'

export const Stack = forwardRef(function Stack(
  { children, spacing = 4, sx = {}, ...props },
  ref
) {
  return (
    <Box
      ref={ref}
      sx={{
        display: 'flex',
        flexDirection: 'column',
        gap: spacing,
        ...sx,
      }}
      {...props}
    >
      {children}
    </Box>
  )
})

Stack.displayName = 'Stack'
