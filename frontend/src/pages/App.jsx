import { useEffect, useRef, useState } from 'react'

import { Alert, Box, Snackbar } from '@mui/material'

import { resultsApi, simulationApi } from '../api/client'
import { LogPanel } from '../components/LogPanel'
import { RunControlDialog } from '../components/RunControlDialog'
import { TopNavBar } from '../components/TopNavBar'
import { useMode } from '../hooks/useMode'
import { useSimulationWS } from '../hooks/useSimulationWS'
import { getMode, toggleMode as toggleThemeMode } from '../theme'
import { AnalyticsPage } from './AnalyticsPage'
import { StoryPage } from './StoryPage'

export function App() {
  const { mode, toggleMode } = useMode()
  const [page, setPage] = useState('story')
  const [apiError, setApiError] = useState(null)
  const [themeMode, setThemeMode] = useState(getMode())
  const [logPanelOpen, setLogPanelOpen] = useState(false)

  const handleToggleTheme = () => {
    toggleThemeMode()
    setThemeMode(getMode())
  }

  const { dayData, connected, status: wsStatus, daySummary, events, dayCache } = useSimulationWS()
  connectedRef.current = connected

  const [status, setStatus] = useState(null)
  const [compareData, setCompareData] = useState({ summary: {}, agents: [] })
  const [speed, setSpeed] = useState('normal')
  const [controlDrawerOpen, setControlDrawerOpen] = useState(false)
  const [autoRunB, setAutoRunB] = useState(true)
  const [settings, setSettings] = useState({
    start_date: '',
    start_day: 0,
    end_day: 10,
    rewind_day: 5,
    request_interval_seconds: 0,
    rng_seed: 42,
  })

  const connectedRef = useRef(false)
  const refreshStatus = () => simulationApi.getStatus().then((r) => setStatus(r.data))
  const refreshCompare = () => resultsApi.getCompare().then((r) => setCompareData(r.data))

  // 全局 API 错误提示（由 axios 拦截器派发）
  useEffect(() => {
    const onApiError = (e) => {
      setApiError(e.detail || '请求失败')
    }
    window.addEventListener('api-error', onApiError)
    return () => window.removeEventListener('api-error', onApiError)
  }, [])

  useEffect(() => {
    refreshStatus()
    refreshCompare()
    simulationApi.getConfig().then((r) => {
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
    // WS 已连接时轮询只兜底（不覆盖 WS 实时状态）
    const timer = setInterval(() => {
      if (!connectedRef.current) {
        refreshStatus()
      }
    }, 3000)
    return () => clearInterval(timer)
  }, [])

  // Auto-run Timeline B after A completes
  // （自动保存会话由后端负责：auto_run_/auto_complete_ 前缀并限量修剪，
  //   此前前端也保存 auto_ 前缀导致每次流程 2-3 个重复会话）
  const didAutoRollbackRef = useRef(false)
  useEffect(() => {
    if (status?.status === 'done_a' && autoRunB && !didAutoRollbackRef.current) {
      didAutoRollbackRef.current = true
      runRollback()
    }
    if (status?.status !== 'done_a') {
      didAutoRollbackRef.current = false
    }
  }, [status?.status, autoRunB])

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

  const runStepOnce = () => simulationApi.stepOnce().then(refreshStatus)
  const runLoadSession = (session) => {
    if (!session?.id) return
    simulationApi.loadSession(session.id)
      .then(() => {
        refreshStatus()
        refreshCompare()
      })
      .catch(() => {})
  }
  const runPause = () => simulationApi.pause().then(refreshStatus)
  const runResume = () => simulationApi.resume().then(refreshStatus)
  const runStop = () => simulationApi.stop().then(refreshStatus)
  const runRollback = () => simulationApi.rollback().then(() => {
    refreshStatus()
    refreshCompare()
  })
  const runSnapshot = () => simulationApi.snapshot(`manual_day_${status?.current_day ?? 0}`).catch(() => null)
  const runReset = () => simulationApi.reset().then(refreshStatus)
  const changeSpeed = (next) => {
    setSpeed(next)
    simulationApi.setSpeed(next).then(refreshStatus)
  }
  const saveSettings = () => simulationApi.saveConfig({
    start_date: settings.start_date || undefined,
    start_day: Number(settings.start_day),
    end_day: Number(settings.end_day),
    rewind_day: Number(settings.rewind_day),
    request_interval_seconds: Number(settings.request_interval_seconds),
    rng_seed: settings.rng_seed === '' ? undefined : Number(settings.rng_seed),
  }).then(() => refreshStatus())

  const currentView = page === 'analytics'
    ? <AnalyticsPage />
    : <StoryPage dayData={dayData} daySummary={daySummary} events={events} status={status} compareData={compareData} />

  return (
    <Box sx={{ bgcolor: 'var(--color-canvas, #fafaf8)', minHeight: '100vh' }}>
      <TopNavBar
        page={page}
        onChangePage={setPage}
        mode={mode}
        onToggleMode={toggleMode}
        status={status}
        connected={connected}
        onOpenDrawer={() => setControlDrawerOpen(true)}
        themeMode={themeMode}
        onToggleTheme={handleToggleTheme}
        onToggleLogs={() => setLogPanelOpen(!logPanelOpen)}
        logPanelOpen={logPanelOpen}
      />
      <RunControlDialog
        open={controlDrawerOpen}
        onClose={() => setControlDrawerOpen(false)}
        status={status}
        settings={settings}
        onSettingsChange={(key, value) => setSettings((prev) => ({ ...prev, [key]: value }))}
        onSaveSettings={saveSettings}
        onStart={runStart}
        onPause={runPause}
        onResume={runResume}
        onStepOnce={runStepOnce}
        onStop={runStop}
        onLoadSession={runLoadSession}
        onRollback={runRollback}
        onSnapshot={runSnapshot}
        onReset={runReset}
        speed={speed}
        onSpeedChange={changeSpeed}
        onSave={() => simulationApi.saveCurrentSession(`manual_${new Date().toISOString().slice(0, 16).replace('T', '_')}`)}
        llmStatus={status?.llm || {}}
        onOpenLogs={() => setLogPanelOpen(true)}
        autoRunB={autoRunB}
        onToggleAutoRunB={() => setAutoRunB((v) => !v)}
      />
      {currentView}
      <LogPanel open={logPanelOpen} onClose={() => setLogPanelOpen(false)} />
      <Snackbar
        open={Boolean(apiError)}
        autoHideDuration={4000}
        onClose={() => setApiError(null)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert severity="error" variant="filled" onClose={() => setApiError(null)}>
          {apiError}
        </Alert>
      </Snackbar>
    </Box>
  )
}
