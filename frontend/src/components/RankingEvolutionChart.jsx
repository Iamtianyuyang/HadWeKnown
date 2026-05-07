import { useMemo, useState, useCallback } from 'react'

import { Box, Chip, Paper, Typography } from '@mui/material'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine,
} from 'recharts'

import { theme } from '../theme'
import { formatScore } from '../utils/format'

const t = theme.color

// 为每个学生分配颜色
const STUDENT_COLORS = [
  '#6b7fd3', '#d97757', '#5b8a72', '#c9554d', '#b98538',
  '#8b5a5a', '#7c6b8a', '#4a8b6b', '#d4a76a', '#6b8b8b',
  '#a67b5b', '#5b6b8b', '#8b7b6b', '#6b8b5b', '#8b5b6b',
]

function CustomTooltip({ active, payload, label, highlightedAgent }) {
  if (!active || !payload || payload.length === 0) return null

  // 按排名排序
  const sorted = [...payload]
    .filter((p) => p.value != null && p.value > 0)
    .sort((a, b) => a.value - b.value)

  return (
    <Paper sx={{
      p: 1.5, borderRadius: 2, border: `1px solid ${t.border}`,
      bgcolor: '#fff', boxShadow: '0 4px 12px rgba(0,0,0,0.1)',
      maxWidth: 220,
    }}>
      <Typography sx={{ fontSize: 12, fontWeight: 600, color: t.text, mb: 1 }}>
        Day {label}
      </Typography>
      {sorted.slice(0, 8).map((entry) => (
        <Box key={entry.dataKey} sx={{
          display: 'flex', alignItems: 'center', gap: 0.5, mb: 0.3,
          opacity: highlightedAgent && highlightedAgent !== entry.dataKey ? 0.3 : 1,
        }}>
          <Box sx={{
            width: 6, height: 6, borderRadius: '50%',
            bgcolor: entry.stroke, flexShrink: 0,
          }} />
          <Typography sx={{
            fontSize: 10, color: t.text,
            fontWeight: highlightedAgent === entry.dataKey ? 700 : 400,
            overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
          }}>
            #{entry.value} {entry.name}
          </Typography>
        </Box>
      ))}
      {sorted.length > 8 && (
        <Typography sx={{ fontSize: 9, color: t.textMuted, mt: 0.5 }}>
          +{sorted.length - 8} 更多...
        </Typography>
      )}
    </Paper>
  )
}

export function RankingEvolutionChart({ compareData, selectedAgentId, onSelectAgent }) {
  const [highlightedAgent, setHighlightedAgent] = useState(null)
  const [timeline, setTimeline] = useState('A')
  const agents = compareData?.agents || []

  // 计算每天的排名
  const { chartData, agentNames, agentColors } = useMemo(() => {
    if (agents.length === 0) return { chartData: [], agentNames: {}, agentColors: {} }

    const names = {}
    const colors = {}
    agents.forEach((agent, idx) => {
      names[agent.id] = agent.name || agent.id
      colors[agent.id] = STUDENT_COLORS[idx % STUDENT_COLORS.length]
    })

    // 获取所有天数
    const allDays = new Set()
    agents.forEach((agent) => {
      const timelineData = timeline === 'A' ? agent.timeline_a : agent.timeline_b
      if (timelineData) {
        timelineData.forEach((d) => allDays.add(d.day))
      }
    })
    const sortedDays = [...allDays].sort((a, b) => a - b)

    if (sortedDays.length === 0) return { chartData: [], agentNames: names, agentColors: colors }

    // 为每一天计算排名
    const data = sortedDays.map((day) => {
      const row = { day }

      // 收集当天所有学生的分数
      const scores = []
      agents.forEach((agent) => {
        const timelineData = timeline === 'A' ? agent.timeline_a : agent.timeline_b
        const dayData = timelineData?.find((d) => d.day === day)
        if (dayData) {
          scores.push({ id: agent.id, score: dayData.score || 0 })
        }
      })

      // 按分数排序计算排名
      scores.sort((a, b) => b.score - a.score)
      scores.forEach((item, rank) => {
        row[item.id] = rank + 1
      })

      return row
    })

    return { chartData: data, agentNames: names, agentColors: colors }
  }, [agents, timeline])

  const handleMouseEnter = useCallback((dataKey) => {
    setHighlightedAgent(dataKey)
  }, [])

  const handleMouseLeave = useCallback(() => {
    setHighlightedAgent(null)
  }, [])

  const handleClick = useCallback((dataKey) => {
    onSelectAgent?.(dataKey)
  }, [onSelectAgent])

  if (agents.length === 0 || chartData.length === 0) {
    return (
      <Paper sx={{ p: 3, borderRadius: 3, border: `1px solid ${t.border}`, bgcolor: '#fff', textAlign: 'center' }}>
        <Typography variant="body2" sx={{ color: t.textMuted }}>
          暂无排名数据
        </Typography>
      </Paper>
    )
  }

  const maxRank = agents.length

  return (
    <Paper sx={{ p: 2, borderRadius: 3, border: `1px solid ${t.border}`, bgcolor: '#fff' }}>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Typography variant="subtitle2" sx={{ fontWeight: 600, color: t.text }}>
            排名走势
          </Typography>
          <Box sx={{ display: 'flex', gap: 0.5 }}>
            <Chip
              label="Timeline A"
              size="small"
              onClick={() => setTimeline('A')}
              sx={{
                bgcolor: timeline === 'A' ? '#6b7fd3' : '#f0efec',
                color: timeline === 'A' ? '#fff' : t.textMuted,
                fontWeight: 600, fontSize: 11, height: 24,
                cursor: 'pointer',
              }}
            />
            <Chip
              label="Timeline B"
              size="small"
              onClick={() => setTimeline('B')}
              sx={{
                bgcolor: timeline === 'B' ? '#d97757' : '#f0efec',
                color: timeline === 'B' ? '#fff' : t.textMuted,
                fontWeight: 600, fontSize: 11, height: 24,
                cursor: 'pointer',
              }}
            />
          </Box>
        </Box>
        <Typography sx={{ fontSize: 11, color: t.textMuted }}>
          点击线条选中学生 · 悬停查看详情
        </Typography>
      </Box>

      <Box sx={{ width: '100%', height: 400 }}>
        <ResponsiveContainer>
          <LineChart data={chartData} margin={{ top: 10, right: 10, left: 10, bottom: 10 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f0efec" />
            <XAxis
              dataKey="day"
              tick={{ fontSize: 11, fill: t.textMuted }}
              label={{ value: '天数', position: 'insideBottomRight', offset: -5, fontSize: 11, fill: t.textMuted }}
            />
            <YAxis
              domain={[1, maxRank]}
              reversed
              tick={{ fontSize: 11, fill: t.textMuted }}
              label={{ value: '排名', angle: -90, position: 'insideLeft', offset: 5, fontSize: 11, fill: t.textMuted }}
              tickFormatter={(v) => `#${v}`}
            />
            <Tooltip
              content={<CustomTooltip highlightedAgent={highlightedAgent} />}
              cursor={{ stroke: t.border, strokeDasharray: '3 3' }}
            />
            {agents.map((agent) => {
              const isHighlighted = highlightedAgent === agent.id
              const isSelected = selectedAgentId === agent.id
              const color = agentColors[agent.id]

              return (
                <Line
                  key={agent.id}
                  type="monotone"
                  dataKey={agent.id}
                  name={agentNames[agent.id]}
                  stroke={color}
                  strokeWidth={isHighlighted || isSelected ? 3 : 1.5}
                  dot={false}
                  activeDot={{
                    r: 5,
                    fill: color,
                    stroke: '#fff',
                    strokeWidth: 2,
                  }}
                  opacity={
                    highlightedAgent
                      ? (isHighlighted ? 1 : 0.15)
                      : (selectedAgentId ? (isSelected ? 1 : 0.3) : 1)
                  }
                  style={{ cursor: 'pointer' }}
                  onMouseEnter={() => handleMouseEnter(agent.id)}
                  onMouseLeave={handleMouseLeave}
                  onClick={() => handleClick(agent.id)}
                />
              )
            })}
          </LineChart>
        </ResponsiveContainer>
      </Box>

      {/* 图例 */}
      <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, mt: 1, justifyContent: 'center' }}>
        {agents.slice(0, 15).map((agent) => {
          const color = agentColors[agent.id]
          const isSelected = selectedAgentId === agent.id
          const isHighlighted = highlightedAgent === agent.id

          return (
            <Box
              key={agent.id}
              onClick={() => onSelectAgent?.(agent.id)}
              onMouseEnter={() => setHighlightedAgent(agent.id)}
              onMouseLeave={() => setHighlightedAgent(null)}
              sx={{
                display: 'flex', alignItems: 'center', gap: 0.5,
                px: 1, py: 0.3, borderRadius: 1,
                cursor: 'pointer',
                bgcolor: isSelected ? '#f0efec' : 'transparent',
                border: isSelected ? `1px solid ${t.accent}` : '1px solid transparent',
                opacity: highlightedAgent ? (isHighlighted ? 1 : 0.4) : 1,
                transition: 'all 0.15s ease',
                '&:hover': { bgcolor: '#fafaf8' },
              }}
            >
              <Box sx={{ width: 8, height: 8, borderRadius: '50%', bgcolor: color }} />
              <Typography sx={{ fontSize: 10, color: t.text, fontWeight: isSelected ? 600 : 400 }}>
                {agentNames[agent.id]}
              </Typography>
            </Box>
          )
        })}
      </Box>
    </Paper>
  )
}
