import { useMemo, useState } from 'react'

import { Box, Button, Typography } from '@mui/material'

import { StudentCard } from './StudentCard'

export function StudentGallery({ agents, selectedAgentId, onSelectAgent }) {
  const [filter, setFilter] = useState('all')

  const filtered = useMemo(() => {
    if (!agents) return []
    switch (filter) {
      case 'improved':
        return agents.filter((a) => (a?.score_delta || 0) > 0)
      case 'declined':
        return agents.filter((a) => (a?.score_delta || 0) < 0)
      case 'anomaly':
        return agents.filter((a) => Boolean(a?.cheating_result) || (a?.mood || 1) < 0.3)
      default:
        return agents
    }
  }, [agents, filter])

  const pills = [
    { key: 'all', label: '全部' },
    { key: 'improved', label: '进步' },
    { key: 'declined', label: '退步' },
    { key: 'anomaly', label: '异常' },
  ]

  return (
    <Box>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
        <Typography variant="h6" sx={{ fontWeight: 700, color: '#1a1a1a' }}>
          学生画廊
        </Typography>
        <Box sx={{ display: 'flex', gap: 1 }}>
          {pills.map((p) => (
            <Button
              key={p.key}
              size="small"
              onClick={() => setFilter(p.key)}
              sx={{
                borderRadius: 999,
                textTransform: 'none',
                fontWeight: 600,
                bgcolor: filter === p.key ? '#1a1a1a' : 'transparent',
                color: filter === p.key ? '#fff' : '#6b645c',
                '&:hover': { bgcolor: filter === p.key ? '#1a1a1a' : '#f0efec' },
              }}
            >
              {p.label}
            </Button>
          ))}
        </Box>
      </Box>
      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))',
          gap: 2,
        }}
      >
        {filtered.map((agent) => (
          <StudentCard
            key={agent?.id}
            agent={agent}
            selected={selectedAgentId === agent?.id}
            onClick={onSelectAgent}
          />
        ))}
      </Box>
      {filtered.length === 0 && (
        <Typography variant="body2" sx={{ color: '#6b645c', textAlign: 'center', py: 4 }}>
          没有符合条件的学生
        </Typography>
      )}
    </Box>
  )
}
