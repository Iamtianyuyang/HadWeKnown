import { useEffect, useState } from 'react'
import { CompareChart } from '../components/CompareChart'

export function CompareView({ active = false, data, onRefresh = () => {} }) {
  const safeData = data || { summary: {}, agents: [] }
  const [selected, setSelected] = useState('')

  useEffect(() => {
    if (!active) return
    const first = safeData?.agents?.[0]?.agent_id
    if (first && !selected) setSelected(first)
  }, [active, safeData, selected])

  const s = safeData.summary || {}
  const paradoxCount = Number(s.paradox_cases || 0)

  return (
    <div className="compare-page" style={{ display: 'block' }}>
      <div className="compare-summary">
        <div className="sum-card sum-better">
          <div className="sum-num">{s.better ?? 0}</div>
          <div className="sum-label">人带记忆后变好</div>
        </div>
        <div className="sum-card sum-worse">
          <div className="sum-num">{s.worse ?? 0}</div>
          <div className="sum-label">人带记忆后变差</div>
        </div>
        <div className="sum-card sum-same">
          <div className="sum-num">{s.equal ?? 0}</div>
          <div className="sum-label">人基本无变化（悖论 {paradoxCount}）</div>
        </div>
      </div>

      <div className="compare-table-wrap">
        <table className="ctable">
          <thead>
            <tr>
              <th>姓名</th>
              <th>分数变化</th>
              <th>平时变化</th>
              <th>考试变化</th>
              <th>档位变化</th>
              <th>说明</th>
            </tr>
          </thead>
          <tbody>
            {(safeData.agents || []).map((row) => {
              const delta = Number(row.score_delta || 0)
              const cls = delta > 0 ? 'delta-pos' : delta < 0 ? 'delta-neg' : 'delta-zero'
              return (
                <tr key={row.agent_id} className={row.paradox_case ? 'paradox-row' : ''}>
                  <td>{row.name}</td>
                  <td className={cls}>{delta >= 0 ? '+' : ''}{delta.toFixed(1)}</td>
                  <td>{Number(row.daily_score_delta || 0).toFixed(1)}</td>
                  <td>{row.exam_score_delta === null || row.exam_score_delta === undefined ? '--' : Number(row.exam_score_delta).toFixed(1)}</td>
                  <td>{row.university_tier_a} → {row.university_tier_b}</td>
                  <td>
                    {row.paradox_case ? <span className="paradox-badge">悖论</span> : row.improvement_label}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
        {(safeData.agents || []).length === 0 ? <div className="empty-tip">暂无对比数据，请先运行 A/B。</div> : null}
      </div>

      <div className="chart-area">
        <div className="row">
          <div className="chart-title">个人时间线对比</div>
          <div className="row">
            <select value={selected} onChange={(e) => setSelected(e.target.value)}>
              {(safeData.agents || []).map((a) => (
                <option key={a.agent_id} value={a.agent_id}>{a.name}</option>
              ))}
            </select>
            <button type="button" className="ctrl-btn" onClick={onRefresh}>刷新</button>
          </div>
        </div>
        {selected ? <CompareChart agentId={selected} /> : <div className="empty-tip">暂无可展示学生</div>}
      </div>
    </div>
  )
}
