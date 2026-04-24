import { useEffect, useMemo, useState } from 'react'

import { resultsApi } from '../api/client'
import { useMode } from '../contexts/ModeContext'
import { CompareView } from './CompareView'
import { ParadoxView } from './ParadoxView'

export function TimelinePage({ compareData, onRefreshCompare }) {
  const { isProfessional } = useMode()
  const [sankey, setSankey] = useState({ flows: [], tier_counts: { A: {}, B: {} } })

  useEffect(() => {
    resultsApi.getSankey().then((response) => setSankey(response.data || { flows: [], tier_counts: { A: {}, B: {} } }))
  }, [compareData])

  const tierRows = useMemo(() => {
    const left = sankey?.tier_counts?.A || {}
    const right = sankey?.tier_counts?.B || {}
    const keys = Array.from(new Set([...Object.keys(left), ...Object.keys(right)]))
    return keys.map((tier) => ({
      tier,
      a: Number(left[tier] || 0),
      b: Number(right[tier] || 0),
      delta: Number(right[tier] || 0) - Number(left[tier] || 0),
    }))
  }, [sankey])

  return (
    <div>
      <div className="page" style={{ paddingBottom: 0 }}>
        <div className="panel">
          <div className="panel-title">升学档位流向（A → B）</div>
          {tierRows.length === 0 ? (
            <div className="stat-sub">暂无可用流向数据</div>
          ) : (
            <div style={{ display: 'grid', gap: 8 }}>
              {tierRows.map((row) => (
                <div key={row.tier} className="row" style={{ borderBottom: '1px solid #ece8e2', paddingBottom: 6 }}>
                  <span className="stat-sub">{row.tier} 档</span>
                  <span className="stat-sub">A: {row.a} → B: {row.b} ({row.delta >= 0 ? '+' : ''}{row.delta})</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
      <CompareView active data={compareData} onRefresh={onRefreshCompare} />
      {isProfessional ? <ParadoxView data={compareData} /> : null}
    </div>
  )
}
