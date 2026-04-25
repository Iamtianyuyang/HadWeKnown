export function roundToHalf(n) {
  return Math.round(Number(n) * 2) / 2
}

export function formatScore(n) {
  const rounded = roundToHalf(n)
  return Number.isInteger(rounded) ? String(rounded) : rounded.toFixed(1)
}

export function formatMood(n) {
  return Number(n).toFixed(2)
}

export function formatHours(n) {
  return Number(n).toFixed(1)
}

export function formatDelta(n) {
  const rounded = roundToHalf(n)
  const sign = rounded > 0 ? '+' : ''
  return `${sign}${formatScore(rounded)}`
}

export function getTierLabel(score, maxScore = 750) {
  const pct = Number(score) / maxScore
  if (pct >= 0.85) return 'S'
  if (pct >= 0.70) return 'A'
  if (pct >= 0.60) return 'B'
  if (pct >= 0.50) return 'C'
  if (pct >= 0.35) return 'D'
  return 'F'
}

export function getTierColor(tier) {
  const map = {
    S: '#6b7fd3',
    A: '#5b8a72',
    B: '#b98538',
    C: '#d97757',
    D: '#c9554d',
    F: '#8b5a5a',
  }
  return map[tier] || map.C
}

export function getMoodColor(mood) {
  const m = Number(mood)
  if (m >= 0.6) return '#5b8a72'
  if (m >= 0.4) return '#b98538'
  return '#c9554d'
}
