import { useMemo, useRef, useState } from 'react'

import { Box, Paper, Typography } from '@mui/material'

export function DecisionTimeline({ timeline }) {
  const [hoverDay, setHoverDay] = useState(null)
  const leaveTimerRef = useRef(null)
  const timelineA = timeline?.timeline_a || []
  const timelineB = timeline?.timeline_b || []

  const daysWithDecisions = useMemo(() => {
    const aDecisions = timelineA.filter((r) => r.decision).map((r) => r.day)
    const bDecisions = timelineB.filter((r) => r.decision).map((r) => r.day)
    const maxDay = Math.max(
      ...timelineA.map((r) => r.day),
      ...timelineB.map((r) => r.day),
      1,
    )
    const result = []
    for (let d = 1; d <= maxDay; d++) {
      const aHas = aDecisions.includes(d)
      const bHas = bDecisions.includes(d)
      if (aHas || bHas) {
        const aDecision = timelineA.find((r) => r.day === d)?.decision || ''
        const bDecision = timelineB.find((r) => r.day === d)?.decision || ''
        result.push({
          day: d,
          aHas,
          bHas,
          differs: aDecision !== bDecision && aDecision && bDecision,
          aDecision,
          bDecision,
        })
      }
    }
    return result
  }, [timeline])

  if (daysWithDecisions.length === 0) {
    return <Typography variant="body2" sx={{ color: '#6b645c', textAlign: 'center', py: 4 }}>无决策记录</Typography>
  }

  const maxDay = daysWithDecisions[daysWithDecisions.length - 1]?.day || 1
  const hoverData = hoverDay ? daysWithDecisions.find((d) => d.day === hoverDay) : null

  const handleEnter = (day) => {
    if (leaveTimerRef.current) clearTimeout(leaveTimerRef.current)
    setHoverDay(day)
  }

  const handleLeave = () => {
    leaveTimerRef.current = setTimeout(() => setHoverDay(null), 150)
  }

  return (
    <Box>
      <Box sx={{ mb: 1 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
          <Typography variant="caption" sx={{ fontWeight: 600, color: '#6b7fd3' }}>Timeline A</Typography>
        </Box>
        <Box sx={{ position: 'relative', height: 40, mb: 1 }}>
          <Box sx={{ position: 'absolute', top: 18, left: 0, right: 0, height: 2, bgcolor: '#6b7fd3' }} />
          {daysWithDecisions.map((d) => (
            <Box
              key={`a-${d.day}`}
              onMouseEnter={() => handleEnter(d.day)}
              onMouseLeave={handleLeave}
              sx={{
                position: 'absolute',
                top: 10,
                left: `${(d.day / maxDay) * 100}%`,
                transform: 'translateX(-50%)',
                width: 14,
                height: 14,
                borderRadius: '50%',
                bgcolor: d.aHas ? '#6b7fd3' : '#e0ddd5',
                border: d.differs ? '3px solid #ffc107' : '2px solid white',
                boxShadow: d.differs ? '0 0 0 2px #ffc107' : '0 1px 3px rgba(0,0,0,0.2)',
                cursor: 'pointer',
                transition: 'transform 0.15s',
                '&:hover': { transform: 'translateX(-50%) scale(1.4)' },
              }}
            />
          ))}
        </Box>
      </Box>

      <Box sx={{ mb: 2 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
          <Typography variant="caption" sx={{ fontWeight: 600, color: '#d97757' }}>Timeline B</Typography>
        </Box>
        <Box sx={{ position: 'relative', height: 40 }}>
          <Box sx={{ position: 'absolute', top: 18, left: 0, right: 0, height: 2, bgcolor: '#d97757' }} />
          {daysWithDecisions.map((d) => (
            <Box
              key={`b-${d.day}`}
              onMouseEnter={() => handleEnter(d.day)}
              onMouseLeave={handleLeave}
              sx={{
                position: 'absolute',
                top: 10,
                left: `${(d.day / maxDay) * 100}%`,
                transform: 'translateX(-50%)',
                width: 14,
                height: 14,
                borderRadius: '50%',
                bgcolor: d.bHas ? '#d97757' : '#e0ddd5',
                border: d.differs ? '3px solid #ffc107' : '2px solid white',
                boxShadow: d.differs ? '0 0 0 2px #ffc107' : '0 1px 3px rgba(0,0,0,0.2)',
                cursor: 'pointer',
                transition: 'transform 0.15s',
                '&:hover': { transform: 'translateX(-50%) scale(1.4)' },
              }}
            />
          ))}
        </Box>
      </Box>

      <Paper
        onMouseEnter={() => hoverData && handleEnter(hoverData.day)}
        onMouseLeave={handleLeave}
        sx={{
          p: 1.5,
          borderRadius: 2,
          bgcolor: '#fffbee',
          border: hoverData ? '1px solid #ffc107' : '1px solid transparent',
          transition: 'opacity 0.12s',
          opacity: hoverData ? 1 : 0,
          pointerEvents: hoverData ? 'auto' : 'none',
          minHeight: 68,
        }}
      >
        {hoverData ? (
          <Box>
            <Typography variant="caption" sx={{ fontWeight: 700 }}>第 {hoverData.day} 天</Typography>
            <Box sx={{ mt: 0.5 }}>
              <Typography variant="caption" sx={{ color: '#6b7fd3' }}>A: </Typography>
              <Typography variant="body2" sx={{ display: 'inline' }}>{hoverData.aDecision || '（无）'}</Typography>
            </Box>
            <Box>
              <Typography variant="caption" sx={{ color: '#d97757' }}>B: </Typography>
              <Typography variant="body2" sx={{ display: 'inline' }}>{hoverData.bDecision || '（无）'}</Typography>
            </Box>
          </Box>
        ) : (
          <Box sx={{ height: 0, overflow: 'hidden' }} />
        )}
      </Paper>

      <Box sx={{ mt: 2, display: 'flex', gap: 2, flexWrap: 'wrap' }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
          <Box sx={{ width: 10, height: 10, borderRadius: '50%', bgcolor: '#6b7fd3', border: '2px solid white', boxShadow: '0 0 0 1px #ccc' }} />
          <Typography variant="caption">A 有决策</Typography>
        </Box>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
          <Box sx={{ width: 10, height: 10, borderRadius: '50%', bgcolor: '#d97757', border: '2px solid white', boxShadow: '0 0 0 1px #ccc' }} />
          <Typography variant="caption">B 有决策</Typography>
        </Box>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
          <Box sx={{ width: 12, height: 12, borderRadius: '50%', bgcolor: '#ffc107', border: '2px solid white', boxShadow: '0 0 0 2px #ffc107' }} />
          <Typography variant="caption">决策差异</Typography>
        </Box>
      </Box>
    </Box>
  )
}
