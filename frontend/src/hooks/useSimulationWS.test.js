import { afterEach, describe, expect, it, vi } from 'vitest'

// WS hook 的纯解析逻辑测试（不依赖真实 WebSocket）
import { extractDayPayload, trimDayCache } from '../hooks/wsUtils'

describe('extractDayPayload', () => {
  it('parses valid JSON', () => {
    const payload = extractDayPayload('{"day": 1, "timeline": "A"}')
    expect(payload).toEqual({ day: 1, timeline: 'A' })
  })

  it('returns null for invalid JSON', () => {
    expect(extractDayPayload('not json')).toBeNull()
    expect(extractDayPayload('')).toBeNull()
    expect(extractDayPayload('{"day": ')).toBeNull()
  })
})

describe('trimDayCache', () => {
  it('keeps at most 60 days per timeline', () => {
    const cache = { A: {}, B: {} }
    for (let day = 0; day < 80; day++) {
      cache.A[day] = { day }
    }
    const trimmed = trimDayCache(cache, 'A', 79, { day: 79, timeline: 'A' })
    const days = Object.keys(trimmed.A).map(Number)
    expect(days.length).toBe(60)
    expect(Math.min(...days)).toBe(20)  // 最近 60 天: 20..79
    expect(Math.max(...days)).toBe(79)
    expect(trimmed.B).toEqual({})
  })

  it('keeps all when under limit', () => {
    const cache = { A: { 1: { day: 1 } }, B: {} }
    const trimmed = trimDayCache(cache, 'A', 2, { day: 2, timeline: 'A' })
    expect(Object.keys(trimmed.A)).toHaveLength(2)
  })
})
