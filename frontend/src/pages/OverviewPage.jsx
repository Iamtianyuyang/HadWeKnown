import { useMemo } from 'react'

import { useMode } from '../contexts/ModeContext'
import { SimulationDashboard } from './SimulationDashboard'

function value(value, digits = 1) {
  const n = Number(value)
  if (Number.isNaN(n)) return '--'
  return n.toFixed(digits)
}

export function OverviewPage({ daySummary, events, ...dashboardProps }) {
  const { isProfessional } = useMode()
  const latestEvents = useMemo(() => {
    const list = Array.isArray(events) ? [...events] : []
    return list.sort((a, b) => Number(b.day || 0) - Number(a.day || 0)).slice(0, 3)
  }, [events])

  return (
    <div>
      <div className="page" style={{ paddingBottom: 0 }}>
        <div className="stats-row">
          <div className="stat-card">
            <div className="stat-label">平均分</div>
            <div className="stat-val">{value(daySummary?.avg_score, 1)}</div>
            <div className="stat-sub">分差 {value(daySummary?.score_spread, 1)}</div>
          </div>
          <div className="stat-card">
            <div className="stat-label">平均情绪</div>
            <div className="stat-val">{value(daySummary?.avg_mood, 2)}</div>
            <div className="stat-sub">焦虑 {value(daySummary?.avg_anxiety, 2)}</div>
          </div>
          <div className="stat-card">
            <div className="stat-label">睡眠 / 学习</div>
            <div className="stat-val">{value(daySummary?.avg_sleep_hours, 1)}h</div>
            <div className="stat-sub">学习 {value(daySummary?.avg_study_hours, 1)}h</div>
          </div>
          <div className="stat-card">
            <div className="stat-label">异常计数</div>
            <div className="stat-val">{value(daySummary?.anomaly_count, 0)}</div>
            <div className="stat-sub">当日需关注行为</div>
          </div>
        </div>

        <div className="panel" style={{ marginBottom: 10 }}>
          <div className="panel-title">近期事件</div>
          {latestEvents.length ? (
            latestEvents.map((event) => (
              <div key={`${event.timeline}-${event.day}-${event.name}`} className="stat-sub" style={{ marginBottom: 6 }}>
                {event.timeline} · Day {event.day} · {event.name}
              </div>
            ))
          ) : (
            <div className="stat-sub">暂无可展示事件</div>
          )}
        </div>
      </div>
      <SimulationDashboard {...dashboardProps} compact={!isProfessional} />
    </div>
  )
}
