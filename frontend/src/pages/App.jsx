import { useState } from 'react'
import { CompareView } from './CompareView'
import { ParadoxView } from './ParadoxView'
import { SimulationDashboard } from './SimulationDashboard'
import { ReplayPanel } from '../components/ReplayPanel'
import { useSimulationWS } from '../hooks/useSimulationWS'
import { api } from '../api/client'
import { useEffect } from 'react'

export function App() {
  const [tab, setTab] = useState('dashboard')
  const [showReplay, setShowReplay] = useState(false)
  const { dayData, connected } = useSimulationWS()
  const [status, setStatus] = useState(null)
  const [compareData, setCompareData] = useState({ summary: {}, agents: [] })
  const [speed, setSpeed] = useState('normal')
  const [settings, setSettings] = useState({
    start_date: '',
    start_day: 0,
    end_day: 10,
    rewind_day: 5,
    request_interval_seconds: 0,
    rng_seed: 42,
    llm_request: {
      max_concurrency: 8,
      max_retries: 3,
      retry_base_seconds: 0.5,
      retry_max_seconds: 4.0,
      enable_response_cache: true,
      cache_max_entries: 1000,
      cache_semantic_key: true,
      enable_batch_requests: false,
      batch_size: 4,
      batch_format: 'json',
    },
  })

  const refreshStatus = () => api.get('/simulation/status').then((r) => setStatus(r.data))
  const refreshCompare = () => api.get('/results/compare').then((r) => setCompareData(r.data))

  useEffect(() => {
    refreshStatus()
    refreshCompare()
    api.get('/simulation/config').then((r) => {
      const run = r.data?.runtime || r.data?.run || {}
      const llm = r.data?.llm_request || {}
      setSettings((prev) => ({
        ...prev,
        start_date: run.start_date || prev.start_date,
        start_day: run.start_day ?? prev.start_day,
        end_day: run.end_day ?? prev.end_day,
        rewind_day: run.rewind_day ?? prev.rewind_day,
        request_interval_seconds: run.request_interval_seconds ?? prev.request_interval_seconds,
        rng_seed: run.rng_seed ?? prev.rng_seed,
        llm_request: {
          max_concurrency: llm.max_concurrency ?? prev.llm_request?.max_concurrency,
          max_retries: llm.max_retries ?? prev.llm_request?.max_retries,
          retry_base_seconds: llm.retry_base_seconds ?? prev.llm_request?.retry_base_seconds,
          retry_max_seconds: llm.retry_max_seconds ?? prev.llm_request?.retry_max_seconds,
          enable_response_cache: llm.enable_response_cache ?? prev.llm_request?.enable_response_cache,
          cache_max_entries: llm.cache_max_entries ?? prev.llm_request?.cache_max_entries,
          cache_semantic_key: llm.cache_semantic_key ?? prev.llm_request?.cache_semantic_key,
          enable_batch_requests: llm.enable_batch_requests ?? prev.llm_request?.enable_batch_requests,
          batch_size: llm.batch_size ?? prev.llm_request?.batch_size,
          batch_format: llm.batch_format ?? prev.llm_request?.batch_format,
          batch_format: llm.batch_format ?? prev.llm_request?.batch_format,
        },
      }))
    })
    const t = setInterval(() => {
      refreshStatus()
      if (tab !== 'dashboard') refreshCompare()
    }, 2000)
    return () => clearInterval(t)
  }, [tab])

  const runStart = () => api.post('/simulation/start', {
    start_date: settings.start_date || undefined,
    start_day: Number(settings.start_day),
    end_day: Number(settings.end_day),
    rewind_day: Number(settings.rewind_day),
    request_interval_seconds: Number(settings.request_interval_seconds),
    rng_seed: settings.rng_seed === '' ? undefined : Number(settings.rng_seed),
  }).then(refreshStatus)
  const runPause = () => api.post('/simulation/pause').then(refreshStatus)
  const runResume = () => api.post('/simulation/resume').then(refreshStatus)
  const runStop = () => api.post('/simulation/stop').then(refreshStatus)
  const runRollback = () => api.post('/simulation/rollback').then(() => {
    refreshStatus()
    refreshCompare()
  })
  const runSnapshot = () => api.post('/simulation/snapshot', null, { params: { tag: `manual_day_${status?.current_day ?? 0}` } })
  const saveSettings = () => api.post('/simulation/config', {
    start_date: settings.start_date || undefined,
    start_day: Number(settings.start_day),
    end_day: Number(settings.end_day),
    rewind_day: Number(settings.rewind_day),
    request_interval_seconds: Number(settings.request_interval_seconds),
    rng_seed: settings.rng_seed === '' ? undefined : Number(settings.rng_seed),
    llm_request: settings.llm_request,
  }).then(() => api.get('/simulation/config')).then((r) => {
    const run = r.data?.runtime || r.data?.run || {}
    const llm = r.data?.llm_request || {}
    setSettings((prev) => ({
      ...prev,
      start_date: run.start_date || prev.start_date,
      start_day: run.start_day ?? prev.start_day,
      end_day: run.end_day ?? prev.end_day,
      rewind_day: run.rewind_day ?? prev.rewind_day,
      request_interval_seconds: run.request_interval_seconds ?? prev.request_interval_seconds,
      rng_seed: run.rng_seed ?? prev.rng_seed,
      llm_request: {
        max_concurrency: llm.max_concurrency ?? prev.llm_request?.max_concurrency,
        max_retries: llm.max_retries ?? prev.llm_request?.max_retries,
        retry_base_seconds: llm.retry_base_seconds ?? prev.llm_request?.retry_base_seconds,
        retry_max_seconds: llm.retry_max_seconds ?? prev.llm_request?.retry_max_seconds,
        enable_response_cache: llm.enable_response_cache ?? prev.llm_request?.enable_response_cache,
        cache_max_entries: llm.cache_max_entries ?? prev.llm_request?.cache_max_entries,
        cache_semantic_key: llm.cache_semantic_key ?? prev.llm_request?.cache_semantic_key,
        enable_batch_requests: llm.enable_batch_requests ?? prev.llm_request?.enable_batch_requests,
        batch_size: llm.batch_size ?? prev.llm_request?.batch_size,
      },
    }))
  })
  const changeSpeed = (next) => {
    setSpeed(next)
    api.post('/simulation/speed', { speed: next }).then(refreshStatus)
  }

  // 按钮状态逻辑
  const isRunning = status?.status === 'running'
  const isPaused = status?.status === 'paused'
  const isStopped = status?.status === 'stopped' || status?.status === 'idle' || !status?.status
  const isDoneA = status?.status === 'done_a'
  const isDoneAll = status?.status === 'done'
  const isError = status?.status === 'error'
  const canStart = !isRunning && !isPaused
  const canPause = isRunning
  const canResume = isPaused
  const canStop = isRunning || isPaused
  const canRollback = isDoneA
  const canSnapshot = isRunning || isPaused || isDoneA

  const badgeClass = isRunning
    ? 'badge badge-running'
    : isDoneAll || isDoneA
      ? 'badge badge-done'
      : 'badge badge-idle'
  const badgeText = isRunning
    ? `Timeline ${status?.timeline || '-'} · 运行中`
    : isPaused
      ? '已暂停'
      : isDoneAll
        ? 'A/B 已完成'
        : isDoneA
          ? 'A 完成，待回溯'
          : isError
            ? '运行异常'
            : isStopped
              ? '未启动'
              : '未启动'

  return (
    <div>
      <div className="nav">
        <div className="nav-inner">
          <div className="nav-left">
            <div className="logo">
              <img className="logo-icon" src="/brand/had_we_known_icon.svg" alt="Had We Known Icon" />
            </div>
            <button type="button" className={`nav-tab ${tab === 'dashboard' ? 'active' : ''}`} onClick={() => setTab('dashboard')}>模拟看板</button>
            <button type="button" className={`nav-tab ${tab === 'compare' ? 'active' : ''}`} onClick={() => setTab('compare')}>时间线对比</button>
            <button type="button" className={`nav-tab ${tab === 'paradox' ? 'active' : ''}`} onClick={() => setTab('paradox')}>悖论案例</button>
            <button type="button" className={`nav-tab ${showReplay ? 'active' : ''}`} onClick={() => setShowReplay(true)}>⏪ 历史回放</button>
          </div>
          <div className="nav-right">
            <span className={badgeClass}>{badgeText}</span>
            <span className="badge">{connected ? 'WS 已连接' : 'WS 断开'}</span>
            <label className="speed-inline">
              速度
              <select value={speed} onChange={(e) => changeSpeed(e.target.value)} disabled={!isRunning && !isPaused}>
                <option value="normal">正常</option>
                <option value="fast">加速</option>
                <option value="max">最快</option>
              </select>
            </label>
            <button type="button" className="ctrl-btn warning" onClick={runPause} disabled={!canPause}>⏸ 暂停</button>
            <button type="button" className="ctrl-btn success" onClick={runResume} disabled={!canResume}>⏯ 恢复</button>
            <button type="button" className="ctrl-btn danger" onClick={runStop} disabled={!canStop}>⏹ 停止</button>
            <button type="button" className="ctrl-btn danger" onClick={runRollback} disabled={!canRollback}>⏪ 回溯</button>
            <button type="button" className="ctrl-btn" onClick={runSnapshot} disabled={!canSnapshot}>📸 快照</button>
            <button type="button" className="ctrl-btn primary" onClick={runStart} disabled={!canStart}>▶ 启动</button>
          </div>
        </div>
      </div>
      <div style={{ display: tab === 'dashboard' ? 'block' : 'none' }}>
        <SimulationDashboard
          dayData={dayData}
          connected={connected}
          status={status}
          settings={settings}
          onSettingsChange={(k, v) => setSettings((prev) => ({ ...prev, [k]: v }))}
          onSaveSettings={saveSettings}
        />
      </div>
      <div style={{ display: tab === 'compare' ? 'block' : 'none' }}>
        <CompareView active={tab === 'compare'} data={compareData} onRefresh={refreshCompare} />
      </div>
      <div style={{ display: tab === 'paradox' ? 'block' : 'none' }}>
        <ParadoxView data={compareData} />
      </div>
      {showReplay && <ReplayPanel onClose={() => setShowReplay(false)} />}
    </div>
  )
}
