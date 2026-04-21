import { useState } from 'react'
import { CompareView } from './CompareView'
import { ParadoxView } from './ParadoxView'
import { SimulationDashboard } from './SimulationDashboard'
import { useSimulationWS } from '../hooks/useSimulationWS'
import { api } from '../api/client'
import { useEffect } from 'react'

export function App() {
  const [tab, setTab] = useState('dashboard')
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
  })

  const refreshStatus = () => api.get('/simulation/status').then((r) => setStatus(r.data))
  const refreshCompare = () => api.get('/results/compare').then((r) => setCompareData(r.data))

  useEffect(() => {
    refreshStatus()
    refreshCompare()
    api.get('/simulation/config').then((r) => {
      const run = r.data?.runtime || r.data?.run || {}
      setSettings((prev) => ({
        ...prev,
        start_date: run.start_date || prev.start_date,
        start_day: run.start_day ?? prev.start_day,
        end_day: run.end_day ?? prev.end_day,
        rewind_day: run.rewind_day ?? prev.rewind_day,
        request_interval_seconds: run.request_interval_seconds ?? prev.request_interval_seconds,
        rng_seed: run.rng_seed ?? prev.rng_seed,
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
  }).then(() => api.get('/simulation/config')).then((r) => {
    const run = r.data?.runtime || r.data?.run || {}
    setSettings((prev) => ({
      ...prev,
      start_date: run.start_date || prev.start_date,
      start_day: run.start_day ?? prev.start_day,
      end_day: run.end_day ?? prev.end_day,
      rewind_day: run.rewind_day ?? prev.rewind_day,
      request_interval_seconds: run.request_interval_seconds ?? prev.request_interval_seconds,
      rng_seed: run.rng_seed ?? prev.rng_seed,
    }))
  })
  const changeSpeed = (next) => {
    setSpeed(next)
    api.post('/simulation/speed', { speed: next }).then(refreshStatus)
  }

  const badgeClass = status?.status === 'running'
    ? 'badge badge-running'
    : status?.status === 'done' || status?.status === 'done_a'
      ? 'badge badge-done'
      : 'badge badge-idle'
  const badgeText = status?.status === 'running'
    ? `Timeline ${status?.timeline || '-'} · 运行中`
    : status?.status === 'done'
      ? 'A/B 已完成'
      : status?.status === 'done_a'
      ? 'A 完成，待回溯'
      : status?.status === 'stopped'
        ? '已停止'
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
          </div>
          <div className="nav-right">
            <span className={badgeClass}>{badgeText}</span>
            <span className="badge">{connected ? 'WS 已连接' : 'WS 断开'}</span>
            <label className="speed-inline">
              速度
              <select value={speed} onChange={(e) => changeSpeed(e.target.value)}>
                <option value="normal">正常</option>
                <option value="fast">加速</option>
                <option value="max">最快</option>
              </select>
            </label>
            <button type="button" className="ctrl-btn warning" onClick={runPause}>⏸ 暂停</button>
            <button type="button" className="ctrl-btn success" onClick={runResume}>⏯ 恢复</button>
            <button type="button" className="ctrl-btn danger" onClick={runStop}>⏹ 停止</button>
            <button type="button" className="ctrl-btn danger" onClick={runRollback}>⏪ 回溯</button>
            <button type="button" className="ctrl-btn" onClick={runSnapshot}>📸 快照</button>
            <button type="button" className="ctrl-btn primary" onClick={runStart}>▶ 启动</button>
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
    </div>
  )
}
