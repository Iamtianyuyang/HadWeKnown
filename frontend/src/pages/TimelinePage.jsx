import { useEffect, useState } from 'react'

import { Box, Paper } from '@mui/material'

import { resultsApi } from '../api/client'
import { CompareIndividual } from '../components/CompareIndividual'
import { CompareOverview } from '../components/CompareOverview'
import { CompareRanking } from '../components/CompareRanking'
import { StudentDrawer } from '../components/StudentDrawer'

export function TimelinePage({ compareData, onRefreshCompare }) {
  const [sankeyData, setSankeyData] = useState({ flows: [], tier_counts: { A: {}, B: {} } })
  const [selectedAgentId, setSelectedAgentId] = useState(null)

  useEffect(() => {
    resultsApi.getSankey().then((r) => setSankeyData(r.data || { flows: [], tier_counts: { A: {}, B: {} } }))
  }, [compareData])

  const selectedAgent = (compareData?.agents || []).find((a) => a?.id === selectedAgentId)

  return (
    <Box sx={{ p: 3, pb: 10, display: 'flex', flexDirection: 'column', gap: 3 }}>
      <Paper sx={{ p: 3, borderRadius: 4, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
        <CompareOverview compareData={compareData} sankeyData={sankeyData} />
      </Paper>
      <Paper sx={{ p: 3, borderRadius: 4, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
        <CompareRanking
          compareData={compareData}
          onSelectAgent={setSelectedAgentId}
          selectedAgentId={selectedAgentId}
        />
      </Paper>
      <CompareIndividual compareData={compareData} selectedAgentId={selectedAgentId} />

      <StudentDrawer
        open={Boolean(selectedAgentId)}
        agent={selectedAgent}
        onClose={() => setSelectedAgentId(null)}
        onPrev={() => {
          const list = compareData?.agents || []
          const idx = list.findIndex((a) => a?.id === selectedAgentId)
          if (idx > 0) setSelectedAgentId(list[idx - 1]?.id)
        }}
        onNext={() => {
          const list = compareData?.agents || []
          const idx = list.findIndex((a) => a?.id === selectedAgentId)
          if (idx >= 0 && idx < list.length - 1) setSelectedAgentId(list[idx + 1]?.id)
        }}
      />
    </Box>
  )
}
