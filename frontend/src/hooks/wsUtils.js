// WS 消息处理的纯逻辑（无 DOM 依赖，可单测）

export function extractDayPayload(raw) {
  try {
    return JSON.parse(raw)
  } catch {
    return null
  }
}

export function trimDayCache(prev, timeline, day, payload) {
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
}
