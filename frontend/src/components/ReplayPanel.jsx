import { useState } from 'react'
import { useReplay } from '../hooks/useReplay'

export function ReplayPanel({ onClose }) {
  const {
    sessions,
    currentSession,
    currentTimeline,
    currentDay,
    totalDays,
    dayData,
    availableDays,
    isPlaying,
    playSpeed,
    loading,
    error,
    loadSessions,
    selectSession,
    switchTimeline,
    goToDay,
    prevDay,
    nextDay,
    togglePlay,
    setPlaySpeed,
    deleteSession,
  } = useReplay()

  const [showSessionList, setShowSessionList] = useState(true)

  const formatDate = (dateStr) => {
    if (!dateStr) return ''
    return new Date(dateStr).toLocaleString('zh-CN')
  }

  const sortedDaysA = [...(availableDays.A || [])].sort((a, b) => a - b)
  const sortedDaysB = [...(availableDays.B || [])].sort((a, b) => a - b)
  const currentSortedDays = currentTimeline === 'A' ? sortedDaysA : sortedDaysB
  const progress = totalDays > 0 ? Math.round((currentDay / (totalDays - 1)) * 100) : 0

  return (
    <div className="replay-overlay">
      <div className="replay-panel">
        <div className="replay-header">
          <h2 className="replay-title">⏪ 回放模式</h2>
          <button type="button" className="ctrl-btn" onClick={onClose}>关闭</button>
        </div>

        {error && <div className="error-message">{error}</div>}

        <div className="replay-content">
          {/* 会话列表 */}
          {showSessionList && (
            <div className="session-list">
              <div className="panel-header">
                <h3>历史会话</h3>
                <button type="button" className="ctrl-btn" onClick={loadSessions} disabled={loading}>刷新</button>
              </div>
              <div className="session-scroll">
                {sessions.length === 0 ? (
                  <div className="empty-tip">暂无历史会话</div>
                ) : (
                  sessions.map((session) => (
                    <div
                      key={session.id}
                      className={`session-item ${currentSession?.id === session.id ? 'active' : ''}`}
                      onClick={() => selectSession(session)}
                    >
                      <div className="session-name">{session.name}</div>
                      <div className="session-meta">
                        <span>{formatDate(session.created_at)}</span>
                        <span className="session-badge">
                          {session.has_timeline_a ? 'A' : ''}{session.has_timeline_b ? '/B' : ''}
                        </span>
                      </div>
                      <button
                        type="button"
                        className="btn-delete"
                        onClick={(e) => {
                          e.stopPropagation()
                          if (confirm('确定要删除这个会话吗？')) {
                            deleteSession(session.id)
                          }
                        }}
                      >
                        🗑️
                      </button>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}

          {/* 回放控制区 */}
          {currentSession && (
            <div className="replay-controls">
              <button
                type="button"
                className="ctrl-btn back-btn"
                onClick={() => setShowSessionList(true)}
              >
                ← 返回列表
              </button>

              {/* 会话信息 */}
              <div className="replay-session-info">
                <h3>{currentSession.name}</h3>
                <p className="session-desc">{currentSession.description || '暂无描述'}</p>
              </div>

              {/* Timeline 切换 */}
              <div className="timeline-switch">
                <button
                  type="button"
                  className={`timeline-btn ${currentTimeline === 'A' ? 'active' : ''}`}
                  onClick={() => switchTimeline('A')}
                  disabled={!currentSession.has_timeline_a}
                >
                  Timeline A
                </button>
                <button
                  type="button"
                  className={`timeline-btn ${currentTimeline === 'B' ? 'active' : ''}`}
                  onClick={() => switchTimeline('B')}
                  disabled={!currentSession.has_timeline_b}
                >
                  Timeline B
                </button>
              </div>

              {/* 进度条 */}
              <div className="replay-progress">
                <div className="progress-info">
                  <span>Day {currentDay}</span>
                  <span>{progress}%</span>
                </div>
                <div className="progress-track">
                  <div className="progress-fill" style={{ width: `${progress}%` }} />
                </div>
              </div>

              {/* 时间轴 */}
              <div className="timeline-scrubber">
                <input
                  type="range"
                  min={currentSortedDays[0] || 0}
                  max={currentSortedDays[currentSortedDays.length - 1] || 0}
                  value={currentDay}
                  onChange={(e) => goToDay(Number(e.target.value))}
                  disabled={currentSortedDays.length === 0}
                />
              </div>

              {/* 播放控制 */}
              <div className="playback-buttons">
                <button
                  type="button"
                  className="ctrl-btn"
                  onClick={prevDay}
                  disabled={currentDay <= (currentSortedDays[0] || 0)}
                >
                  ⏮️
                </button>
                <button
                  type="button"
                  className="ctrl-btn primary play-btn"
                  onClick={togglePlay}
                >
                  {isPlaying ? '⏸️' : '▶️'}
                </button>
                <button
                  type="button"
                  className="ctrl-btn"
                  onClick={nextDay}
                  disabled={currentDay >= (currentSortedDays[currentSortedDays.length - 1] || 0)}
                >
                  ⏭️
                </button>

                <select
                  className="speed-select"
                  value={playSpeed}
                  onChange={(e) => setPlaySpeed(Number(e.target.value))}
                >
                  <option value={0.5}>0.5x</option>
                  <option value={1}>1x</option>
                  <option value={2}>2x</option>
                  <option value={4}>4x</option>
                </select>
              </div>

              {/* 当天数据展示 */}
              {dayData && (
                <div className="replay-day-data">
                  <h4>Day {dayData.day} — {dayData.timeline}</h4>
                  <div className="agent-mini-grid">
                    {dayData.agents?.map((agent) => (
                      <div key={agent.id} className="agent-mini-card">
                        <div className="agent-mini-name">{agent.name}</div>
                        <div className="agent-mini-score">{agent.score?.toFixed(0)}</div>
                        <div className="agent-mini-mood">{agent.mood?.toFixed(2)}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
