import { useEffect, useState } from 'react'

import { simulationApi } from '../api/client'

export function useSimulationWS() {
  const [dayData, setDayData] = useState(null)
  const [connected, setConnected] = useState(false)
  const [status, setStatus] = useState(null)
  const [daySummary, setDaySummary] = useState(null)
  const [events, setEvents] = useState([])
  const [dayCache, setDayCache] = useState({ A: {}, B: {} })

  useEffect(() => {
    let ws = null
    let heartbeat = null
    let reconnectTimer = null
    let closedByUser = false

    const refreshSideData = async () => {
      try {
        const [statusRes, summaryRes, eventsRes] = await Promise.all([
          simulationApi.getStatus(),
          simulationApi.getDaySummary(),
          simulationApi.getEvents(),
        ])
        setStatus(statusRes.data)
        setDaySummary(summaryRes.data)
        setEvents(eventsRes.data?.events || [])
      } catch {
        // keep websocket resilient even if side fetches fail
      }
    }

    const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const wsHost = import.meta.env.VITE_API_HOST || `${window.location.hostname}:8000`
    const wsUrl = `${proto}://${wsHost}/ws/simulation`

    const connect = () => {
      ws = new WebSocket(wsUrl)
      ws.onopen = () => {
        setConnected(true)
        ws.send('hello')
        refreshSideData()
        heartbeat = setInterval(() => {
          if (ws && ws.readyState === WebSocket.OPEN) ws.send('ping')
        }, 5000)
      }
      ws.onmessage = (e) => {
        let payload
        try {
          payload = JSON.parse(e.data)
        } catch {
          return // 忽略非 JSON 帧（ping 响应/异常帧）
        }
        setDayData(payload)
        if (payload?.day_summary) setDaySummary(payload.day_summary)
        if (Array.isArray(payload?.events)) {
          setEvents((prev) => {
            const next = [...prev]
            payload.events.forEach((name) => {
              if (!name) return
              const exists = next.some((event) => event.day === payload.day && event.timeline === payload.timeline && event.name === name)
              if (!exists) {
                next.push({ day: payload.day, timeline: payload.timeline, name, type: 'event' })
              }
            })
            return next
          })
        }
        const timeline = String(payload?.timeline || 'A').toUpperCase()
        const day = Number(payload?.day)
        if (!Number.isNaN(day)) {
          setDayCache((prev) => {
            const next = {
              ...prev,
              [timeline]: {
                ...(prev[timeline] || {}),
                [day]: payload,
              },
            }
            // 每线仅保留最近 60 天，避免全量 payload 无限膨胀
            const days = Object.keys(next[timeline]).map(Number).sort((a, b) => b - a)
            if (days.length > 60) {
              const drop = new Set(days.slice(60))
              next[timeline] = Object.fromEntries(
                Object.entries(next[timeline]).filter(([k]) => !drop.has(Number(k)))
              )
            }
            return next
          })
        }
      }
      ws.onclose = () => {
        setConnected(false)
        if (heartbeat) clearInterval(heartbeat)
        if (!closedByUser) reconnectTimer = setTimeout(connect, 1000)
      }
      ws.onerror = () => setConnected(false)
    }

    connect()
    refreshSideData()
    return () => {
      closedByUser = true
      if (heartbeat) clearInterval(heartbeat)
      if (reconnectTimer) clearTimeout(reconnectTimer)
      if (ws) ws.close()
    }
  }, [])

  return { dayData, connected, status, daySummary, events, dayCache }
}
