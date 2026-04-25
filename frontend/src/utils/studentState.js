export function band(value, thresholds = [0.75, 0.45]) {
  if (value == null) return '--'
  if (value >= thresholds[0]) return '高'
  if (value >= thresholds[1]) return '中'
  return '低'
}

export function stressLabel(value) {
  if (!value) return '稳定'
  const map = { stabilizing: '稳定', avoidant: '逃避', volatile: '波动', overworking: '过劳', shutting_down: '封闭' }
  return map[value] || value
}
