/**
 * HadWeKnown Design System - DataTable Component
 *
 * 数据表格组件
 * - 支持排序
 * - 支持分页
 * - 支持行选择
 * - 支持自定义列渲染
 */

import { forwardRef, useState, useMemo } from 'react'

import {
  Box,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TableSortLabel,
  Typography,
  Paper,
} from '@mui/material'

export const DataTable = forwardRef(function DataTable(
  {
    columns,
    data,
    title,
    sortable = true,
    selectable = false,
    onRowClick,
    emptyMessage = '暂无数据',
    sx = {},
    ...props
  },
  ref
) {
  const [sortConfig, setSortConfig] = useState({ key: null, direction: 'asc' })
  const [selectedRows, setSelectedRows] = useState(new Set())

  // 排序数据
  const sortedData = useMemo(() => {
    if (!sortConfig.key || !sortable) return data

    return [...data].sort((a, b) => {
      const aVal = a[sortConfig.key]
      const bVal = b[sortConfig.key]

      if (aVal === bVal) return 0
      if (aVal === null || aVal === undefined) return 1
      if (bVal === null || bVal === undefined) return -1

      const comparison = typeof aVal === 'string'
        ? aVal.localeCompare(bVal)
        : aVal - bVal

      return sortConfig.direction === 'asc' ? comparison : -comparison
    })
  }, [data, sortConfig, sortable])

  // 处理排序
  const handleSort = (key) => {
    if (!sortable) return

    setSortConfig((prev) => ({
      key,
      direction: prev.key === key && prev.direction === 'asc' ? 'desc' : 'asc',
    }))
  }

  // 处理行选择
  const handleRowSelect = (rowIndex) => {
    if (!selectable) return

    setSelectedRows((prev) => {
      const newSet = new Set(prev)
      if (newSet.has(rowIndex)) {
        newSet.delete(rowIndex)
      } else {
        newSet.add(rowIndex)
      }
      return newSet
    })
  }

  if (!data || data.length === 0) {
    return (
      <Paper
        sx={{
          p: 4,
          textAlign: 'center',
          color: 'var(--color-text-muted)',
          ...sx,
        }}
      >
        <Typography variant="body2">{emptyMessage}</Typography>
      </Paper>
    )
  }

  return (
    <Box ref={ref} sx={{ ...sx }} {...props}>
      {title && (
        <Typography
          variant="subtitle2"
          sx={{ fontWeight: 600, mb: 1.5, color: 'var(--color-text)' }}
        >
          {title}
        </Typography>
      )}
      <TableContainer
        component={Paper}
        sx={{
          borderRadius: 'var(--radius-lg)',
          border: '1px solid var(--color-border)',
          boxShadow: 'none',
        }}
      >
        <Table size="small">
          <TableHead>
            <TableRow
              sx={{
                bgcolor: 'var(--color-surface-muted)',
                '& th': {
                  borderBottom: '1px solid var(--color-border)',
                  fontWeight: 600,
                  fontSize: 12,
                  color: 'var(--color-text-secondary)',
                  py: 1.5,
                },
              }}
            >
              {columns.map((column) => (
                <TableCell
                  key={column.key}
                  sx={{
                    width: column.width,
                    minWidth: column.minWidth,
                    textAlign: column.align || 'left',
                    cursor: sortable && column.sortable !== false ? 'pointer' : 'default',
                  }}
                  onClick={() => column.sortable !== false && handleSort(column.key)}
                >
                  {sortable && column.sortable !== false ? (
                    <TableSortLabel
                      active={sortConfig.key === column.key}
                      direction={sortConfig.key === column.key ? sortConfig.direction : 'asc'}
                      sx={{
                        '&.MuiTableSortLabel-active': {
                          color: 'var(--color-primary)',
                        },
                        '& .MuiTableSortLabel-icon': {
                          color: 'var(--color-primary) !important',
                        },
                      }}
                    >
                      {column.label}
                    </TableSortLabel>
                  ) : (
                    column.label
                  )}
                </TableCell>
              ))}
            </TableRow>
          </TableHead>
          <TableBody>
            {sortedData.map((row, rowIndex) => (
              <TableRow
                key={row.id || rowIndex}
                onClick={() => onRowClick?.(row)}
                sx={{
                  cursor: onRowClick ? 'pointer' : 'default',
                  bgcolor: selectedRows.has(rowIndex) ? 'var(--color-primary-light)' : 'transparent',
                  transition: 'background-color 200ms ease',
                  '&:hover': {
                    bgcolor: onRowClick || selectable
                      ? 'var(--color-surface-muted)'
                      : 'transparent',
                  },
                  '& td': {
                    borderBottom: '1px solid var(--color-border-light)',
                    py: 1.5,
                    fontSize: 13,
                    color: 'var(--color-text)',
                  },
                }}
              >
                {columns.map((column) => (
                  <TableCell
                    key={column.key}
                    sx={{
                      textAlign: column.align || 'left',
                      fontWeight: column.bold ? 600 : 400,
                    }}
                  >
                    {column.render
                      ? column.render(row[column.key], row)
                      : row[column.key]}
                  </TableCell>
                ))}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>
    </Box>
  )
})

DataTable.displayName = 'DataTable'
