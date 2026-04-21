function buildAnalysis(row) {
  const delta = Number(row.score_delta || 0)
  const mood = Number(row.mood_average_delta || 0)
  const decision = row.decision_change ? '关键决策发生改变' : '关键决策未显著改变'
  const trend = mood < 0 ? '情绪均值下降' : '情绪均值未下降'
  return `带记忆后分数变化 ${delta >= 0 ? '+' : ''}${delta.toFixed(1)}，${trend}，${decision}。这说明“知道结果”并不等于“更稳地执行改变”。`
}

export function ParadoxView({ data }) {
  const rows = data?.agents || []
  const paradoxRows = rows.filter((r) => r.paradox_case || r.is_paradox)

  return (
    <div className="paradox-page" style={{ display: 'block' }}>
      <div className="paradox-intro">
        带着未来记忆重来，仍可能变差。这些案例揭示：信息可以改变预期，但执行、情绪和环境仍会主导结果。
      </div>

      {paradoxRows.length === 0 ? (
        <div className="paradox-card">暂无悖论案例。完成 A/B 时间线后会自动出现。</div>
      ) : (
        paradoxRows.map((r) => (
          <div className="paradox-card" key={r.agent_id}>
            <div className="pc-header">
              <div className="pc-name">{r.name}</div>
              <div className="pc-delta">
                {r.university_tier_a} → {r.university_tier_b}（{Number(r.score_delta) >= 0 ? '+' : ''}{Number(r.score_delta).toFixed(1)}）
              </div>
            </div>
            <div className="pc-row">
              <div className="pc-cell">
                <div className="pc-cell-label">分数比较基准</div>
                <div className="pc-cell-val">{r.score_basis === 'exam_score' ? '考试分' : '平时分'}</div>
              </div>
              <div className="pc-cell">
                <div className="pc-cell-label">改善标签</div>
                <div className="pc-cell-val">{r.improvement_label || '无'}</div>
              </div>
            </div>
            <div className="pc-analysis">{buildAnalysis(r)}</div>
          </div>
        ))
      )}
    </div>
  )
}
