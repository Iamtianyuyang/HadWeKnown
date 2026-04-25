import { useCallback, useMemo, useState } from 'react'

export function useReplayCache(dayCache, status) {
  const [reviewDay, setReviewDay] = useState(null)

  const timeline = String(status?.timeline || 'A').toUpperCase()
  const liveDay = Number(status?.current_day || 0)

  const availableDays = useMemo(() => {
    const cached = Object.keys(dayCache?.[timeline] || {})
      .map(Number)
      .filter((d) => !Number.isNaN(d))
      .sort((a, b) => a - b)
    return cached
  }, [dayCache, timeline])

  const isLive = reviewDay === null || reviewDay >= liveDay

  const currentData = useMemo(() => {
    if (isLive || reviewDay === null) return null
    return dayCache?.[timeline]?.[reviewDay] || null
  }, [dayCache, timeline, reviewDay, isLive])

  const goLive = useCallback(() => setReviewDay(null), [])

  return {
    reviewDay,
    setReviewDay,
    isLive,
    currentData,
    availableDays,
    goLive,
    timeline,
    liveDay,
  }
}
