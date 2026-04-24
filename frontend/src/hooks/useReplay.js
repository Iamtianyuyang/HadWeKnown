import { useState, useEffect, useCallback, useRef } from 'react'
import { api } from '../api/client'

const PREFETCH_MAX_DAYS = 30

function normalizeAgent(agent, fallbackDay = 0) {
  if (agent?.today) {
    return {
      ...agent,
      id: String(agent.id || agent.today?.agent_id || ''),
      name: agent.name || agent.today?.name || '',
      today: {
        ...agent.today,
        agent_id: String(agent.today?.agent_id || agent.id || ''),
      },
      state_snapshot: agent.state_snapshot || {},
      history: Array.isArray(agent.history) ? agent.history : [],
    }
  }

  const today = {
    day: Number(agent?.day ?? fallbackDay),
    agent_id: String(agent?.id || ''),
    name: agent?.name || '',
    decision: agent?.last_decision || '',
    daily_score: Number(agent?.score || 0),
    score: Number(agent?.score || 0),
    score_delta: Number(agent?.score_delta || 0),
    mood: Number(agent?.mood || 0),
    anxiety_level: Number(agent?.anxiety_level || 0),
    sleep_hours: Number(agent?.sleep_hours || 0),
    study_hours: Number(agent?.study_hours || 0),
    entertainment_activity: agent?.entertainment_activity || '未记录',
    exam_score: agent?.exam_score ?? null,
    exam_difficulty: agent?.exam_difficulty ?? null,
    future_memory: agent?.future_memory || '',
    had_future_memory: Boolean(agent?.future_memory),
  }

  return {
    id: String(agent?.id || ''),
    name: agent?.name || '',
    archetype: agent?.archetype || '',
    profile: {},
    today,
    history: [],
    state_snapshot: {},
  }
}

function normalizeDayPayload(payload, timeline, day) {
  const rawAgents = payload?.agents
  const fallbackAgents = Array.isArray(rawAgents)
    ? rawAgents
    : (rawAgents && typeof rawAgents === 'object')
      ? Object.values(rawAgents)
      : []
  const normalizedAgents = fallbackAgents.map((a) => normalizeAgent(a, day))
  const normalizedDay = Number(payload?.day ?? day)

  return {
    ...payload,
    timeline: String(payload?.timeline || timeline || 'A').toUpperCase(),
    day: normalizedDay,
    date: payload?.date || null,
    event: payload?.event || payload?.live_update?.event || null,
    events: payload?.events || [],
    summary: payload?.summary || {},
    simulation_config: payload?.simulation_config || null,
    version: Number(payload?.version || 1),
    agents: normalizedAgents,
  }
}

export function useReplay() {
  const [sessions, setSessions] = useState([])
  const [currentSession, setCurrentSession] = useState(null)
  const [currentTimeline, setCurrentTimeline] = useState('A')
  const [currentDay, setCurrentDay] = useState(0)
  const [totalDays, setTotalDays] = useState(0)
  const [dayData, setDayData] = useState(null)
  const [availableDays, setAvailableDays] = useState({ A: [], B: [] })
  const [isPlaying, setIsPlaying] = useState(false)
  const [playSpeed, setPlaySpeed] = useState(1)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [dayCache, setDayCache] = useState({ A: {}, B: {} })
  const [prefetchState, setPrefetchState] = useState({ active: false, loaded: 0, total: 0, timeline: '' })

  const playTimerRef = useRef(null)
  const navLoadingRef = useRef(false)
  const inFlightDayReqRef = useRef(new Map())
  const cacheRef = useRef(dayCache)

  useEffect(() => {
    cacheRef.current = dayCache
  }, [dayCache])

  const setDayCacheEntry = useCallback((timeline, day, payload) => {
    setDayCache((prev) => ({
      ...prev,
      [timeline]: {
        ...(prev[timeline] || {}),
        [Number(day)]: payload,
      },
    }))
  }, [])

  const setDayCacheEntries = useCallback((timeline, entries) => {
    setDayCache((prev) => ({
      ...prev,
      [timeline]: {
        ...(prev[timeline] || {}),
        ...entries,
      },
    }))
  }, [])

  const loadSessions = useCallback(async () => {
    try {
      setLoading(true)
      const res = await api.get('/simulation/sessions')
      setSessions(res.data.sessions || [])
      setError(null)
    } catch (err) {
      setError(err.message || '加载会话失败')
    } finally {
      setLoading(false)
    }
  }, [])

  const fetchDay = useCallback(async (sessionId, timeline, day) => {
    const res = await api.get(`/simulation/sessions/${sessionId}/replay/${timeline}/day/${day}`)
    return normalizeDayPayload(res.data, timeline, day)
  }, [])

  const loadDay = useCallback(async (sessionId, timeline, day, options = {}) => {
    const safeDay = Number(day)
    const preferCache = options.preferCache !== false
    const cached = cacheRef.current?.[timeline]?.[safeDay]
    const reqKey = `${sessionId}:${timeline}:${safeDay}`

    if (preferCache && cached) {
      setDayData(cached)
      setCurrentDay(safeDay)
      return cached
    }

    try {
      let promise = inFlightDayReqRef.current.get(reqKey)
      if (!promise) {
        promise = fetchDay(sessionId, timeline, safeDay)
        inFlightDayReqRef.current.set(reqKey, promise)
      }
      const normalized = await promise
      setDayCacheEntry(timeline, safeDay, normalized)
      setDayData(normalized)
      setCurrentDay(safeDay)
      setError(null)
      return normalized
    } catch (err) {
      setError(err.message || '加载日期数据失败')
      return null
    } finally {
      inFlightDayReqRef.current.delete(reqKey)
    }
  }, [fetchDay, setDayCacheEntry])

  const prefetchTimelineDays = useCallback(async (sessionId, timeline, days, options = {}) => {
    const maxDays = Number(options.maxDays || PREFETCH_MAX_DAYS)
    const aroundDay = Number(options.aroundDay ?? -1)
    const sorted = [...(days || [])].map((d) => Number(d)).filter((d) => !Number.isNaN(d)).sort((a, b) => a - b)
    const ranked = aroundDay >= 0
      ? [...sorted].sort((a, b) => Math.abs(a - aroundDay) - Math.abs(b - aroundDay))
      : sorted
    const cappedDays = ranked.slice(0, Math.max(0, maxDays))

    const todoDays = cappedDays
      .map((d) => Number(d))
      .filter((d) => !Number.isNaN(d) && !cacheRef.current?.[timeline]?.[d])

    if (todoDays.length === 0) return

    const concurrency = 4
    let loaded = 0
    setPrefetchState({ active: true, loaded: 0, total: todoDays.length, timeline })

    for (let i = 0; i < todoDays.length; i += concurrency) {
      const chunk = todoDays.slice(i, i + concurrency)
      const rows = await Promise.all(chunk.map(async (day) => {
        try {
          const payload = await fetchDay(sessionId, timeline, day)
          return { day, payload }
        } catch {
          return null
        }
      }))
      const chunkEntries = {}
      rows.forEach((row) => {
        if (!row?.payload) return
        chunkEntries[Number(row.day)] = row.payload
      })
      if (Object.keys(chunkEntries).length > 0) {
        setDayCacheEntries(timeline, chunkEntries)
      }

      loaded += chunk.length
      setPrefetchState((prev) => ({ ...prev, loaded }))
    }

    setPrefetchState({ active: false, loaded: 0, total: 0, timeline: '' })
  }, [fetchDay, setDayCacheEntries])

  const selectSession = useCallback(async (session) => {
    try {
      setLoading(true)
      setCurrentSession(session)
      setCurrentDay(0)
      setIsPlaying(false)
      setDayData(null)
      setDayCache({ A: {}, B: {} })

      const [resA, resB] = await Promise.all([
        api.get(`/simulation/sessions/${session.id}/replay/A/days`),
        api.get(`/simulation/sessions/${session.id}/replay/B/days`),
      ])
      const daysA = resA.data.days || []
      const daysB = resB.data.days || []

      setAvailableDays({ A: daysA, B: daysB })

      const timeline = daysA.length > 0 ? 'A' : (daysB.length > 0 ? 'B' : 'A')
      setCurrentTimeline(timeline)

      const days = timeline === 'A' ? daysA : daysB
      setTotalDays(days.length)

      if (days.length > 0) {
        const firstDay = Math.min(...days)
        let loaded = await loadDay(session.id, timeline, firstDay, { preferCache: false })
        if (!loaded?.agents?.length) {
          for (const candidateDay of days) {
            if (Number(candidateDay) === Number(firstDay)) continue
            loaded = await loadDay(session.id, timeline, candidateDay, { preferCache: false })
            if (loaded?.agents?.length) break
          }
        }

        prefetchTimelineDays(session.id, timeline, days, {
          aroundDay: Number(loaded?.day ?? firstDay),
          maxDays: 12,
        })
      }

      setError(null)
    } catch (err) {
      setError(err.message || '加载会话失败')
    } finally {
      setLoading(false)
    }
  }, [loadDay, prefetchTimelineDays])

  const switchTimeline = useCallback(async (timeline) => {
    if (!currentSession) return
    const nextTimeline = String(timeline || '').toUpperCase()
    if (!['A', 'B'].includes(nextTimeline)) return

    setCurrentTimeline(nextTimeline)
    const days = availableDays[nextTimeline] || []
    setTotalDays(days.length)

    if (days.length === 0) {
      setDayData(null)
      setCurrentDay(0)
      return
    }

    const maxDay = Math.max(...days)
    const minDay = Math.min(...days)
    const targetDay = currentDay <= maxDay && days.includes(currentDay) ? currentDay : minDay

    await loadDay(currentSession.id, nextTimeline, targetDay)
    prefetchTimelineDays(currentSession.id, nextTimeline, days, { aroundDay: targetDay })
  }, [currentSession, availableDays, currentDay, loadDay, prefetchTimelineDays])

  const goToDay = useCallback(async (day) => {
    if (!currentSession) return
    if (navLoadingRef.current) return
    const safeDay = Number(day)
    const days = availableDays[currentTimeline] || []
    if (!days.includes(safeDay)) return
    navLoadingRef.current = true
    try {
      await loadDay(currentSession.id, currentTimeline, safeDay)
    } finally {
      navLoadingRef.current = false
    }
  }, [currentSession, currentTimeline, availableDays, loadDay])

  const prevDay = useCallback(async () => {
    if (!currentSession) return
    if (navLoadingRef.current) return
    const days = availableDays[currentTimeline] || []
    const sortedDays = [...days].sort((a, b) => a - b)
    const currentIdx = sortedDays.indexOf(currentDay)
    if (currentIdx > 0) {
      navLoadingRef.current = true
      try {
        await loadDay(currentSession.id, currentTimeline, sortedDays[currentIdx - 1])
      } finally {
        navLoadingRef.current = false
      }
    }
  }, [currentSession, currentTimeline, currentDay, availableDays, loadDay])

  const nextDay = useCallback(async () => {
    if (!currentSession) return
    if (navLoadingRef.current) return
    const days = availableDays[currentTimeline] || []
    const sortedDays = [...days].sort((a, b) => a - b)
    const currentIdx = sortedDays.indexOf(currentDay)
    if (currentIdx < sortedDays.length - 1) {
      navLoadingRef.current = true
      try {
        await loadDay(currentSession.id, currentTimeline, sortedDays[currentIdx + 1])
      } finally {
        navLoadingRef.current = false
      }
    } else {
      setIsPlaying(false)
    }
  }, [currentSession, currentTimeline, currentDay, availableDays, loadDay])

  const togglePlay = useCallback(() => {
    setIsPlaying((prev) => !prev)
  }, [])

  useEffect(() => {
    if (isPlaying && currentSession) {
      const interval = Math.max(200, 1000 / playSpeed)
      playTimerRef.current = setInterval(() => {
        nextDay()
      }, interval)
    } else if (playTimerRef.current) {
      clearInterval(playTimerRef.current)
    }

    return () => {
      if (playTimerRef.current) clearInterval(playTimerRef.current)
    }
  }, [isPlaying, playSpeed, nextDay, currentSession])

  const loadSessionToCurrent = useCallback(async (sessionId) => {
    try {
      setLoading(true)
      await api.post(`/simulation/sessions/${sessionId}/load`)
      setError(null)
      return { success: true }
    } catch (err) {
      setError(err.message || '加载会话失败')
      return { success: false }
    } finally {
      setLoading(false)
    }
  }, [])

  const deleteSession = useCallback(async (sessionId) => {
    try {
      setLoading(true)
      await api.delete(`/simulation/sessions/${sessionId}`)
      setSessions((prev) => prev.filter((s) => s.id !== sessionId))
      if (currentSession?.id === sessionId) {
        setCurrentSession(null)
        setDayData(null)
        setDayCache({ A: {}, B: {} })
      }
      setError(null)
    } catch (err) {
      setError(err.message || '删除会话失败')
    } finally {
      setLoading(false)
    }
  }, [currentSession])

  const saveCurrentSession = useCallback(async (name) => {
    try {
      setLoading(true)
      const res = await api.post('/simulation/sessions/save-current', { name })
      await loadSessions()
      setError(null)
      return res.data
    } catch (err) {
      setError(err.message || '保存会话失败')
      return null
    } finally {
      setLoading(false)
    }
  }, [loadSessions])

  const getAgentMemory = useCallback((agentId, timeline = currentTimeline) => {
    const t = String(timeline || 'A').toUpperCase()
    const dayMap = cacheRef.current?.[t] || {}
    return Object.values(dayMap)
      .sort((a, b) => Number(a.day || 0) - Number(b.day || 0))
      .map((payload) => {
        const agent = (payload.agents || []).find((a) => String(a.id) === String(agentId))
        if (!agent) return null
        return {
          day: payload.day,
          date: payload.date,
          event: payload.event,
          timeline: payload.timeline,
          today: agent.today || {},
          state_snapshot: agent.state_snapshot || {},
          history: agent.history || [],
        }
      })
      .filter(Boolean)
  }, [currentTimeline])

  useEffect(() => {
    loadSessions()
  }, [loadSessions])

  // 键盘快捷键控制回放
  useEffect(() => {
    if (!isPlaying || !currentSession) return

    const handleKeyDown = (e) => {
      if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return

      switch (e.key) {
        case ' ':
          e.preventDefault()
          setIsPlaying((prev) => !prev)
          break
        case 'ArrowLeft':
          e.preventDefault()
          if (e.shiftKey) {
            goToDay(availableDays[currentTimeline]?.[0] || 0)
          } else {
            prevDay()
          }
          break
        case 'ArrowRight':
          e.preventDefault()
          if (e.shiftKey) {
            const days = availableDays[currentTimeline] || []
            goToDay(days[days.length - 1] || 0)
          } else {
            nextDay()
          }
          break
        case '1':
        case '2':
        case '3':
        case '4':
          e.preventDefault()
          setPlaySpeed(Number(e.key))
          break
        default:
          break
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [isPlaying, currentSession, currentTimeline, availableDays, goToDay, prevDay, nextDay, setPlaySpeed])

  return {
    sessions,
    currentSession,
    currentTimeline,
    currentDay,
    totalDays,
    dayData,
    availableDays,
    isPlaying,
    playSpeed,
    loading,
    error,
    dayCache,
    prefetchState,

    loadSessions,
    selectSession,
    switchTimeline,
    goToDay,
    prevDay,
    nextDay,
    togglePlay,
    setPlaySpeed,
    loadSessionToCurrent,
    deleteSession,
    saveCurrentSession,
    getAgentMemory,
    prefetchTimelineDays,
  }
}
