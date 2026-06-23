/**
 * HadWeKnown Design System - BarChart Component
 *
 * 柱状图组件
 * - 支持多组数据
 * - 支持自定义颜色
 * - 支持 tooltip
 * - 支持响应式
 */

import { forwardRef } from 'react'

import { Box, Typography } from '@mui/material'
import {
  BarChart as RechartsBarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts'

export const BarChart = forwardRef(function BarChart(
  {
    data,
    bars,
    title,
    xAxisKey = 'name',
    yAxisLabel,
    xAxisLabel,
    height = 300,
    showGrid = true,
    showLegend = true,
    showTooltip = true,
    layout = 'vertical',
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
        <RechartsBarChart
          data={data}
          layout={layout}
          margin={{ top: 5, right: 20, left: 10, bottom: 5 }}
        >
          {showGrid && (
            <CartesianGrid
              strokeDasharray="3 3"
              stroke="var(--color-border-light)"
              horizontal={layout === 'vertical'}
              vertical={layout === 'horizontal'}
            />
          )}
          <XAxis
            type={layout === 'vertical' ? 'number' : 'category'}
            dataKey={layout === 'vertical' ? undefined : xAxisKey}
            tick={{ fontSize: 11, fill: 'var(--color-text-muted)' }}
            axisLine={{ stroke: 'var(--color-border)' }}
            tickLine={false}
            label={xAxisLabel ? { value: xAxisLabel, position: 'insideBottomRight', offset: -5, fontSize: 11 } : undefined}
          />
          <YAxis
            type={layout === 'vertical' ? 'category' : 'number'}
            dataKey={layout === 'vertical' ? xAxisKey : undefined}
            tick={{ fontSize: 11, fill: 'var(--color-text-muted)' }}
            axisLine={false}
            tickLine={false}
            label={yAxisLabel ? { value: yAxisLabel, angle: -90, position: 'insideLeft', fontSize: 11 } : undefined}
            width={layout === 'vertical' ? 80 : undefined}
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
          {bars.map((bar, i) => (
            <Bar
              key={i}
              dataKey={bar.key}
              name={bar.label || bar.key}
              fill={bar.color || `var(--color-${i === 0 ? 'primary' : 'accent'})`}
              radius={[4, 4, 0, 0]}
              maxBarSize={40}
            />
          ))}
        </RechartsBarChart>
      </ResponsiveContainer>
    </Box>
  )
})

BarChart.displayName = 'BarChart'
