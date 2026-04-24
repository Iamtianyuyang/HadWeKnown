import { useEffect, useMemo, useState } from 'react'

import { resultsApi, simulationApi } from '../api/client'
import { useMode } from '../contexts/ModeContext'
import { useSimulationWS } from '../hooks/useSimulationWS'
import { OverviewPage } from './OverviewPage'
import { ReplayView } from './ReplayView'
import { TimelinePage } from './TimelinePage'

export function App() {
  const { mode, toggleMode } = useMode()
  const [page, setPage] = useState('overview')
  const { dayData, connected, status: wsStatus, daySummary, events, dayCache } = useSimulationWS()
  const [status, setStatus] = useState(null)
  const [compareData, setCompareData] = useState({ summary: {}, agents: [] })
  const [replayDays, setReplayDays] = useState({ A: [], B: [] })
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

  const refreshStatus = () => simulationApi.getStatus().then((r) => setStatus(r.data))
  const refreshCompare = () => resultsApi.getCompare().then((r) => setCompareData(r.data))
  const refreshReplayDays = async () => {
    const [a, b] = await Promise.all([
      resultsApi.getReplayDays('A').catch(() => ({ data: { days: [] } })),
      resultsApi.getReplayDays('B').catch(() => ({ data: { days: [] } })),
    ])
    setReplayDays({ A: a.data?.days || [], B: b.data?.days || [] })
  }

  useEffect(() => {
    refreshStatus()
    refreshCompare()
    refreshReplayDays()
    simulationApi.getConfig().then((r) => {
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
        },
      }))
    })
    const timer = setInterval(() => {
      refreshStatus()
      if (page !== 'overview') refreshCompare()
      refreshReplayDays()
    }, 3000)
    return () => clearInterval(timer)
  }, [page])

  useEffect(() => {
    if (wsStatus) setStatus(wsStatus)
  }, [wsStatus])

  const runStart = () => simulationApi.start({
    start_date: settings.start_date || undefined,
    start_day: Number(settings.start_day),
    end_day: Number(settings.end_day),
    rewind_day: Number(settings.rewind_day),
    request_interval_seconds: Number(settings.request_interval_seconds),
    rng_seed: settings.rng_seed === '' ? undefined : Number(settings.rng_seed),
  }).then(refreshStatus)
  const runPause = () => simulationApi.pause().then(refreshStatus)
  const runResume = () => simulationApi.resume().then(refreshStatus)
  const runStop = () => simulationApi.stop().then(refreshStatus)
  const runRollback = () => simulationApi.rollback().then(() => {
    refreshStatus()
    refreshCompare()
    refreshReplayDays()
  })
  const runSnapshot = () => simulationApi.snapshot(`manual_day_${status?.current_day ?? 0}`).catch(() => null)
  const saveSettings = () => simulationApi.saveConfig({
    start_date: settings.start_date || undefined,
    start_day: Number(settings.start_day),
    end_day: Number(settings.end_day),
    rewind_day: Number(settings.rewind_day),
    request_interval_seconds: Number(settings.request_interval_seconds),
    rng_seed: settings.rng_seed === '' ? undefined : Number(settings.rng_seed),
    llm_request: settings.llm_request,
  }).then(() => simulationApi.getConfig()).then((r) => {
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
      },
    }))
  })
  const changeSpeed = (next) => {
    setSpeed(next)
    simulationApi.setSpeed(next).then(refreshStatus)
  }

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

  const activeTimeline = String(status?.timeline || dayData?.timeline || 'A').toUpperCase()
  const activeReplayDays = replayDays[activeTimeline] || []
  const replayTargetDay = useMemo(() => {
    if (!activeReplayDays.length) return null
    const liveDay = Number(dayData?.day ?? status?.current_day ?? 0)
    const valid = activeReplayDays.filter((day) => day <= liveDay)
    if (valid.length) return Math.max(...valid)
    return Math.min(...activeReplayDays)
  }, [activeReplayDays, dayData?.day, status?.current_day])
  const replayHint = replayTargetDay === null
    ? '当前还没有可回放天数，先运行 Timeline A。'
    : `已缓存 ${activeTimeline} 时间线至第 ${replayTargetDay} 天，可在回放工作台按天查看。`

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

  const currentView = page === 'overview'
    ? (
      <OverviewPage
        dayData={dayData}
        daySummary={daySummary}
        events={events}
        connected={connected}
        status={status}
        settings={settings}
        onSettingsChange={(key, value) => setSettings((prev) => ({ ...prev, [key]: value }))}
        onSaveSettings={saveSettings}
      />
    )
    : page === 'timeline'
      ? <TimelinePage compareData={compareData} onRefreshCompare={refreshCompare} />
      : <ReplayView replayHint={replayHint} dayCache={dayCache} />

  return (
    <div>
      <div className="nav">
        <div className="nav-inner">
          <div className="nav-left">
            <div className="logo">
              <img className="logo-icon" src="/brand/had_we_known_icon.svg" alt="Had We Known Icon" />
            </div>
            <button type="button" className={`nav-tab ${page === 'overview' ? 'active' : ''}`} onClick={() => setPage('overview')}>概览</button>
            <button type="button" className={`nav-tab ${page === 'timeline' ? 'active' : ''}`} onClick={() => setPage('timeline')}>时间线</button>
            <button type="button" className={`nav-tab ${page === 'replay' ? 'active' : ''}`} onClick={() => setPage('replay')}>回放</button>
          </div>
          <div className="nav-right">
            <button type="button" className="ctrl-btn" onClick={toggleMode}>
              {mode === 'professional' ? '专业模式' : '简化模式'}
            </button>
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
      {currentView}
      <div className="floating-replay-bar">
        <div>
          <div className="floating-replay-title">实时回看</div>
          <div className="floating-replay-sub">
            {replayTargetDay === null
              ? '暂无可回放天数'
              : `${activeTimeline} · Day ${replayTargetDay} 可回放`}
          </div>
        </div>
        <button
          type="button"
          className="ctrl-btn primary"
          disabled={replayTargetDay === null}
          onClick={() => setPage('replay')}
        >
          打开回放
        </button>
      </div>
    </div>
  )
}
