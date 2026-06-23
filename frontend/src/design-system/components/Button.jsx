/**
 * HadWeKnown Design System - Button Component
 *
 * 特性：
 * - 多种变体（primary, secondary, ghost, danger）
 * - 多种尺寸（sm, md, lg）
 * - 加载状态
 * - 图标支持
 * - 无障碍支持
 */

import { forwardRef } from 'react'

import { Box, CircularProgress } from '@mui/material'

const variants = {
  primary: {
    bgcolor: 'var(--color-primary)',
    color: 'var(--color-text-inverse)',
    boxShadow: 'var(--shadow-ambient)',
    backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,0.15) 0%, transparent 100%)',
    '&:hover': {
      bgcolor: 'var(--color-primary)',
      filter: 'brightness(0.95)',
      boxShadow: 'var(--shadow-elevated)',
      transform: 'translateY(-1px)',
    },
    '&:active': {
      transform: 'translateY(0) scale(0.98)',
      boxShadow: 'var(--shadow-pressed)',
    },
  },
  secondary: {
    bgcolor: 'var(--color-surface)',
    color: 'var(--color-text)',
    border: '1px solid var(--color-border)',
    boxShadow: 'var(--shadow-ambient)',
    backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,0.4) 0%, transparent 100%)',
    '&:hover': {
      bgcolor: 'var(--color-surface)',
      borderColor: 'var(--color-border-hover)',
      boxShadow: 'var(--shadow-elevated)',
      transform: 'translateY(-1px)',
    },
    '&:active': {
      bgcolor: 'var(--color-surface-muted)',
      transform: 'translateY(0)',
      boxShadow: 'var(--shadow-pressed)',
    },
  },
  ghost: {
    bgcolor: 'transparent',
    color: 'var(--color-text-secondary)',
    '&:hover': {
      bgcolor: 'var(--color-surface-muted)',
      color: 'var(--color-text)',
    },
    '&:active': {
      bgcolor: 'var(--color-surface-muted)',
    },
  },
  danger: {
    bgcolor: 'var(--color-danger)',
    color: 'var(--color-text-inverse)',
    '&:hover': {
      bgcolor: 'var(--color-danger)',
      filter: 'brightness(0.9)',
    },
    '&:active': {
      transform: 'scale(0.98)',
    },
  },
}

const sizes = {
  sm: {
    px: 1.5,
    py: 0.75,
    fontSize: 13,
    gap: 0.75,
    iconSize: 16,
    height: 32,
  },
  md: {
    px: 2,
    py: 1,
    fontSize: 14,
    gap: 1,
    iconSize: 18,
    height: 36,
  },
  lg: {
    px: 3,
    py: 1.25,
    fontSize: 15,
    gap: 1.25,
    iconSize: 20,
    height: 44,
  },
}

export const Button = forwardRef(function Button(
  {
    children,
    variant = 'primary',
    size = 'md',
    icon: Icon,
    iconPosition = 'left',
    loading = false,
    disabled = false,
    fullWidth = false,
    'aria-label': ariaLabel,
    onClick,
    sx = {},
    ...props
  },
  ref
) {
  const variantStyles = variants[variant] || variants.primary
  const sizeStyles = sizes[size] || sizes.md

  const isDisabled = disabled || loading

  return (
    <Box
      ref={ref}
      component="button"
      role="button"
      tabIndex={isDisabled ? -1 : 0}
      disabled={isDisabled}
      aria-label={ariaLabel}
      aria-busy={loading}
      aria-disabled={isDisabled}
      onClick={!isDisabled ? onClick : undefined}
      onKeyDown={(e) => {
        if (isDisabled) return
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault()
          onClick?.(e)
        }
      }}
      sx={{
        // Reset
        appearance: 'none',
        border: 'none',
        outline: 'none',
        cursor: isDisabled ? 'not-allowed' : 'pointer',
        userSelect: 'none',
        whiteSpace: 'nowrap',

        // Layout
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        gap: sizeStyles.gap,
        px: sizeStyles.px,
        py: sizeStyles.py,
        height: sizeStyles.height,
        minWidth: sizeStyles.height,
        width: fullWidth ? '100%' : 'auto',

        // Typography
        fontFamily: 'inherit',
        fontSize: sizeStyles.fontSize,
        fontWeight: 600,
        lineHeight: 1,

        // Radius
        borderRadius: 'var(--radius-md)',

        // Transition
        transition: 'all 200ms ease',

        // Focus visible
        '&:focus-visible': {
          outline: 'none',
          boxShadow: '0 0 0 3px var(--color-primary-light)',
        },

        // Disabled
        ...(isDisabled && {
          opacity: 0.5,
          pointerEvents: 'none',
        }),

        // Variant styles
        ...variantStyles,

        // User overrides
        ...sx,
      }}
      {...props}
    >
      {loading && (
        <CircularProgress
          size={sizeStyles.iconSize}
          sx={{ color: 'inherit' }}
        />
      )}
      {!loading && Icon && iconPosition === 'left' && (
        <Icon size={sizeStyles.iconSize} />
      )}
      {children}
      {!loading && Icon && iconPosition === 'right' && (
        <Icon size={sizeStyles.iconSize} />
      )}
    </Box>
  )
})

Button.displayName = 'Button'
