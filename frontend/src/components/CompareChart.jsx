import { useEffect, useState } from 'react'
import { api } from '../api/client'
import { ScoreTimeline } from './ScoreTimeline'

function mergeTimelines(payload) {
  const map = new Map()
  for (const p of payload.timeline_a || []) {
    map.set(p.day, { day: p.day, score_a: p.score, score_b: null })
  }
  for (const p of payload.timeline_b || []) {
    const item = map.get(p.day) || { day: p.day, score_a: null, score_b: null }
    item.score_b = p.score
    map.set(p.day, item)
  }
  return [...map.values()].sort((a, b) => a.day - b.day)
}

export function CompareChart({ agentId }) {
  const [data, setData] = useState([])

  useEffect(() => {
    if (!agentId) return
    api.get(`/results/agents/${agentId}/timeline`).then((r) => setData(mergeTimelines(r.data)))
  }, [agentId])

  return <ScoreTimeline data={data} />
}
