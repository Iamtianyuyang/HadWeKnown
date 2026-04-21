import { useEffect, useState } from 'react'
import { api } from '../api/client'
import { AgentCard } from '../components/AgentCard'
import { StudentDetailPanel } from '../components/StudentDetailPanel'

export function SimulationDashboard({ dayData, connected, status, settings, onSettingsChange, onSaveSettings }) {
  const [simConfig, setSimConfig] = useState(null)
  const [selectedAgentId, setSelectedAgentId] = useState(null)
  const [selectedTimeline, setSelectedTimeline] = useState([])
  const [paramsCollapsed, setParamsCollapsed] = useState(false)

  useEffect(() => {
    api.get('/simulation/config').then((r) => setSimConfig(r.data))
  }, [])

  const agents = dayData?.agents || []
  const liveDay = dayData?.day ?? status?.current_day ?? 0
  const totalDays = status?.total_days ?? 365
  const pct = Math.round((liveDay / Math.max(1, totalDays)) * 100)
  const selectedAgent = agents.find((a) => a.id === selectedAgentId) || null
  const isRunning = status?.status === 'running' || status?.status === 'paused'
  const avgScore = agents.length ? agents.reduce((s, a) => s + Number(a.score || 0), 0) / agents.length : 0
  const avgMood = agents.length ? agents.reduce((s, a) => s + Number(a.mood || 0), 0) / agents.length : 0
  const avgDelta = agents.length ? agents.reduce((s, a) => s + Number(a.score_delta || 0), 0) / agents.length : 0

  useEffect(() => {
    if (!selectedAgentId) return
    api.get(`/agents/${selectedAgentId}/history`, { params: { timeline: 'current' } }).then((r) => {
      const live = r.data || []
      if (live.length > 0) {
        setSelectedTimeline(live)
        return
      }
      api.get(`/results/agents/${selectedAgentId}/timeline`).then((resp) => {
        const payload = resp.data || {}
        const key = String(dayData?.timeline || 'A').toUpperCase() === 'B' ? 'timeline_b' : 'timeline_a'
        setSelectedTimeline(payload[key] || [])
      })
    })
  }, [selectedAgentId, dayData?.timeline])

  useEffect(() => {
    if (isRunning) setParamsCollapsed(true)
  }, [isRunning])

  return (
    <div className="page" style={{ display: 'block' }}>
      <div className="progress-bar-wrap">
        <div className="progress-header">
          <div>
            <div className="progress-title">Timeline {dayData?.timeline || status?.timeline || '-'} — 实时模拟</div>
            <div style={{ marginTop: 4 }}>
              <span className="event-tag">今日事件：{dayData?.event || '常规学习日'}</span>
              <span className="mini-badge">{connected ? 'WS 实时连接中' : 'WS 断开'}</span>
            </div>
          </div>
          <div className="progress-meta">Day {liveDay} / {totalDays} · {pct}%</div>
        </div>
        <div className="progress-track"><div className="progress-fill" style={{ width: `${pct}%` }} /></div>
      </div>

      <div className="stats-row">
        <div className="stat-card">
          <div className="stat-label">参与人数</div>
          <div className="stat-val">{agents.length || status?.total_agents || 0}</div>
          <div className="stat-sub">来自 agents 配置</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">平均分数</div>
          <div className="stat-val">{avgScore.toFixed(1)}</div>
          <div className="stat-sub">较昨日 {avgDelta >= 0 ? '+' : ''}{avgDelta.toFixed(2)}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">平均情绪</div>
          <div className="stat-val">{avgMood.toFixed(3)}</div>
          <div className="stat-sub">越接近 1 越稳定</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">当前时间线</div>
          <div className="stat-val" style={{ fontSize: 16, color: '#534AB7' }}>{dayData?.timeline || status?.timeline || '-'}</div>
          <div className="stat-sub">{isRunning ? '运行中' : '未运行'}</div>
        </div>
      </div>

      <div className="panel config-panel">
        <div className="row config-header">
          <div className="panel-title">开跑前参数设置</div>
          <button type="button" className="ctrl-btn" onClick={() => setParamsCollapsed((v) => !v)}>
            {paramsCollapsed ? '展开' : '折叠'}
          </button>
        </div>
        {!paramsCollapsed ? <div className="settings-grid">
          <label className="setting-field">开始日期<input value={settings.start_date} onChange={(e) => onSettingsChange('start_date', e.target.value)} disabled={isRunning} /></label>
          <label className="setting-field">开始天数<input type="number" value={settings.start_day} onChange={(e) => onSettingsChange('start_day', e.target.value)} disabled={isRunning} /></label>
          <label className="setting-field">结束天数<input type="number" value={settings.end_day} onChange={(e) => onSettingsChange('end_day', e.target.value)} disabled={isRunning} /></label>
          <label className="setting-field">回溯天数<input type="number" value={settings.rewind_day} onChange={(e) => onSettingsChange('rewind_day', e.target.value)} disabled={isRunning} /></label>
          <label className="setting-field">请求间隔（秒）<input type="number" step="0.1" value={settings.request_interval_seconds} onChange={(e) => onSettingsChange('request_interval_seconds', e.target.value)} disabled={isRunning} /></label>
          <label className="setting-field">随机种子<input type="number" value={settings.rng_seed} onChange={(e) => onSettingsChange('rng_seed', e.target.value)} disabled={isRunning} /></label>
        </div> : null}
        <div className="config-note">
          {isRunning ? '模拟运行中，参数已锁定；停止后可修改。' : '参数在启动 Timeline A 前生效。'} 当前配置: 请求模式={simConfig?.llm_request?.request_type || '--'} 模型={simConfig?.llm_request?.model || '--'}
        </div>

        <div className="config-actions">
          <button type="button" className="ctrl-btn primary" onClick={onSaveSettings}>💾 保存参数</button>
        </div>
      </div>

      <div className="agent-grid">
        {agents.map((a) => (
          <AgentCard
            key={a.id}
            agent={a}
            selected={a.id === selectedAgentId}
            onClick={() => setSelectedAgentId(a.id)}
          />
        ))}
      </div>

      <StudentDetailPanel
        open={Boolean(selectedAgent)}
        agent={selectedAgent}
        timelineRows={selectedTimeline}
        timelineName={dayData?.timeline || status?.timeline}
        simConfig={simConfig}
        onClose={() => setSelectedAgentId(null)}
      />
    </div>
  )
}
