export function MoodBar({ value, className = 'progress-wrap', fillClassName = 'mood', moodPct = null }) {
  const pct = moodPct === null ? Math.max(0, Math.min(1, value || 0)) * 100 : moodPct
  return (
    <div className={className} title={`mood ${value}`}>
      <div className={fillClassName} style={{ width: `${pct}%` }} />
    </div>
  )
}
