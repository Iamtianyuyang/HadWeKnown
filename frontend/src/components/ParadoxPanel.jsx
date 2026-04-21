export function ParadoxPanel({ rows }) {
  const paradox = (rows || []).filter((r) => r.paradox_case || r.is_paradox)
  if (!paradox.length) return <div className="panel">暂无悖论样本</div>
  return (
    <div className="panel paradox">
      <h3>悖论案例</h3>
      {paradox.slice(0, 6).map((r) => (
        <div key={r.agent_id} style={{ marginBottom: 8 }}>
          <strong>{r.name}</strong> {`${(r.score_delta || 0) > 0 ? '+' : ''}${r.score_delta}`}
          <div style={{ fontSize: 13 }}>tier: {r.university_tier_a} → {r.university_tier_b}</div>
        </div>
      ))}
    </div>
  )
}
