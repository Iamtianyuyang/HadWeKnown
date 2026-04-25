import { useEffect, useState } from 'react'

import { Dialog, DialogContent, DialogTitle, IconButton, Tab, Tabs, Typography } from '@mui/material'

import CloseIcon from '@mui/icons-material/Close'

import { agentsApi, resultsApi } from '../api/client'
import { DecisionComparisonView } from './DecisionComparisonView'
import { DecisionEffectChart } from './DecisionEffectChart'
import { DecisionTimeline } from './DecisionTimeline'
import { FinalStateComparison } from './FinalStateComparison'

export function ComparisonDialog({ open, agentId, agentName, onClose }) {
  const [tab, setTab] = useState(0)
  const [timeline, setTimeline] = useState(null)

  useEffect(() => {
    if (!open || !agentId) {
      setTimeline(null)
      return
    }
    const metrics = 'score,mood,anxiety_level,subject_scores,decision,future_memory,day'
    resultsApi.getAgentTimeline(agentId).then((r) => {
      const data = r.data
      const hasData = data?.timeline_a?.length > 0 || data?.timeline_b?.length > 0
      if (hasData) {
        setTimeline(data)
      } else {
        // Fallback: read from in-memory store (during live simulation)
        Promise.all([
          agentsApi.history(agentId, { timeline: 'A', metrics, limit: 100 }),
          agentsApi.history(agentId, { timeline: 'B', metrics, limit: 100 }),
        ]).then(([aRes, bRes]) => {
          const a = Array.isArray(aRes.data) ? aRes.data : []
          const b = Array.isArray(bRes.data) ? bRes.data : []
          if (a.length > 0 || b.length > 0) {
            setTimeline({ timeline_a: a, timeline_b: b })
          } else {
            setTimeline(undefined)
          }
        }).catch(() => setTimeline(undefined))
      }
    }).catch(() => {
      // Fallback on error too
      Promise.all([
        agentsApi.history(agentId, { timeline: 'A', metrics, limit: 100 }),
        agentsApi.history(agentId, { timeline: 'B', metrics, limit: 100 }),
      ]).then(([aRes, bRes]) => {
        const a = Array.isArray(aRes.data) ? aRes.data : []
        const b = Array.isArray(bRes.data) ? bRes.data : []
        if (a.length > 0 || b.length > 0) {
          setTimeline({ timeline_a: a, timeline_b: b })
        } else {
          setTimeline(undefined)
        }
      }).catch(() => setTimeline(undefined))
    })
  }, [open, agentId])

  const tabs = [
    { label: '最终状态', component: FinalStateComparison },
    { label: '逐日决策', component: DecisionComparisonView },
    { label: '决策效果', component: DecisionEffectChart },
    { label: '决策时间线', component: DecisionTimeline },
  ]

  const ActiveTab = tabs[tab]?.component || FinalStateComparison

  return (
    <Dialog open={open} onClose={onClose} maxWidth={false} fullWidth
      PaperProps={{ sx: { width: 900, maxWidth: '90vw', height: '85vh', maxHeight: '85vh', borderRadius: 3 } }}
    >
      <DialogTitle sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', pb: 1 }}>
        <Typography variant="h6" sx={{ fontWeight: 700 }}>{agentName} — 完整对比</Typography>
        <IconButton onClick={onClose} size="small"><CloseIcon /></IconButton>
      </DialogTitle>
      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ px: 2, borderBottom: '1px solid #e8e5e0' }}>
        {tabs.map((t, i) => <Tab key={i} label={t.label} />)}
      </Tabs>
      <DialogContent sx={{ p: 2, overflowY: 'auto' }}>
        {timeline ? (
          <ActiveTab timeline={timeline} />
        ) : (
          <Typography variant="body2" sx={{ color: '#6b645c', textAlign: 'center', py: 4 }}>
            {timeline === null ? '加载中...' : '无法加载对比数据'}
          </Typography>
        )}
      </DialogContent>
    </Dialog>
  )
}
