import { useEffect, useRef, useState } from 'react'
import { api } from '../api/client'
import { AgentCard } from '../components/AgentCard'
import { StudentDetailPanel } from '../components/StudentDetailPanel'

export function SimulationDashboard({ dayData, connected, status, settings, onSettingsChange, onSaveSettings }) {
  const [simConfig, setSimConfig] = useState(null)
  const [selectedAgentId, setSelectedAgentId] = useState(null)
  const [selectedTimeline, setSelectedTimeline] = useState([])
  const [paramsCollapsed, setParamsCollapsed] = useState(false)
  const [llmParamsCollapsed, setLlmParamsCollapsed] = useState(true)
  const [logs, setLogs] = useState([])
  const [latestSeq, setLatestSeq] = useState(0)
  const [logFilter, setLogFilter] = useState('all') // all, info, warn, error
  const [autoScroll, setAutoScroll] = useState(true)
  const latestSeqRef = useRef(0)
  const logEndRef = useRef(null)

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

  useEffect(() => {
    latestSeqRef.current = latestSeq
  }, [latestSeq])

  useEffect(() => {
    let timer = null
    let alive = true

    const pull = () => {
      api.get('/simulation/logs', { params: { since: latestSeqRef.current, limit: 200 } }).then((r) => {
        if (!alive) return
        const nextLogs = r.data?.logs || []
        const seq = Number(r.data?.latest_seq || latestSeqRef.current)
        if (nextLogs.length > 0) {
          setLogs((prev) => [...prev, ...nextLogs].slice(-500))
        }
        setLatestSeq(seq)
      }).catch(() => {})
    }

    pull()
    timer = setInterval(pull, 1000)
    return () => {
      alive = false
      if (timer) clearInterval(timer)
    }
  }, [])

  useEffect(() => {
    if (autoScroll && logEndRef.current) {
      logEndRef.current.scrollIntoView({ behavior: 'smooth' })
    }
  }, [logs, autoScroll])

  const handleLLMSettingsChange = (key, value) => {
    onSettingsChange('llm_request', {
      ...settings.llm_request,
      [key]: value,
    })
  }

  const clearLogs = () => {
    setLogs([])
  }

  const filteredLogs = logs.filter(log => {
    if (logFilter === 'all') return true
    return log.level === logFilter
  })

  const progressHint = `当前进度：Timeline ${dayData?.timeline || status?.timeline || '-'} · Day ${liveDay}/${totalDays} · WS ${connected ? '连接中' : '断开'}`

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

        {/* LLM Optimization Settings */}
        <div className="row config-header" style={{ marginTop: '12px' }}>
          <div className="panel-title">LLM 性能优化</div>
          <button type="button" className="ctrl-btn" onClick={() => setLlmParamsCollapsed((v) => !v)}>
            {llmParamsCollapsed ? '展开' : '折叠'}
          </button>
        </div>
        {!llmParamsCollapsed ? <div className="settings-grid">
          <label className="setting-field">
            最大并发数
            <input type="number" min="1" max="32" value={settings.llm_request?.max_concurrency ?? 8} onChange={(e) => handleLLMSettingsChange('max_concurrency', Number(e.target.value))} disabled={isRunning} />
          </label>
          <label className="setting-field">
            重试次数
            <input type="number" min="0" max="10" value={settings.llm_request?.max_retries ?? 3} onChange={(e) => handleLLMSettingsChange('max_retries', Number(e.target.value))} disabled={isRunning} />
          </label>
          <label className="setting-field">
            初始退避(秒)
            <input type="number" step="0.1" min="0.1" max="5" value={settings.llm_request?.retry_base_seconds ?? 0.5} onChange={(e) => handleLLMSettingsChange('retry_base_seconds', Number(e.target.value))} disabled={isRunning} />
          </label>
          <label className="setting-field">
            最大退避(秒)
            <input type="number" step="0.5" min="1" max="30" value={settings.llm_request?.retry_max_seconds ?? 4.0} onChange={(e) => handleLLMSettingsChange('retry_max_seconds', Number(e.target.value))} disabled={isRunning} />
          </label>
          <label className="setting-field" style={{ gridColumn: 'span 2' }}>
            <input type="checkbox" checked={settings.llm_request?.enable_response_cache ?? true} onChange={(e) => handleLLMSettingsChange('enable_response_cache', e.target.checked)} disabled={isRunning} />
            启用响应缓存
          </label>
          <label className="setting-field">
            缓存条目数
            <input type="number" min="100" max="10000" value={settings.llm_request?.cache_max_entries ?? 1000} onChange={(e) => handleLLMSettingsChange('cache_max_entries', Number(e.target.value))} disabled={isRunning} />
          </label>
          <label className="setting-field" style={{ gridColumn: 'span 2' }}>
            <input type="checkbox" checked={settings.llm_request?.cache_semantic_key ?? true} onChange={(e) => handleLLMSettingsChange('cache_semantic_key', e.target.checked)} disabled={isRunning} />
            语义化缓存键（忽略分数/情绪微小变化，大幅提升缓存命中率）
          </label>
          <label className="setting-field" style={{ gridColumn: 'span 2' }}>
            <input type="checkbox" checked={settings.llm_request?.enable_batch_requests ?? false} onChange={(e) => handleLLMSettingsChange('enable_batch_requests', e.target.checked)} disabled={isRunning} />
            启用批量请求（实验性功能：将多个 prompt 合并到一次 API 请求中，可能提升速度）
          </label>
          <label className="setting-field">
            每批请求数
            <input type="number" min="2" max="16" value={settings.llm_request?.batch_size ?? 4} onChange={(e) => handleLLMSettingsChange('batch_size', Number(e.target.value))} disabled={isRunning || !settings.llm_request?.enable_batch_requests} />
          </label>
          <label className="setting-field">
            批量格式
            <select value={settings.llm_request?.batch_format ?? 'json'} onChange={(e) => handleLLMSettingsChange('batch_format', e.target.value)} disabled={isRunning || !settings.llm_request?.enable_batch_requests}>
              <option value="json">JSON 数组（推荐）</option>
              <option value="separator">分隔线</option>
            </select>
          </label>
        </div> : null}

        <div className="config-note">
          {isRunning ? '模拟运行中，参数已锁定；停止后可修改。' : '参数在启动 Timeline A 前生效。'} 当前配置: 请求模式={simConfig?.llm_request?.request_type || '--'} 模型={simConfig?.llm_request?.model || '--'}
        </div>

        <div className="config-actions">
          <button type="button" className="ctrl-btn primary" onClick={onSaveSettings}>💾 保存参数</button>
          <button
            type="button"
            className="ctrl-btn"
            onClick={() => {
              const name = prompt('输入会话名称（可选）：', `manual_save_${new Date().toLocaleDateString('zh-CN')}`)
              if (name !== null) {
                api.post('/simulation/sessions/save-current', { name }).then(() => {
                  alert('会话已保存！')
                }).catch(err => {
                  alert('保存失败: ' + (err.message || '未知错误'))
                })
              }
            }}
          >
            📦 保存会话
          </button>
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

      <div className="panel">
        <div className="row">
          <div className="panel-title">运行日志</div>
          <div className="log-controls">
            <select className="log-filter" value={logFilter} onChange={(e) => setLogFilter(e.target.value)}>
              <option value="all">全部</option>
              <option value="info">信息</option>
              <option value="warn">警告</option>
              <option value="error">错误</option>
            </select>
            <label className="log-auto-scroll">
              <input type="checkbox" checked={autoScroll} onChange={(e) => setAutoScroll(e.target.checked)} />
              自动滚动
            </label>
            <button type="button" className="ctrl-btn" onClick={clearLogs} style={{ height: '28px', padding: '0 10px', fontSize: '11px' }}>
              清空
            </button>
            <span className="mini-badge">{progressHint}</span>
          </div>
        </div>
        <div className="run-log-wrap">
          {filteredLogs.length === 0 ? <div className="run-log-empty">暂无日志，启动模拟后会实时显示执行进度。</div> : null}
          {filteredLogs.map((log) => (
            <div key={log.seq} className={`run-log-row lv-${log.level || 'info'}`}>
              <span className="log-seq">#{log.seq}</span>
              <span className="log-main">{log.message}</span>
              <span className="log-meta">
                {log.timeline ? `T=${log.timeline}` : ''}
                {log.day !== null && log.day !== undefined ? ` Day=${log.day}` : ''}
                {log.agents ? ` agents=${log.agents}` : ''}
                {log.llm_calls_delta ? ` llm+${log.llm_calls_delta}` : ''}
                {log.llm_calls_total ? ` llm_total=${log.llm_calls_total}` : ''}
                {log.event ? ` event=${log.event}` : ''}
              </span>
            </div>
          ))}
          <div ref={logEndRef} />
        </div>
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
