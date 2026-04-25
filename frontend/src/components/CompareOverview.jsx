import { Box, Paper, Typography } from '@mui/material'

import { useMode } from '../hooks/useMode'
import { SankeyFlow } from './SankeyFlow'

export function CompareOverview({ compareData, sankeyData }) {
  const { isProfessional } = useMode()
  const summary = compareData?.summary || {}
  const improved = summary.improved || 0
  const worsened = summary.worsened || 0
  const unchanged = summary.unchanged || 0

  const stats = [
    { label: '进步', value: improved, color: '#5b8a72', bg: '#e8f5e9' },
    { label: '退步', value: worsened, color: '#c9554d', bg: '#ffebee' },
    { label: '不变', value: unchanged, color: '#9e9e9e', bg: '#f5f5f5' },
  ]

  return (
    <Box>
      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 2, mb: 2 }}>
        {stats.map((s) => (
          <Paper
            key={s.label}
            sx={{
              p: 2,
              borderRadius: 3,
              border: '1px solid #e8e5e0',
              bgcolor: s.bg,
              textAlign: 'center',
            }}
          >
            <Typography variant="h4" sx={{ fontWeight: 700, color: s.color }}>
              {s.value}
            </Typography>
            <Typography variant="body2" sx={{ color: '#6b645c' }}>
              {s.label}
            </Typography>
          </Paper>
        ))}
      </Box>
      {isProfessional && <SankeyFlow data={sankeyData} />}
    </Box>
  )
}
