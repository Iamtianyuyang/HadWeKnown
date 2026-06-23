/**
 * HadWeKnown Design System - Toast Component
 *
 * 消息提示组件
 * - 支持多种类型（success, warning, error, info）
 * - 支持自动关闭
 * - 支持手动关闭
 */

import { forwardRef, useState, useEffect, useCallback } from 'react'

import { Box, IconButton, Typography } from '@mui/material'
import { X, CheckCircle, Warning, Info, XCircle } from '@phosphor-icons/react'

const icons = {
  success: CheckCircle,
  warning: Warning,
  error: XCircle,
  info: Info,
}

const colors = {
  success: {
    bg: 'var(--color-success-light)',
    border: 'var(--color-success)',
    icon: 'var(--color-success)',
    text: 'var(--color-success)',
  },
  warning: {
    bg: 'var(--color-warning-light)',
    border: 'var(--color-warning)',
    icon: 'var(--color-warning)',
    text: 'var(--color-warning)',
  },
  error: {
    bg: 'var(--color-danger-light)',
    border: 'var(--color-danger)',
    icon: 'var(--color-danger)',
    text: 'var(--color-danger)',
  },
  info: {
    bg: 'var(--color-info-light)',
    border: 'var(--color-info)',
    icon: 'var(--color-info)',
    text: 'var(--color-info)',
  },
}

export const Toast = forwardRef(function Toast(
  {
    message,
    type = 'info',
    duration = 5000,
    onClose,
    sx = {},
    ...props
  },
  ref
) {
  const [visible, setVisible] = useState(true)

  const IconComponent = icons[type] || icons.info
  const colorScheme = colors[type] || colors.info

  // 自动关闭
  useEffect(() => {
    if (duration > 0) {
      const timer = setTimeout(() => {
        setVisible(false)
        onClose?.()
      }, duration)
      return () => clearTimeout(timer)
    }
  }, [duration, onClose])

  // 手动关闭
  const handleClose = useCallback(() => {
    setVisible(false)
    onClose?.()
  }, [onClose])

  if (!visible) return null

  return (
    <Box
      ref={ref}
      sx={{
        display: 'flex',
        alignItems: 'flex-start',
        gap: 1.5,
        p: 2,
        borderRadius: 'var(--radius-lg)',
        bgcolor: colorScheme.bg,
        border: '1px solid',
        borderColor: colorScheme.border,
        boxShadow: 'var(--shadow-md)',
        maxWidth: 400,
        animation: 'slideIn 300ms ease',
        '@keyframes slideIn': {
          from: {
            opacity: 0,
            transform: 'translateY(-10px)',
          },
          to: {
            opacity: 1,
            transform: 'translateY(0)',
          },
        },
        ...sx,
      }}
      {...props}
    >
      <IconComponent
        size={20}
        style={{ color: colorScheme.icon, flexShrink: 0, marginTop: 2 }}
      />
      <Box sx={{ flex: 1 }}>
        <Typography
          variant="body2"
          sx={{
            color: 'var(--color-text)',
            fontWeight: 500,
            lineHeight: 1.5,
          }}
        >
          {message}
        </Typography>
      </Box>
      <IconButton
        size="small"
        onClick={handleClose}
        sx={{
          color: 'var(--color-text-muted)',
          '&:hover': {
            color: 'var(--color-text)',
          },
        }}
      >
        <X size={16} />
      </IconButton>
    </Box>
  )
})

Toast.displayName = 'Toast'
