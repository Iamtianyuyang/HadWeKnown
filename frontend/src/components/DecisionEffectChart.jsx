import { useEffect, useMemo, useState } from 'react'

import { Box, MenuItem, Paper, Select, Typography } from '@mui/material'
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

import { formatScore, roundToHalf } from '../utils/format'

export function DecisionEffectChart({ timeline }) {
  const timelineA = timeline?.timeline_a || []
  const timelineB = timeline?.timeline_b || []

  const decisionDays = useMemo(() => {
    const set = new Set()
    timelineA.forEach((r) => { if (r.decision) set.add(r.day) })
    timelineB.forEach((r) => { if (r.decision) set.add(r.day) })
    return Array.from(set).sort((a, b) => a - b)
  }, [timeline])

  const [selectedDay, setSelectedDay] = useState(decisionDays[0] || 1)
  const [windowSize, setWindowSize] = useState(5)

  const chartData = useMemo(() => {
    const aIdx = timelineA.findIndex((r) => r.day >= selectedDay)
    const bIdx = timelineB.findIndex((r) => r.day >= selectedDay)
    const aSlice = aIdx >= 0 ? timelineA.slice(aIdx, aIdx + windowSize) : []
    const bSlice = bIdx >= 0 ? timelineB.slice(bIdx, bIdx + windowSize) : []
    const maxLen = Math.max(aSlice.length, bSlice.length)
    return Array.from({ length: maxLen }, (_, i) => ({
      offset: i,
      scoreA: roundToHalf(Number(aSlice[i]?.score || 0)),
      scoreB: roundToHalf(Number(bSlice[i]?.score || 0)),
    }))
  }, [timelineA, timelineB, selectedDay, windowSize])

  useEffect(() => {
    if (decisionDays.length > 0 && !decisionDays.includes(selectedDay)) {
      setSelectedDay(decisionDays[0])
    }
  }, [decisionDays])

  const aStart = chartData.length > 0 ? chartData[0].scoreA : 0
  const bStart = chartData.length > 0 ? chartData[0].scoreB : 0
  const aEnd = chartData.length > 0 ? chartData[chartData.length - 1].scoreA : 0
  const bEnd = chartData.length > 0 ? chartData[chartData.length - 1].scoreB : 0

  return (
    <Box>
      <Box sx={{ display: 'flex', gap: 2, mb: 2, alignItems: 'center' }}>
        <Box>
          <Typography variant="caption" sx={{ color: '#888', display: 'block', mb: 0.5 }}>选择决策日</Typography>
          <Select
            size="small"
            value={selectedDay}
            onChange={(e) => setSelectedDay(Number(e.target.value))}
            sx={{ minWidth: 180, fontSize: 13 }}
          >
            {decisionDays.map((d) => (
              <MenuItem key={d} value={d}>
                第 {d} 天 — {(timelineA.find((r) => r.day === d)?.decision || timelineB.find((r) => r.day === d)?.decision || '').slice(0, 20)}
              </MenuItem>
            ))}
          </Select>
        </Box>
        <Box>
          <Typography variant="caption" sx={{ color: '#888', display: 'block', mb: 0.5 }}>追踪窗口</Typography>
          <Select
            size="small"
            value={windowSize}
            onChange={(e) => setWindowSize(Number(e.target.value))}
            sx={{ minWidth: 100, fontSize: 13 }}
          >
            {[3, 5, 7, 10].map((n) => (
              <MenuItem key={n} value={n}>后续 {n} 天</MenuItem>
            ))}
          </Select>
        </Box>
      </Box>

      <Paper sx={{ p: 1.5, borderRadius: 2, border: '1px solid #e8e5e0' }}>
        <Box sx={{ width: '100%', height: 250 }}>
          <ResponsiveContainer>
            <LineChart data={chartData}>
              <XAxis dataKey="offset" tick={{ fontSize: 11 }} label={{ value: '决策后天数', position: 'insideBottom', offset: -5, fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Line type="monotone" dataKey="scoreA" stroke="#6b7fd3" strokeWidth={2} dot={{ r: 3 }} name="A" />
              <Line type="monotone" dataKey="scoreB" stroke="#d97757" strokeWidth={2} dot={{ r: 3 }} name="B" />
            </LineChart>
          </ResponsiveContainer>
        </Box>
      </Paper>

      <Box sx={{ display: 'flex', gap: 3, mt: 1, justifyContent: 'center' }}>
        <Box sx={{ textAlign: 'center' }}>
          <Typography variant="caption" sx={{ color: '#6b7fd3', fontWeight: 600 }}>A 变化</Typography>
          <Typography variant="body2" sx={{ fontWeight: 700, color: aEnd - aStart >= 0 ? '#5b8a72' : '#c9554d' }}>
            {aEnd - aStart >= 0 ? '+' : ''}{formatScore(aEnd - aStart)}
          </Typography>
        </Box>
        <Box sx={{ textAlign: 'center' }}>
          <Typography variant="caption" sx={{ color: '#d97757', fontWeight: 600 }}>B 变化</Typography>
          <Typography variant="body2" sx={{ fontWeight: 700, color: bEnd - bStart >= 0 ? '#5b8a72' : '#c9554d' }}>
            {bEnd - bStart >= 0 ? '+' : ''}{formatScore(bEnd - bStart)}
          </Typography>
        </Box>
      </Box>
    </Box>
  )
}
