/**
 * HadWeKnown Design System - Navigation Component
 *
 * 导航组件
 * - 顶部导航栏
 * - 侧边栏导航
 * - 标签页导航
 */

import { forwardRef } from 'react'

import { Box, Chip, IconButton, Tooltip, Typography } from '@mui/material'

export const NavBar = forwardRef(function NavBar(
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
        px: 3,
        py: 1.5,
        bgcolor: 'var(--color-surface)',
        borderBottom: '1px solid var(--color-border)',
        position: 'sticky',
        top: 0,
        zIndex: 1100,
        ...sx,
      }}
      {...props}
    >
      {children}
    </Box>
  )
})

NavBar.displayName = 'NavBar'

export const NavBrand = forwardRef(function NavBrand(
  { children, sx = {}, ...props },
  ref
) {
  return (
    <Box
      ref={ref}
      sx={{
        display: 'flex',
        alignItems: 'center',
        gap: 1.5,
        ...sx,
      }}
      {...props}
    >
      {children}
    </Box>
  )
})

NavBrand.displayName = 'NavBrand'

export const NavLinks = forwardRef(function NavLinks(
  { children, sx = {}, ...props },
  ref
) {
  return (
    <Box
      ref={ref}
      sx={{
        display: 'flex',
        alignItems: 'center',
        gap: 1,
        ...sx,
      }}
      {...props}
    >
      {children}
    </Box>
  )
})

NavLinks.displayName = 'NavLinks'

export const NavLink = forwardRef(function NavLink(
  { children, active = false, icon: Icon, onClick, sx = {}, ...props },
  ref
) {
  return (
    <Box
      ref={ref}
      component="button"
      onClick={onClick}
      sx={{
        display: 'flex',
        alignItems: 'center',
        gap: 0.75,
        px: 2,
        py: 0.75,
        borderRadius: 'var(--radius-pill)',
        border: 'none',
        bgcolor: active ? 'var(--color-primary)' : 'transparent',
        color: active ? 'var(--color-text-inverse)' : 'var(--color-text-secondary)',
        fontSize: 14,
        fontWeight: 600,
        cursor: 'pointer',
        transition: 'all 200ms ease',
        '&:hover': {
          bgcolor: active ? 'var(--color-primary)' : 'var(--color-surface-muted)',
          color: active ? 'var(--color-text-inverse)' : 'var(--color-text)',
        },
        ...sx,
      }}
      {...props}
    >
      {Icon && (typeof Icon === 'function' ? <Icon size={16} /> : Icon)}
      {children}
    </Box>
  )
})

NavLink.displayName = 'NavLink'

export const NavActions = forwardRef(function NavActions(
  { children, sx = {}, ...props },
  ref
) {
  return (
    <Box
      ref={ref}
      sx={{
        display: 'flex',
        alignItems: 'center',
        gap: 1,
        ...sx,
      }}
      {...props}
    >
      {children}
    </Box>
  )
})

NavActions.displayName = 'NavActions'

export const TabBar = forwardRef(function TabBar(
  { children, sx = {}, ...props },
  ref
) {
  return (
    <Box
      ref={ref}
      sx={{
        display: 'flex',
        alignItems: 'center',
        gap: 0.5,
        borderBottom: '1px solid var(--color-border)',
        px: 2,
        ...sx,
      }}
      {...props}
    >
      {children}
    </Box>
  )
})

TabBar.displayName = 'TabBar'

export const Tab = forwardRef(function Tab(
  { children, active = false, icon: Icon, onClick, sx = {}, ...props },
  ref
) {
  return (
    <Box
      ref={ref}
      component="button"
      onClick={onClick}
      sx={{
        display: 'flex',
        alignItems: 'center',
        gap: 0.5,
        px: 2,
        py: 1.5,
        border: 'none',
        borderBottom: active ? '2px solid var(--color-primary)' : '2px solid transparent',
        bgcolor: 'transparent',
        color: active ? 'var(--color-primary)' : 'var(--color-text-secondary)',
        fontSize: 14,
        fontWeight: 600,
        cursor: 'pointer',
        transition: 'all 200ms ease',
        '&:hover': {
          color: 'var(--color-text)',
          bgcolor: 'var(--color-surface-muted)',
        },
        ...sx,
      }}
      {...props}
    >
      {Icon && (typeof Icon === 'function' ? <Icon size={16} /> : Icon)}
      {children}
    </Box>
  )
})

Tab.displayName = 'Tab'
