/**
 * HadWeKnown Design System - Input Component
 *
 * 特性：
 * - 多种变体（default, filled, outlined）
 * - 错误状态
 * - 帮助文本
 * - 图标支持
 * - 无障碍支持
 */

import { forwardRef } from 'react'

import { Box, TextField } from '@mui/material'

export const Input = forwardRef(function Input(
  {
    label,
    placeholder,
    value,
    onChange,
    error,
    helperText,
    disabled = false,
    required = false,
    fullWidth = false,
    size = 'md',
    icon: Icon,
    sx = {},
    ...props
  },
  ref
) {
  const sizeStyles = {
    sm: { fontSize: 13, py: 0.75 },
    md: { fontSize: 14, py: 1 },
    lg: { fontSize: 15, py: 1.25 },
  }

  const currentSize = sizeStyles[size] || sizeStyles.md

  return (
    <Box sx={{ width: fullWidth ? '100%' : 'auto' }}>
      {label && (
        <Box
          component="label"
          sx={{
            display: 'block',
            fontSize: 14,
            fontWeight: 500,
            color: 'var(--color-text)',
            mb: 1,
          }}
        >
          {label}
          {required && (
            <Box component="span" sx={{ color: 'var(--color-danger)', ml: 0.5 }}>
              *
            </Box>
          )}
        </Box>
      )}
      <TextField
        ref={ref}
        value={value}
        onChange={onChange}
        placeholder={placeholder}
        disabled={disabled}
        error={!!error}
        helperText={helperText}
        fullWidth={fullWidth}
        InputProps={{
          startAdornment: Icon && <Icon size={18} style={{ marginRight: 8, opacity: 0.5 }} />,
        }}
        sx={{
          '& .MuiOutlinedInput-root': {
            borderRadius: 'var(--radius-md)',
            fontSize: currentSize.fontSize,
            py: currentSize.py,
            bgcolor: 'var(--color-surface)',
            border: '1px solid var(--color-border)',
            transition: 'all 200ms ease',

            '&:hover': {
              borderColor: 'var(--color-border-hover)',
            },
            '&.Mui-focused': {
              borderColor: 'var(--color-primary)',
              boxShadow: '0 0 0 3px var(--color-primary-light)',
            },
            '&.Mui-error': {
              borderColor: 'var(--color-danger)',
              boxShadow: '0 0 0 3px var(--color-danger-light)',
            },
          },
          '& .MuiInputLabel-root': {
            fontSize: 14,
            color: 'var(--color-text-secondary)',
          },
          '& .MuiFormHelperText-root': {
            fontSize: 12,
            color: error ? 'var(--color-danger)' : 'var(--color-text-muted)',
          },
          ...sx,
        }}
        {...props}
      />
    </Box>
  )
})

Input.displayName = 'Input'
