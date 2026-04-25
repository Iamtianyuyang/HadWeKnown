import { useEffect, useRef, useState } from 'react'

import { Box } from '@mui/material'

import { resultsApi, simulationApi } from '../api/client'
import { FloatingReplayBar } from '../components/FloatingReplayBar'
import { RunControlDrawer } from '../components/RunControlDrawer'
import { TopNavBar } from '../components/TopNavBar'
import { useMode } from '../hooks/useMode'
import { useReplayCache } from '../hooks/useReplayCache'
import { useSimulationWS } from '../hooks/useSimulationWS'
import { OverviewPage } from './OverviewPage'
import { ReplayPage } from './ReplayPage'
import { TimelinePage } from './TimelinePage'

export function App() {
  const { mode, toggleMode } = useMode()
  const [page, setPage] = useState('overview')
  const { dayData, connected, status: wsStatus, daySummary, events, dayCache } = useSimulationWS()
  const replay = useReplayCache(dayCache, wsStatus)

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

  const refreshStatus = () => simulationApi.getStatus().then((r) => setStatus(r.data))
  const refreshCompare = () => resultsApi.getCompare().then((r) => setCompareData(r.data))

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
    const timer = setInterval(() => {
      refreshStatus()
      if (page !== 'overview') refreshCompare()
    }, 3000)
    return () => clearInterval(timer)
  }, [page])

  // Auto-save when simulation completes
  const didAutoSaveRef = useRef(false)
  useEffect(() => {
    if (status?.status === 'done' && !didAutoSaveRef.current) {
      didAutoSaveRef.current = true
      simulationApi.saveCurrentSession(`auto_${new Date().toISOString().slice(0, 16).replace('T', '_')}`)
        .then(() => console.log('auto-saved')).catch(() => {})
    }
    if (status?.status !== 'done') {
      didAutoSaveRef.current = false
    }
  }, [status?.status])

  // Auto-run Timeline B after A completes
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

  const runPause = () => simulationApi.pause().then(refreshStatus)
  const runResume = () => simulationApi.resume().then(refreshStatus)
  const runStop = () => simulationApi.stop().then(refreshStatus)
  const runRollback = () => simulationApi.rollback().then(() => {
    refreshStatus()
    refreshCompare()
  })
  const runSnapshot = () => simulationApi.snapshot(`manual_day_${status?.current_day ?? 0}`).catch(() => null)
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

  const currentView = page === 'overview'
    ? <OverviewPage dayData={dayData} daySummary={daySummary} events={events} status={status} compareData={compareData} onGoTimeline={() => setPage('timeline')} />
    : page === 'timeline'
      ? <TimelinePage compareData={compareData} onRefreshCompare={refreshCompare} />
      : <ReplayPage mode={mode} />

  return (
    <Box sx={{ bgcolor: '#fafaf8', minHeight: '100vh' }}>
      <TopNavBar
        page={page}
        onChangePage={setPage}
        mode={mode}
        onToggleMode={toggleMode}
        status={status}
        connected={connected}
        onOpenDrawer={() => setControlDrawerOpen(true)}
      />
      <RunControlDrawer
        open={controlDrawerOpen}
        onClose={() => setControlDrawerOpen(false)}
        status={status}
        settings={settings}
        onSettingsChange={(key, value) => setSettings((prev) => ({ ...prev, [key]: value }))}
        onSaveSettings={saveSettings}
        onStart={runStart}
        onPause={runPause}
        onResume={runResume}
        onStop={runStop}
        onRollback={runRollback}
        onSnapshot={runSnapshot}
        speed={speed}
        onSpeedChange={changeSpeed}
        onSave={() => simulationApi.saveCurrentSession(`manual_${new Date().toISOString().slice(0, 16).replace('T', '_')}`)}
        llmStatus={status?.llm || {}}
        onOpenLogs={() => {}}
        autoRunB={autoRunB}
        onToggleAutoRunB={() => setAutoRunB((v) => !v)}
      />
      <Box sx={{ pb: 8 }}>
        {currentView}
      </Box>
      <FloatingReplayBar
        status={status}
        replayCache={dayCache}
        onGoLive={replay.goLive}
        reviewDay={replay.reviewDay}
        setReviewDay={replay.setReviewDay}
        availableDays={replay.availableDays}
        isLive={replay.isLive}
      />
    </Box>
  )
}
