import { useEffect, useMemo, useState } from 'react'

import { Box, Paper } from '@mui/material'

import { agentsApi, simulationApi } from '../api/client'
import { AnomalyEvents } from '../components/AnomalyEvents'
import { ChartsGroup } from '../components/ChartsGroup'
import { HeroCard } from '../components/HeroCard'
import { ParadoxQuickView } from '../components/ParadoxQuickView'
import { StudentDrawer } from '../components/StudentDrawer'
import { StudentGallery } from '../components/StudentGallery'
import { TeacherEventFeed } from '../components/TeacherEventFeed'
import { TeacherPanel } from '../components/TeacherPanel'

export function OverviewPage({ dayData, daySummary, events, status, compareData, onGoTimeline }) {
  const [agents, setAgents] = useState([])
  const [selectedAgentId, setSelectedAgentId] = useState(null)
  const [teacherEvents, setTeacherEvents] = useState([])

  useEffect(() => {
    agentsApi.list().then((r) => setAgents(r.data || [])).catch(() => {})
  }, [dayData])

  useEffect(() => {
    simulationApi.getTeacherInteractions().then((r) => setTeacherEvents(r.data?.events || [])).catch(() => {})
  }, [dayData])

  const handleTeacherSubmit = (payload) => {
    simulationApi.createTeacherInteraction(payload).then(() => {
      simulationApi.getTeacherInteractions().then((r) => setTeacherEvents(r.data?.events || []))
    }).catch(() => {})
  }

  const selectedAgent = useMemo(() => {
    return agents.find((a) => a?.id === selectedAgentId) || dayData?.agents?.find((a) => a?.id === selectedAgentId)
  }, [agents, dayData, selectedAgentId])

  const handleSelectAgent = (agent) => {
    setSelectedAgentId(agent?.id || null)
  }

  return (
    <Box sx={{ p: 3, pb: 10, display: 'flex', flexDirection: 'column', gap: 3 }}>
      <Box sx={{ animation: 'fadeIn 0.4s ease forwards' }}>
        <HeroCard daySummary={daySummary} events={events} agents={agents} />
      </Box>
      <Box sx={{ animation: 'fadeIn 0.45s ease forwards' }}>
        <Paper sx={{ p: 3, borderRadius: 4, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
          <StudentGallery
            agents={dayData?.agents || agents}
            selectedAgentId={selectedAgentId}
            onSelectAgent={handleSelectAgent}
          />
        </Paper>
      </Box>
      <Box sx={{ animation: 'fadeIn 0.5s ease forwards' }}>
        <ChartsGroup agents={dayData?.agents || agents} daySummary={daySummary} />
      </Box>
      <Box sx={{ animation: 'fadeIn 0.55s ease forwards' }}>
        <Paper sx={{ p: 3, borderRadius: 4, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
          <AnomalyEvents agents={dayData?.agents || agents} />
        </Paper>
      </Box>
      <Box sx={{ animation: 'fadeIn 0.6s ease forwards' }}>
        <Paper sx={{ p: 3, borderRadius: 4, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
          <ParadoxQuickView compareData={compareData} onGoTimeline={onGoTimeline} />
        </Paper>
      </Box>
      <Box sx={{ animation: 'fadeIn 0.65s ease forwards' }}>
        <TeacherPanel onSubmit={handleTeacherSubmit} />
      </Box>
      <Box sx={{ animation: 'fadeIn 0.7s ease forwards' }}>
        <TeacherEventFeed events={teacherEvents} />
      </Box>

      <StudentDrawer
        open={Boolean(selectedAgentId)}
        agent={selectedAgent}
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
    </Box>
  )
}
