function fmt(value, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '--'
  return Number(value).toFixed(digits)
}

function summarizeTimeline(rows) {
  if (!rows || rows.length === 0) {
    return {
      days: 0,
      first: null,
      latest: null,
      delta: null,
      avg: null,
      best: null,
      worst: null,
      examCount: 0,
      examAvg: null,
    }
  }
  const scores = rows.map((r) => Number(r.score || 0))
  const exams = rows.map((r) => r.exam_score).filter((v) => v !== null && v !== undefined)
  const first = scores[0]
  const latest = scores[scores.length - 1]
  return {
    days: rows.length,
    first,
    latest,
    delta: latest - first,
    avg: scores.reduce((a, b) => a + b, 0) / scores.length,
    best: Math.max(...scores),
    worst: Math.min(...scores),
    examCount: exams.length,
    examAvg: exams.length ? exams.reduce((a, b) => a + Number(b), 0) / exams.length : null,
  }
}

function studyStatus(studyHours, anxiety) {
  const h = Number(studyHours || 0)
  const a = Number(anxiety || 0)
  if (h >= 9 && a <= 0.65) return '高强度且稳定'
  if (h >= 8) return '高强度备考'
  if (h >= 6) return '常规推进'
  if (h > 0) return '低负荷恢复'
  if (a >= 0.75) return '压力偏高，需调整'
  return '状态待观察'
}

export function StudentDetailPanel({
  open,
  agent,
  timelineRows,
  timelineName,
  simConfig,
  onClose,
}) {
  if (!open || !agent) return null

  const rows = timelineRows || []
  const stats = summarizeTimeline(rows)
  const today = rows.length ? rows[rows.length - 1] : null

  return (
    <div className="modal-mask" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="row" style={{ alignItems: 'flex-start' }}>
          <div>
            <h3 style={{ margin: 0 }}>{agent.name} 详细信息</h3>
            <div style={{ fontSize: 13, color: '#475467', marginTop: 6 }}>
              {agent.id} · {agent.archetype || '未定义画像'} · 时间线 {timelineName || '-'} · Day {agent.day}
            </div>
          </div>
          <div className="row" style={{ gap: 8 }}>
            <span className="badge">当前分 {fmt(agent.score, 1)}</span>
            <button type="button" className="ctrl-btn" onClick={onClose}>关闭</button>
          </div>
        </div>

        <div className="detail-grid" style={{ marginTop: 12 }}>
          <div className="detail-card">
            <div className="detail-title">成绩变化统计</div>
            <div>天数: {stats.days}</div>
            <div>首日分: {fmt(stats.first, 1)}</div>
            <div>最新分: {fmt(stats.latest, 1)}</div>
            <div>累计变化: {stats.delta === null ? '--' : `${stats.delta >= 0 ? '+' : ''}${fmt(stats.delta, 1)}`}</div>
            <div>平均日分: {fmt(stats.avg, 1)}</div>
            <div>最高/最低: {fmt(stats.best, 1)} / {fmt(stats.worst, 1)}</div>
            <div>考试次数: {stats.examCount}</div>
            <div>平均考试分: {fmt(stats.examAvg, 1)}</div>
          </div>

          <div className="detail-card">
            <div className="detail-title">当天学习与活动</div>
            <div>分数日变化: {agent.score_delta === null || agent.score_delta === undefined ? '--' : `${agent.score_delta >= 0 ? '+' : ''}${fmt(agent.score_delta, 2)}`}</div>
            <div>情绪: {fmt(agent.mood, 3)}</div>
            <div>焦虑: {fmt(agent.anxiety_level, 3)}</div>
            <div>睡眠: {fmt(agent.sleep_hours, 2)} h</div>
            <div>学习时长: {fmt(agent.study_hours, 2)} h</div>
            <div>学习状态: {studyStatus(agent.study_hours, agent.anxiety_level)}</div>
            <div>娱乐活动: {agent.entertainment_activity || today?.entertainment_activity || '未记录'}</div>
            <div>当日考试: {agent.exam_score === null || agent.exam_score === undefined ? '无' : fmt(agent.exam_score, 1)}</div>
          </div>
        </div>

        <div className="detail-card" style={{ marginTop: 12 }}>
          <div className="detail-title">当日决策</div>
          <div style={{ whiteSpace: 'pre-wrap' }}>{agent.last_decision || today?.decision || '暂无'}</div>
        </div>

        <div className="detail-card" style={{ marginTop: 12 }}>
          <div className="detail-title">未来记忆</div>
          <div style={{ whiteSpace: 'pre-wrap' }}>{agent.future_memory || today?.future_memory || '无记忆注入'}</div>
        </div>

        <div className="detail-card" style={{ marginTop: 12 }}>
          <div className="detail-title">当前模拟参数（只读）</div>
          <div>start_date: {simConfig?.runtime?.start_date || simConfig?.run?.start_date || '--'}</div>
          <div>start_day: {simConfig?.runtime?.start_day ?? simConfig?.run?.start_day ?? '--'}</div>
          <div>end_day: {simConfig?.runtime?.end_day ?? simConfig?.run?.end_day ?? '--'}</div>
          <div>rewind_day: {simConfig?.runtime?.rewind_day ?? simConfig?.run?.rewind_day ?? '--'}</div>
          <div>request_interval_seconds: {simConfig?.runtime?.request_interval_seconds ?? simConfig?.run?.request_interval_seconds ?? '--'}</div>
          <div>rng_seed: {simConfig?.runtime?.rng_seed ?? simConfig?.run?.rng_seed ?? '--'}</div>
          <div>llm.request_type: {simConfig?.llm_request?.request_type || '--'}</div>
          <div>llm.model: {simConfig?.llm_request?.model || '--'}</div>
        </div>
      </div>
    </div>
  )
}
