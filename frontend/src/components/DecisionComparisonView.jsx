import { useMemo, useState } from 'react'

import { Box, Chip, Typography } from '@mui/material'

const PAGE_SIZE = 10

export function DecisionComparisonView({ timeline }) {
  const [page, setPage] = useState(0)
  const [expandedDay, setExpandedDay] = useState(null)

  const rows = useMemo(() => {
    const a = timeline?.timeline_a || []
    const b = timeline?.timeline_b || []
    const maxLen = Math.max(a.length, b.length)
    return Array.from({ length: maxLen }, (_, i) => ({
      day: i + 1,
      decisionA: a[i]?.decision || null,
      decisionB: b[i]?.decision || null,
      futureMemoryB: b[i]?.future_memory || null,
    })).filter((r) => r.decisionA || r.decisionB)
  }, [timeline])

  const paginatedRows = rows.slice(0, (page + 1) * PAGE_SIZE)
  const hasMore = paginatedRows.length < rows.length

  const toggleExpand = (day) => {
    setExpandedDay(expandedDay === day ? null : day)
  }

  return (
    <Box>
      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: '50px 1fr 1fr',
          gap: 1,
          px: 1,
          py: 0.5,
          borderBottom: '2px solid #e0ddd5',
          fontSize: 12,
          fontWeight: 700,
          color: '#888',
        }}
      >
        <Box>天</Box>
        <Box>Timeline A 决策</Box>
        <Box>Timeline B 决策</Box>
      </Box>

      {paginatedRows.map((row) => (
        <Box
          key={row.day}
          onClick={() => toggleExpand(row.day)}
          sx={{
            display: 'grid',
            gridTemplateColumns: '50px 1fr 1fr',
            gap: 1,
            px: 1,
            py: 1,
            borderBottom: '1px solid #eee',
            cursor: 'pointer',
            bgcolor: row.decisionA !== row.decisionB ? '#fffbee' : 'transparent',
            '&:hover': { bgcolor: '#fafaf8' },
          }}
        >
          <Typography variant="caption" sx={{ fontWeight: 600, pt: 0.5 }}>{row.day}</Typography>
          <Box>
            <Typography variant="body2" sx={{ fontSize: 13, color: row.decisionA ? '#1a1a1a' : '#bbb' }}>
              {row.decisionA || '（无记录）'}
            </Typography>
          </Box>
          <Box>
            <Typography variant="body2" sx={{ fontSize: 13, color: row.decisionB ? '#1a1a1a' : '#bbb' }}>
              {row.decisionB || '（无记录）'}
            </Typography>
            {row.futureMemoryB && expandedDay === row.day && (
              <Typography variant="caption" sx={{ color: '#d97757', fontStyle: 'italic', display: 'block', mt: 0.5, fontSize: 11 }}>
                未来记忆: {row.futureMemoryB}
              </Typography>
            )}
          </Box>
        </Box>
      ))}

      {hasMore && (
        <Box sx={{ textAlign: 'center', mt: 1 }}>
          <Chip
            label="加载更多"
            size="small"
            onClick={() => setPage((p) => p + 1)}
            sx={{ cursor: 'pointer' }}
          />
        </Box>
      )}

      <Typography variant="caption" sx={{ color: '#888', display: 'block', mt: 1, px: 1 }}>
        {rows.length} 天有决策记录，黄色背景 = A/B 决策不同
      </Typography>
    </Box>
  )
}
