import { useMemo } from 'react'

import { Box, Typography } from '@mui/material'

/**
 * 热力图卡片组件
 *
 * 功能：
 * - 展示学生在不同天数的情绪/成绩变化热力图
 * - 支持按指标（情绪/成绩/焦虑）筛选
 * - 颜色深浅表示数值高低
 */
export function HeatmapCard({ data, metric = 'score', title = '热力图分析' }) {
  const processedData = useMemo(() => {
    if (!data || !data.students || data.students.length === 0) return []

    return data.students.map((student) => ({
      id: student.id,
      name: student.name,
      values: (student.daily_values || []).slice(-30), // 最近30天
    }))
  }, [data])

  const maxValue = useMemo(() => {
    let max = 0
    processedData.forEach((student) => {
      student.values.forEach((v) => {
        if (v > max) max = v
      })
    })
    return max || 1
  }, [processedData])

  const getColor = (value) => {
    const intensity = value / maxValue
    if (metric === 'score') {
      // 成绩：绿色系
      return `rgba(91, 138, 114, ${0.2 + intensity * 0.8})`
    } else if (metric === 'mood') {
      // 情绪：蓝色系
      return `rgba(107, 127, 211, ${0.2 + intensity * 0.8})`
    } else {
      // 焦虑：红色系
      return `rgba(201, 85, 77, ${0.2 + intensity * 0.8})`
    }
  }

  if (processedData.length === 0) {
    return (
      <Box sx={{
        bgcolor: 'var(--color-surface)',
        border: '1px solid var(--color-border)',
        borderRadius: 'var(--radius-xl)',
        boxShadow: 'var(--shadow-card)',
        p: 3,
        textAlign: 'center',
      }}>
        <Typography variant="subtitle2" sx={{ fontWeight: 700, color: 'var(--color-text)', mb: 1 }}>
          {title}
        </Typography>
        <Typography variant="body2" sx={{ color: 'var(--color-text-muted)' }}>
          暂无热力图数据
        </Typography>
      </Box>
    )
  }

  return (
    <Box sx={{
      bgcolor: 'var(--color-surface)',
      border: '1px solid var(--color-border)',
      borderRadius: 'var(--radius-xl)',
      boxShadow: 'var(--shadow-card)',
      backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,0.5) 0%, transparent 100%)',
      overflow: 'hidden',
      transition: 'all 200ms ease',
      '&:hover': {
        boxShadow: 'var(--shadow-elevated)',
      },
    }}>
      <Box sx={{ px: 2, pt: 2, pb: 1 }}>
        <Typography variant="subtitle2" sx={{ fontWeight: 700, color: 'var(--color-text)' }}>
          {title}
        </Typography>
        <Typography variant="caption" sx={{ color: 'var(--color-text-muted)' }}>
          最近 {processedData[0]?.values.length || 0} 天
        </Typography>
      </Box>
      <Box sx={{ px: 1, pb: 1, overflowX: 'auto' }}>
        <Box sx={{ minWidth: 600 }}>
          {/* 头部：天数标签 */}
          <Box sx={{ display: 'flex', mb: 0.5 }}>
            <Box sx={{ width: 80, flexShrink: 0 }} />
            {processedData[0]?.values.map((_, dayIndex) => (
              <Box
                key={dayIndex}
                sx={{
                  width: 20,
                  height: 20,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontSize: 9,
                  color: 'var(--color-text-muted)',
                }}
              >
                {dayIndex + 1}
              </Box>
            ))}
          </Box>

          {/* 热力图主体 */}
          {processedData.map((student) => (
            <Box key={student.id} sx={{ display: 'flex', mb: 0.5 }}>
              <Box sx={{
                width: 80,
                flexShrink: 0,
                display: 'flex',
                alignItems: 'center',
                fontSize: 10,
                fontWeight: 600,
                color: 'var(--color-text)',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
                whiteSpace: 'nowrap',
              }}>
                {student.name}
              </Box>
              {student.values.map((value, dayIndex) => (
                <Box
                  key={dayIndex}
                  sx={{
                    width: 20,
                    height: 20,
                    bgcolor: getColor(value),
                    borderRadius: 2,
                    mr: 0.5,
                    transition: 'all 150ms ease',
                    '&:hover': {
                      transform: 'scale(1.2)',
                      zIndex: 1,
                    },
                  }}
                  title={`${student.name} - Day ${dayIndex + 1}: ${value.toFixed(1)}`}
                />
              ))}
            </Box>
          ))}
        </Box>
      </Box>
    </Box>
  )
}