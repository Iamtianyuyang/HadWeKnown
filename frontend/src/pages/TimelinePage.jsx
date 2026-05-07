import { useEffect, useState } from 'react'

import { Box, Chip, Paper, Typography } from '@mui/material'

import { resultsApi } from '../api/client'
import { CompareIndividual } from '../components/CompareIndividual'
import { CompareOverview } from '../components/CompareOverview'
import { CompareRanking } from '../components/CompareRanking'
import { StudentDrawer } from '../components/StudentDrawer'
import { theme } from '../theme'
import { formatScore } from '../utils/format'

const t = theme.color

export function TimelinePage({ compareData, onRefreshCompare }) {
  const [sankeyData, setSankeyData] = useState({ flows: [], tier_counts: { A: {}, B: {} } })
  const [selectedAgentId, setSelectedAgentId] = useState(null)

  useEffect(() => {
    resultsApi.getSankey().then((r) => setSankeyData(r.data || { flows: [], tier_counts: { A: {}, B: {} } }))
  }, [compareData])

  const selectedAgent = (compareData?.agents || []).find((a) => a?.id === selectedAgentId)
  const agents = compareData?.agents || []
  const summary = compareData?.summary || {}

  // 计算统计信息
  const avgScoreA = agents.length > 0 ? agents.reduce((sum, a) => sum + (a?.score_a || 0), 0) / agents.length : 0
  const avgScoreB = agents.length > 0 ? agents.reduce((sum, a) => sum + (a?.score_b || 0), 0) / agents.length : 0
  const avgDelta = avgScoreB - avgScoreA
  const maxImprover = agents.length > 0 ? agents.reduce((max, a) => ((a?.score_b || 0) - (a?.score_a || 0)) > ((max?.score_b || 0) - (max?.score_a || 0)) ? a : max, agents[0]) : null
  const maxDecliner = agents.length > 0 ? agents.reduce((min, a) => ((a?.score_b || 0) - (a?.score_a || 0)) < ((min?.score_b || 0) - (min?.score_a || 0)) ? a : min, agents[0]) : null

  return (
    <Box sx={{ p: 3, pb: 10, display: 'flex', flexDirection: 'column', gap: 3 }}>
      {/* Header */}
      <Box sx={{ animation: 'fadeIn 0.35s ease forwards' }}>
        <Paper sx={{ p: 2.5, borderRadius: 4, border: `1px solid ${t.border}`, bgcolor: t.surface, boxShadow: '0 2px 8px rgba(28,26,23,0.04)' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
              <Typography sx={{ fontWeight: 700, color: t.text, fontSize: 18 }}>A/B 时间线对比</Typography>
              <Chip label={`${agents.length} 名学生`} size="small" sx={{ bgcolor: '#f0efec', color: t.textMuted, fontWeight: 600, borderRadius: 1 }} />
            </Box>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Chip label={`进步 ${summary.improved || 0}`} size="small" sx={{ bgcolor: '#e8f5e9', color: '#2e7d32', fontWeight: 600, borderRadius: 1 }} />
              <Chip label={`退步 ${summary.worsened || 0}`} size="small" sx={{ bgcolor: '#ffebee', color: '#c62828', fontWeight: 600, borderRadius: 1 }} />
            </Box>
          </Box>
          <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 2 }}>
            <Box sx={{ textAlign: 'center' }}>
              <Typography sx={{ fontSize: 12, color: t.textMuted }}>A 轮均分</Typography>
              <Typography sx={{ fontWeight: 700, color: '#6b7fd3', fontSize: 20 }}>{formatScore(avgScoreA)}</Typography>
            </Box>
            <Box sx={{ textAlign: 'center' }}>
              <Typography sx={{ fontSize: 12, color: t.textMuted }}>B 轮均分</Typography>
              <Typography sx={{ fontWeight: 700, color: '#d97757', fontSize: 20 }}>{formatScore(avgScoreB)}</Typography>
            </Box>
            <Box sx={{ textAlign: 'center' }}>
              <Typography sx={{ fontSize: 12, color: t.textMuted }}>均分变化</Typography>
              <Typography sx={{ fontWeight: 700, color: avgDelta >= 0 ? '#5b8a72' : '#c9554d', fontSize: 20 }}>
                {avgDelta >= 0 ? '+' : ''}{formatScore(avgDelta)}
              </Typography>
            </Box>
            <Box sx={{ textAlign: 'center' }}>
              <Typography sx={{ fontSize: 12, color: t.textMuted }}>最大进步</Typography>
              <Typography sx={{ fontWeight: 700, color: '#5b8a72', fontSize: 16 }}>
                {maxImprover?.name || '--'}
              </Typography>
              <Typography sx={{ fontSize: 11, color: '#5b8a72' }}>
                +{formatScore((maxImprover?.score_b || 0) - (maxImprover?.score_a || 0))}
              </Typography>
            </Box>
          </Box>
        </Paper>
      </Box>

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
