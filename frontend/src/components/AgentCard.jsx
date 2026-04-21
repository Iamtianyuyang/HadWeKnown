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
      className={`agent-card ${agent.future_memory ? 'has-memory' : ''}`}
      onClick={onClick}
      style={{
        textAlign: 'left',
        width: '100%',
        borderColor: selected ? '#1570ef' : undefined,
        boxShadow: selected ? '0 0 0 2px rgba(21,112,239,0.12)' : undefined,
      }}
    >
      <div className="ac-header">
        <span className="ac-name">{agent.name}</span>
        <span className={`tier t-${tier}`}>{tier}</span>
      </div>
      <div className="ac-score">{Number(agent.score).toFixed(0)}</div>
      <MoodBar value={agent.mood} className="mood-track" fillClassName="mood-fill" moodPct={moodPct} />
      <div className="ac-mood">{Number(agent.mood || 0).toFixed(2)}</div>
      <div className="ac-decision">{agent.last_decision || '暂无决策记录'}</div>
      {agent.future_memory ? <div className="memory-tag" title={memoryText}>{memoryStrength}</div> : null}
    </button>
  )
}
