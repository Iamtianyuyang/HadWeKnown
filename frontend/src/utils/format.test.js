import { describe, expect, it } from 'vitest'

import {
  extractNarrative,
  formatDelta,
  formatHours,
  formatMood,
  formatScore,
  getMoodColor,
  getTierColor,
  getTierLabel,
  roundToHalf,
} from '../utils/format'

describe('roundToHalf', () => {
  it('rounds to nearest 0.5', () => {
    expect(roundToHalf(1.2)).toBe(1)
    expect(roundToHalf(1.3)).toBe(1.5)
    expect(roundToHalf(2.7)).toBe(2.5)
    expect(roundToHalf(3.0)).toBe(3)
  })
})

describe('formatScore', () => {
  it('formats integer and half scores', () => {
    expect(formatScore(500)).toBe('500')
    expect(formatScore(500.5)).toBe('500.5')
    expect(formatScore(501.2)).toBe('501')
    expect(formatScore(501.8)).toBe('502')
  })
})

describe('formatMood / formatHours', () => {
  it('fixed decimals', () => {
    expect(formatMood(0.5)).toBe('0.50')
    expect(formatHours(6.55)).toBe('6.5')
  })
})

describe('formatDelta', () => {
  it('adds sign for positive', () => {
    expect(formatDelta(5)).toBe('+5')
    expect(formatDelta(-3.2)).toBe('-3')
    expect(formatDelta(0)).toBe('0')
  })
})

describe('getTierLabel', () => {
  it('maps score percentage to tier', () => {
    expect(getTierLabel(700, 750)).toBe('S')   // 93% >= 0.85
    expect(getTierLabel(550, 750)).toBe('A')   // 73% >= 0.70
    expect(getTierLabel(480, 750)).toBe('B')   // 64% >= 0.60
    expect(getTierLabel(420, 750)).toBe('C')   // 56% >= 0.50
    expect(getTierLabel(380, 750)).toBe('C')   // 50.7% >= 0.50
    expect(getTierLabel(300, 750)).toBe('D')   // 40% >= 0.35
    expect(getTierLabel(250, 750)).toBe('F')   // 33% < 0.35
  })
})

describe('extractNarrative', () => {
  it('extracts narrative from Decision JSON string', () => {
    const json = JSON.stringify({
      narrative: '我是陈明，复盘错题。',
      primary_action: { type: 'study', method: 'review_errors' },
    })
    expect(extractNarrative(json)).toBe('我是陈明，复盘错题。')
  })

  it('returns raw text for plain strings', () => {
    expect(extractNarrative('今天按计划学习')).toBe('今天按计划学习')
    expect(extractNarrative('')).toBe('')
    expect(extractNarrative(null)).toBe('')
  })

  it('handles object input and broken JSON', () => {
    expect(extractNarrative({ narrative: '对象叙事' })).toBe('对象叙事')
    expect(extractNarrative('{"broken": ')).toBe('{"broken":')
  })
})

describe('getTierColor / getMoodColor', () => {
  it('returns color from map', () => {
    expect(getTierColor('S')).toBe('#6b7fd3')
    expect(getTierColor('UNKNOWN')).toBe('#d97757') // fallback C 色
    expect(getMoodColor(0.8)).toBe('#5b8a72')
    expect(getMoodColor(0.5)).toBe('#b98538')
    expect(getMoodColor(0.2)).toBe('#c9554d')
  })
})
