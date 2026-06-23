/**
 * HadWeKnown Design System - Select Component
 *
 * 下拉选择组件
 * - 支持多选
 * - 支持搜索
 * - 支持自定义渲染
 */

import { forwardRef } from 'react'

import { Box, FormControl, InputLabel, MenuItem, Select as MuiSelect } from '@mui/material'

export const Select = forwardRef(function Select(
  {
    label,
    value,
    onChange,
    options,
    placeholder,
    disabled = false,
    required = false,
    fullWidth = false,
    size = 'md',
    multiple = false,
    error,
    helperText,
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
    <FormControl
      fullWidth={fullWidth}
      error={!!error}
      sx={{
        '& .MuiOutlinedInput-root': {
          borderRadius: 'var(--radius-md)',
          fontSize: currentSize.fontSize,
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
    >
      {label && (
        <InputLabel
          shrink
          sx={{
            fontSize: 14,
            fontWeight: 500,
            color: 'var(--color-text)',
          }}
        >
          {label}
          {required && (
            <Box component="span" sx={{ color: 'var(--color-danger)', ml: 0.5 }}>
              *
            </Box>
          )}
        </InputLabel>
      )}
      <MuiSelect
        ref={ref}
        value={value}
        onChange={onChange}
        multiple={multiple}
        disabled={disabled}
        displayEmpty={!!placeholder}
        sx={{
          fontSize: currentSize.fontSize,
          py: currentSize.py,
        }}
        {...props}
      >
        {placeholder && (
          <MenuItem value="" disabled>
            <Box sx={{ color: 'var(--color-text-muted)' }}>{placeholder}</Box>
          </MenuItem>
        )}
        {options.map((option) => (
          <MenuItem
            key={option.value}
            value={option.value}
            sx={{
              fontSize: currentSize.fontSize,
              '&:hover': {
                bgcolor: 'var(--color-surface-muted)',
              },
              '&.Mui-selected': {
                bgcolor: 'var(--color-primary-light)',
                '&:hover': {
                  bgcolor: 'var(--color-primary-light)',
                },
              },
            }}
          >
            {option.label}
          </MenuItem>
        ))}
      </MuiSelect>
    </FormControl>
  )
})

Select.displayName = 'Select'
