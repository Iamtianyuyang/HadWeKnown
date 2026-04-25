import { useEffect, useMemo, useState } from 'react'

import { Box, Chip, Paper, Tab, Tabs, Typography } from '@mui/material'

import { agentsApi } from '../api/client'
import { AnomalyEvents } from '../components/AnomalyEvents'
import { ChartsGroup } from '../components/ChartsGroup'
import { HeroCard } from '../components/HeroCard'
import { LogViewerDialog } from '../components/LogViewerDialog'
import { ParadoxQuickView } from '../components/ParadoxQuickView'
import { StudentDrawer } from '../components/StudentDrawer'
import { StudentGallery } from '../components/StudentGallery'
import { TeacherInteractionPanel } from '../components/TeacherInteractionPanel'
import { theme } from '../theme'
import { formatScore } from '../utils/format'

const t = theme.color

export function OverviewPage({ dayData, daySummary, events, status, compareData, onGoTimeline }) {
  const [agents, setAgents] = useState([])
  const [selectedAgentId, setSelectedAgentId] = useState(null)
  const [contentTab, setContentTab] = useState(0)
  const [logOpen, setLogOpen] = useState(false)

  useEffect(() => {
    agentsApi.list().then((r) => setAgents(r.data || [])).catch(() => {})
  }, [dayData])

  const selectedAgent = useMemo(() => {
    return agents.find((a) => a?.id === selectedAgentId) || dayData?.agents?.find((a) => a?.id === selectedAgentId)
  }, [agents, dayData, selectedAgentId])

  const handleSelectAgent = (agent) => {
    setSelectedAgentId(agent?.id || null)
  }

  return (
    <Box sx={{ p: 3, pb: 10, display: 'flex', flexDirection: 'column', gap: 3 }}>
      {/* HeroCard */}
      <Box sx={{ animation: 'fadeIn 0.4s ease forwards' }}>
        <HeroCard daySummary={daySummary} events={events} agents={agents} />
      </Box>

      {/* Student Gallery */}
      <Box sx={{ animation: 'fadeIn 0.45s ease forwards' }}>
        <Paper sx={{ p: 3, borderRadius: 4, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
          <StudentGallery
            agents={dayData?.agents || agents}
            selectedAgentId={selectedAgentId}
            onSelectAgent={handleSelectAgent}
          />
        </Paper>
      </Box>

      {/* Tab navigation */}
      <Box sx={{ animation: 'fadeIn 0.5s ease forwards' }}>
        <Tabs value={contentTab} onChange={(_, v) => setContentTab(v)} sx={{ borderBottom: '1px solid #e0ddd5', mb: 2 }}>
          <Tab label="📊 图表" />
          <Tab label="👨‍🏫 老师互动" />
          <Tab label="⚠️ 异常" />
          <Tab label="🔄 A/B 对比" />
        </Tabs>

        {contentTab === 0 && (
          <ChartsGroup agents={dayData?.agents || agents} daySummary={daySummary} />
        )}

        {contentTab === 1 && (
          <TeacherInteractionPanel />
        )}

        {contentTab === 2 && (
          <Paper sx={{ p: 3, borderRadius: 4, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
            <AnomalyEvents agents={dayData?.agents || agents} />
          </Paper>
        )}

        {contentTab === 3 && (
          <Paper sx={{ p: 3, borderRadius: 4, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
            <ParadoxQuickView compareData={compareData} onGoTimeline={onGoTimeline} />
          </Paper>
        )}
      </Box>

      {/* Student Drawer */}
      <StudentDrawer
        open={Boolean(selectedAgentId)}
        agent={selectedAgent}
        dayData={dayData}
        onClose={() => setSelectedAgentId(null)}
        onPrev={() => {
          const list = dayData?.agents || agents
          const idx = list.findIndex((a) => a?.id === selectedAgentId)
          if (idx > 0) setSelectedAgentId(list[idx - 1]?.id)
        }}
        onNext={() => {
          const list = dayData?.agents || agents
          const idx = list.findIndex((a) => a?.id === selectedAgentId)
          if (idx >= 0 && idx < list.length - 1) setSelectedAgentId(list[idx + 1]?.id)
        }}
      />

      {/* Log Viewer */}
      <LogViewerDialog open={logOpen} onClose={() => setLogOpen(false)} />
    </Box>
  )
}
