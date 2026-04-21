import { useState, useEffect, useCallback, useRef } from 'react'
import { api } from '../api/client'

export function useReplay() {
  const [sessions, setSessions] = useState([])
  const [currentSession, setCurrentSession] = useState(null)
  const [currentTimeline, setCurrentTimeline] = useState('A')
  const [currentDay, setCurrentDay] = useState(0)
  const [totalDays, setTotalDays] = useState(0)
  const [dayData, setDayData] = useState(null)
  const [availableDays, setAvailableDays] = useState([])
  const [isPlaying, setIsPlaying] = useState(false)
  const [playSpeed, setPlaySpeed] = useState(1)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const playTimerRef = useRef(null)

  // 加载会话列表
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

  // 选择会话
  const selectSession = useCallback(async (session) => {
    try {
      setLoading(true)
      setCurrentSession(session)
      setCurrentDay(0)
      setIsPlaying(false)

      // 加载该会话的可用天数
      const daysRes = await api.get(`/simulation/sessions/${session.id}/replay/A/days`)
      const daysA = daysRes.data.days || []

      const daysResB = await api.get(`/simulation/sessions/${session.id}/replay/B/days`)
      const daysB = daysResB.data.days || []

      setAvailableDays({ A: daysA, B: daysB })

      // 设置初始 timeline
      const timeline = daysA.length > 0 ? 'A' : (daysB.length > 0 ? 'B' : 'A')
      setCurrentTimeline(timeline)

      const days = timeline === 'A' ? daysA : daysB
      setTotalDays(days.length > 0 ? Math.max(...days) + 1 : 0)

      // 加载第一天数据
      if (days.length > 0) {
        const firstDay = Math.min(...days)
        await loadDay(session.id, timeline, firstDay)
      }

      setError(null)
    } catch (err) {
      setError(err.message || '加载会话失败')
    } finally {
      setLoading(false)
    }
  }, [])

  // 加载某一天的数据
  const loadDay = useCallback(async (sessionId, timeline, day) => {
    try {
      const res = await api.get(`/simulation/sessions/${sessionId}/replay/${timeline}/day/${day}`)
      setDayData(res.data)
      setCurrentDay(day)
      setError(null)
    } catch (err) {
      setError(err.message || '加载日期数据失败')
    }
  }, [])

  // 切换时间线
  const switchTimeline = useCallback(async (timeline) => {
    if (!currentSession) return
    setCurrentTimeline(timeline)
    const days = availableDays[timeline] || []
    setTotalDays(days.length > 0 ? Math.max(...days) + 1 : 0)

    if (days.length > 0) {
      const targetDay = currentDay <= Math.max(...days) ? currentDay : Math.min(...days)
      await loadDay(currentSession.id, timeline, targetDay)
    }
  }, [currentSession, availableDays, currentDay, loadDay])

  // 跳转到指定天数
  const goToDay = useCallback(async (day) => {
    if (!currentSession) return
    const days = availableDays[currentTimeline] || []
    if (!days.includes(day)) return
    await loadDay(currentSession.id, currentTimeline, day)
  }, [currentSession, currentTimeline, availableDays, loadDay])

  // 上一天
  const prevDay = useCallback(async () => {
    if (!currentSession) return
    const days = availableDays[currentTimeline] || []
    const sortedDays = [...days].sort((a, b) => a - b)
    const currentIdx = sortedDays.indexOf(currentDay)
    if (currentIdx > 0) {
      await loadDay(currentSession.id, currentTimeline, sortedDays[currentIdx - 1])
    }
  }, [currentSession, currentTimeline, currentDay, availableDays, loadDay])

  // 下一天
  const nextDay = useCallback(async () => {
    if (!currentSession) return
    const days = availableDays[currentTimeline] || []
    const sortedDays = [...days].sort((a, b) => a - b)
    const currentIdx = sortedDays.indexOf(currentDay)
    if (currentIdx < sortedDays.length - 1) {
      await loadDay(currentSession.id, currentTimeline, sortedDays[currentIdx + 1])
    } else {
      setIsPlaying(false)
    }
  }, [currentSession, currentTimeline, currentDay, availableDays, loadDay])

  // 播放/暂停
  const togglePlay = useCallback(() => {
    setIsPlaying(prev => !prev)
  }, [])

  // 自动播放
  useEffect(() => {
    if (isPlaying && currentSession) {
      const interval = Math.max(200, 1000 / playSpeed)
      playTimerRef.current = setInterval(() => {
        nextDay()
      }, interval)
    } else {
      if (playTimerRef.current) {
        clearInterval(playTimerRef.current)
      }
    }

    return () => {
      if (playTimerRef.current) {
        clearInterval(playTimerRef.current)
      }
    }
  }, [isPlaying, playSpeed, nextDay, currentSession])

  // 加载会话
  const loadSessionToCurrent = useCallback(async (sessionId) => {
    try {
      setLoading(true)
      await api.post(`/simulation/sessions/${sessionId}/load`)
      // 加载后刷新页面或重置状态
      setError(null)
      return { success: true }
    } catch (err) {
      setError(err.message || '加载会话失败')
      return { success: false }
    } finally {
      setLoading(false)
    }
  }, [])

  // 删除会话
  const deleteSession = useCallback(async (sessionId) => {
    try {
      setLoading(true)
      await api.delete(`/simulation/sessions/${sessionId}`)
      setSessions(prev => prev.filter(s => s.id !== sessionId))
      if (currentSession?.id === sessionId) {
        setCurrentSession(null)
        setDayData(null)
      }
      setError(null)
    } catch (err) {
      setError(err.message || '删除会话失败')
    } finally {
      setLoading(false)
    }
  }, [currentSession])

  // 保存当前到会话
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

  // 初始加载
  useEffect(() => {
    loadSessions()
  }, [loadSessions])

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
  }
}
