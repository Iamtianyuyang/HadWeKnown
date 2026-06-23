/**
 * HadWeKnown Design System - LineChart Component
 *
 * 折线图组件
 * - 支持多条线
 * - 支持自定义颜色
 * - 支持 tooltip
 * - 支持响应式
 */

import { forwardRef } from 'react'

import { Box, Typography } from '@mui/material'
import {
  LineChart as RechartsLineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts'

export const LineChart = forwardRef(function LineChart(
  {
    data,
    lines,
    title,
    xAxisKey = 'day',
    yAxisLabel,
    xAxisLabel,
    height = 300,
    showGrid = true,
    showLegend = true,
    showTooltip = true,
    sx = {},
    ...props
  },
  ref
) {
  if (!data || data.length === 0) {
    return (
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          height,
          color: 'var(--color-text-muted)',
          ...sx,
        }}
      >
        <Typography variant="body2">暂无数据</Typography>
      </Box>
    )
  }

  return (
    <Box ref={ref} sx={{ width: '100%', ...sx }} {...props}>
      {title && (
        <Typography
          variant="subtitle2"
          sx={{ fontWeight: 600, mb: 1.5, color: 'var(--color-text)' }}
        >
          {title}
        </Typography>
      )}
      <ResponsiveContainer width="100%" height={height}>
        <RechartsLineChart data={data} margin={{ top: 5, right: 20, left: 10, bottom: 5 }}>
          {showGrid && (
            <CartesianGrid
              strokeDasharray="3 3"
              stroke="var(--color-border-light)"
              vertical={false}
            />
          )}
          <XAxis
            dataKey={xAxisKey}
            tick={{ fontSize: 11, fill: 'var(--color-text-muted)' }}
            axisLine={{ stroke: 'var(--color-border)' }}
            tickLine={false}
            label={xAxisLabel ? { value: xAxisLabel, position: 'insideBottomRight', offset: -5, fontSize: 11 } : undefined}
          />
          <YAxis
            tick={{ fontSize: 11, fill: 'var(--color-text-muted)' }}
            axisLine={false}
            tickLine={false}
            label={yAxisLabel ? { value: yAxisLabel, angle: -90, position: 'insideLeft', fontSize: 11 } : undefined}
          />
          {showTooltip && (
            <Tooltip
              contentStyle={{
                bgcolor: 'var(--color-surface)',
                border: '1px solid var(--color-border)',
                borderRadius: 'var(--radius-md)',
                boxShadow: 'var(--shadow-md)',
                fontSize: 12,
              }}
              labelStyle={{ fontWeight: 600, color: 'var(--color-text)' }}
            />
          )}
          {showLegend && (
            <Legend
              wrapperStyle={{ fontSize: 12, color: 'var(--color-text-secondary)' }}
            />
          )}
          {lines.map((line, i) => (
            <Line
              key={i}
              type="monotone"
              dataKey={line.key}
              name={line.label || line.key}
              stroke={line.color || `var(--color-${i === 0 ? 'primary' : 'accent'})`}
              strokeWidth={line.strokeWidth || 2}
              dot={line.dot !== undefined ? line.dot : false}
              activeDot={{ r: 5, fill: line.color || 'var(--color-primary)' }}
              strokeDasharray={line.dashed ? '5 5' : undefined}
            />
          ))}
        </RechartsLineChart>
      </ResponsiveContainer>
    </Box>
  )
})

LineChart.displayName = 'LineChart'
