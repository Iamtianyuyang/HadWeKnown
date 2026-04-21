import { MoodBar } from './MoodBar'

function scoreTier(score) {
  if (score >= 650) return 'S'
  if (score >= 600) return 'A'
  if (score >= 550) return 'B'
  if (score >= 480) return 'C'
  if (score >= 400) return 'D'
  return 'F'
}

export function AgentCard({ agent, onClick, selected = false }) {
  const tier = scoreTier(agent.score)
  const moodPct = Math.max(0, Math.min(100, Math.round(Number(agent.mood || 0) * 100)))
  const memoryText = String(agent.future_memory || '').trim()
  const memoryStrength = memoryText.length > 180 ? '强记忆' : memoryText.length > 90 ? '中记忆' : '弱记忆'

  return (
    <button
      type="button"
      className={`agent-card ${agent.future_memory ? 'has-memory' : ''} ${selected ? 'selected' : ''}`}
      onClick={onClick}
    >
      <div className="ac-header">
        <span className="ac-name">{agent.name}</span>
        <span className={`tier t-${tier}`}>{tier}</span>
      </div>
      <div className="ac-score">{Number(agent.score).toFixed(0)}</div>
      <MoodBar value={agent.mood} className="mood-track" fillClassName="mood-fill" moodPct={moodPct} />
      <div className="ac-mood">{Number(agent.mood || 0).toFixed(2)}</div>
      <div className="ac-decision">{agent.last_decision || '暂无决策记录'}</div>
      <div className="activity-tags">
        {agent.entertainment_activity && agent.entertainment_activity !== '学习复盘' && agent.entertainment_activity !== '未记录' ? (
          <span className="activity-tag" data-activity={agent.entertainment_activity} title={agent.entertainment_activity}>{agent.entertainment_activity}</span>
        ) : null}
        {agent.future_memory ? <div className="memory-tag" title={memoryText}>{memoryStrength}</div> : null}
      </div>
    </button>
  )
}
