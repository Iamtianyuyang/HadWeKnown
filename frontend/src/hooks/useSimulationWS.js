import { useEffect, useState } from 'react'

export function useSimulationWS() {
  const [dayData, setDayData] = useState(null)
  const [connected, setConnected] = useState(false)

  useEffect(() => {
    let ws = null
    let heartbeat = null
    let reconnectTimer = null
    let closedByUser = false

    const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const wsUrl = `${proto}://localhost:8000/ws/simulation`

    const connect = () => {
      ws = new WebSocket(wsUrl)
      ws.onopen = () => {
        setConnected(true)
        ws.send('hello')
        heartbeat = setInterval(() => {
          if (ws && ws.readyState === WebSocket.OPEN) ws.send('ping')
        }, 5000)
      }
      ws.onmessage = (e) => setDayData(JSON.parse(e.data))
      ws.onclose = () => {
        setConnected(false)
        if (heartbeat) clearInterval(heartbeat)
        if (!closedByUser) reconnectTimer = setTimeout(connect, 1000)
      }
      ws.onerror = () => setConnected(false)
    }

    connect()
    return () => {
      closedByUser = true
      if (heartbeat) clearInterval(heartbeat)
      if (reconnectTimer) clearTimeout(reconnectTimer)
      if (ws) ws.close()
    }
  }, [])

  return { dayData, connected }
}
