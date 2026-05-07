import { useEffect, useState } from 'react'

import {
  Box,
  Button,
  Chip,
  IconButton,
  Paper,
  Slider,
  Tab,
  Tabs,
  Typography,
} from '@mui/material'
import DeleteIcon from '@mui/icons-material/Delete'
import PlayArrowIcon from '@mui/icons-material/PlayArrow'
import PauseIcon from '@mui/icons-material/Pause'
import SkipNextIcon from '@mui/icons-material/SkipNext'
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

import { agentsApi, resultsApi, simulationApi } from '../api/client'
import { useMode } from '../hooks/useMode'
import { formatScore, roundToHalf } from '../utils/format'
import { theme } from '../theme'
import { SoftStateGauge } from '../components/SoftStateGauge'
import { DecisionEffectPanel } from '../components/DecisionEffectPanel'

const t = theme.color


export function ReplayPage({ mode }) {
  const { isProfessional } = useMode()
  const [sessions, setSessions] = useState([])
  const [selectedSession, setSelectedSession] = useState(null)
  const [timeline, setTimeline] = useState('A')
  const [day, setDay] = useState(1)
  const [days, setDays] = useState([])
  const [dayData, setDayData] = useState(null)
  const [selectedAgentId, setSelectedAgentId] = useState(null)
  const [agentTab, setAgentTab] = useState(0)
  const [historyRows, setHistoryRows] = useState([])
  const [showScoreTrend, setShowScoreTrend] = useState(true)
  const [showMoodTrend, setShowMoodTrend] = useState(false)
  const [showAnxietyTrend, setShowAnxietyTrend] = useState(false)
  const [isPlaying, setIsPlaying] = useState(false)

  useEffect(() => {
    simulationApi.getSessions().then((r) => setSessions(r.data?.sessions || []))
  }, [])

  const deleteSession = (sessionId) => {
    simulationApi.deleteSession?.(sessionId).then(() => {
      setSessions((prev) => prev.filter((s) => s.id !== sessionId))
      if (selectedSession === sessionId) setSelectedSession(null)
    }).catch(() => {})
  }

  useEffect(() => {
    if (!selectedSession) return
    resultsApi.getReplayDays(timeline).then((r) => setDays(r.data?.days || []))
  }, [selectedSession, timeline])

  useEffect(() => {
    if (!selectedSession || !day) return
    if (selectedSession === 'current') {
      resultsApi.getReplayDay(timeline, day).then((r) => setDayData(r.data))
    } else {
      simulationApi.getSessionReplayDay(selectedSession, timeline, day).then((r) => setDayData(r.data))
    }
  }, [selectedSession, timeline, day])

  useEffect(() => {
    if (!selectedAgentId) {
      setHistoryRows([])
      return
    }
    agentsApi
      .history(selectedAgentId, { timeline: 'current', metrics: 'score,mood,anxiety_level,day', limit: 30 })
      .then((r) => setHistoryRows(Array.isArray(r.data) ? r.data : []))
      .catch(() => setHistoryRows([]))
  }, [selectedAgentId])

  // 自动播放
  useEffect(() => {
    if (!isPlaying) return
    const maxDay = Math.max(...days, 1)
    if (day >= maxDay) {
      setIsPlaying(false)
      return
    }
    const timer = setInterval(() => {
      setDay((prev) => {
        if (prev >= maxDay) {
          setIsPlaying(false)
          return prev
        }
        return prev + 1
      })
    }, 500)
    return () => clearInterval(timer)
  }, [isPlaying, day, days])

  const agents = dayData?.agents || []
  const selectedAgent = agents.find((a) => a.id === selectedAgentId)
  const trendData = historyRows.map((row, idx) => ({
    idx: row.day ?? idx + 1,
    score: roundToHalf(Number(row.score || 0)),
    mood: Number(row.mood || 0),
    anxiety: Number(row.anxiety_level || 0),
  }))

  const maxDay = Math.max(...days, 1)
  const summary = dayData?.day_summary || dayData?.summary

  return (
    <Box sx={{ display: 'flex', height: 'calc(100vh - 120px)' }}>
      {/* Left sidebar */}
      <Paper sx={{ width: 280, borderRadius: 0, borderRight: `1px solid ${t.border}`, overflowY: 'auto', p: 2 }}>
        <Typography variant="h6" sx={{ fontWeight: 700, mb: 2, color: t.text }}>回放会话</Typography>
        <Paper
          sx={{
            p: 1.5, mb: 1, borderRadius: 2, cursor: 'pointer',
            bgcolor: selectedSession === 'current' ? '#f0efec' : '#fff',
            border: selectedSession === 'current' ? `2px solid ${t.accent}` : `1px solid ${t.border}`,
            transition: 'all 0.2s ease',
            '&:hover': { borderColor: t.accent },
          }}
          onClick={() => setSelectedSession('current')}
        >
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <Typography variant="body2" sx={{ fontWeight: 600, color: t.text }}>当前运行</Typography>
            <Box sx={{ display: 'flex', gap: 0.5 }}>
              <Chip label="A" size="small" sx={{ fontSize: 10, height: 20, bgcolor: '#e3f2fd', color: '#1565c0' }} />
              <Chip label="B" size="small" sx={{ fontSize: 10, height: 20, bgcolor: '#fce4ec', color: '#c62828' }} />
            </Box>
          </Box>
        </Paper>
        {sessions.map((s) => (
          <Paper
            key={s.id}
            sx={{
              p: 1.5, mb: 1, borderRadius: 2, cursor: 'pointer',
              bgcolor: selectedSession === s.id ? '#f0efec' : '#fff',
              border: selectedSession === s.id ? `2px solid ${t.accent}` : `1px solid ${t.border}`,
              display: 'flex', alignItems: 'center', gap: 1,
              transition: 'all 0.2s ease',
              '&:hover': { borderColor: t.accent },
            }}
          >
            <Box sx={{ flex: 1 }} onClick={() => setSelectedSession(s.id)}>
              <Typography variant="body2" sx={{ fontWeight: 600, color: t.text }}>{s.name || s.id}</Typography>
              <Typography variant="caption" sx={{ color: t.textMuted }}>{s.created_at?.slice(0, 16)}</Typography>
              <Box sx={{ display: 'flex', gap: 0.5, mt: 0.5 }}>
                {s.has_timeline_a && <Chip label="A" size="small" sx={{ fontSize: 9, height: 18, bgcolor: '#e3f2fd', color: '#1565c0' }} />}
                {s.has_timeline_b && <Chip label="B" size="small" sx={{ fontSize: 9, height: 18, bgcolor: '#fce4ec', color: '#c62828' }} />}
              </Box>
            </Box>
            <IconButton size="small" onClick={(e) => { e.stopPropagation(); deleteSession(s.id) }}
              sx={{ color: t.textMuted, '&:hover': { color: t.danger } }}>
              <DeleteIcon fontSize="small" />
            </IconButton>
          </Paper>
        ))}
      </Paper>

      {/* Main */}
      <Box sx={{ flex: 1, p: 3, overflowY: 'auto' }}>
        {/* Timeline selector and controls */}
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2 }}>
          <Button
            variant={timeline === 'A' ? 'contained' : 'outlined'}
            size="small"
            onClick={() => setTimeline('A')}
            sx={{ bgcolor: timeline === 'A' ? '#6b7fd3' : undefined, '&:hover': { bgcolor: timeline === 'A' ? '#5a6ec2' : undefined } }}
          >
            Timeline A
          </Button>
          <Button
            variant={timeline === 'B' ? 'contained' : 'outlined'}
            size="small"
            onClick={() => setTimeline('B')}
            sx={{ bgcolor: timeline === 'B' ? '#d97757' : undefined, '&:hover': { bgcolor: timeline === 'B' ? '#c86a4a' : undefined } }}
          >
            Timeline B
          </Button>
          <Box sx={{ flex: 1 }} />
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <IconButton
              size="small"
              onClick={() => setIsPlaying(!isPlaying)}
              sx={{ bgcolor: isPlaying ? '#ffebee' : '#e8f5e9', '&:hover': { bgcolor: isPlaying ? '#ffcdd2' : '#c8e6c9' } }}
            >
              {isPlaying ? <PauseIcon fontSize="small" /> : <PlayArrowIcon fontSize="small" />}
            </IconButton>
            <IconButton
              size="small"
              onClick={() => { setDay(Math.min(day + 1, maxDay)); setIsPlaying(false) }}
              sx={{ bgcolor: '#f0efec', '&:hover': { bgcolor: '#e8e5e0' } }}
            >
              <SkipNextIcon fontSize="small" />
            </IconButton>
            <Chip label={`Day ${day} / ${maxDay}`} size="small" sx={{ bgcolor: '#f0efec', fontWeight: 600, borderRadius: 1 }} />
          </Box>
        </Box>

        <Slider
          value={day}
          min={Math.min(...days, 1)}
          max={maxDay}
          onChange={(_, v) => { setDay(v); setIsPlaying(false) }}
          sx={{ mb: 2, color: timeline === 'A' ? '#6b7fd3' : '#d97757' }}
        />

        {/* Day summary */}
        {summary && (
          <Paper sx={{ p: 2, borderRadius: 3, border: `1px solid ${t.border}`, mb: 2, bgcolor: '#fafaf8' }}>
            <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: 1.5, textAlign: 'center' }}>
              <Box>
                <Typography variant="caption" sx={{ color: t.textMuted }}>均分</Typography>
                <Typography sx={{ fontWeight: 700, color: t.accent, fontSize: 18 }}>{formatScore(summary.avg_score || summary.avg_daily_score)}</Typography>
              </Box>
              <Box>
                <Typography variant="caption" sx={{ color: t.textMuted }}>情绪</Typography>
                <Typography sx={{ fontWeight: 700, color: '#5b8a72', fontSize: 18 }}>{(summary.avg_mood || 0).toFixed(2)}</Typography>
              </Box>
              <Box>
                <Typography variant="caption" sx={{ color: t.textMuted }}>焦虑</Typography>
                <Typography sx={{ fontWeight: 700, color: '#6b7fd3', fontSize: 18 }}>{(summary.avg_anxiety || 0).toFixed(2)}</Typography>
              </Box>
              <Box>
                <Typography variant="caption" sx={{ color: t.textMuted }}>睡眠</Typography>
                <Typography sx={{ fontWeight: 700, color: '#b98538', fontSize: 18 }}>{(summary.avg_sleep_hours || 0).toFixed(1)}h</Typography>
              </Box>
              <Box>
                <Typography variant="caption" sx={{ color: t.textMuted }}>学习</Typography>
                <Typography sx={{ fontWeight: 700, color: '#1a1a1a', fontSize: 18 }}>{(summary.avg_study_hours || 0).toFixed(1)}h</Typography>
              </Box>
              <Box>
                <Typography variant="caption" sx={{ color: t.textMuted }}>异常</Typography>
                <Typography sx={{ fontWeight: 700, color: summary.anomaly_count > 0 ? '#c9554d' : '#5b8a72', fontSize: 18 }}>{summary.anomaly_count || 0}</Typography>
              </Box>
            </Box>
          </Paper>
        )}

        <Box sx={{ display: 'flex', gap: 2 }}>
          {/* Student list */}
          <Paper sx={{ width: 200, borderRadius: 3, border: `1px solid ${t.border}`, p: 2, overflowY: 'auto', maxHeight: 500 }}>
            <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1, color: t.text }}>学生列表</Typography>
            {agents.map((a) => (
              <Box
                key={a.id}
                onClick={() => setSelectedAgentId(a.id)}
                sx={{
                  p: 1, borderRadius: 1, cursor: 'pointer',
                  bgcolor: selectedAgentId === a.id ? '#f0efec' : 'transparent',
                  borderLeft: selectedAgentId === a.id ? `3px solid ${t.accent}` : '3px solid transparent',
                  '&:hover': { bgcolor: '#fafaf8' },
                  transition: 'all 0.15s ease',
                }}
              >
                <Typography variant="body2" sx={{ fontWeight: selectedAgentId === a.id ? 700 : 500, color: t.text }}>{a.name}</Typography>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <Typography variant="caption" sx={{ color: t.textMuted }}>{formatScore(a.score)}</Typography>
                  {a.score_delta > 0 && <Typography variant="caption" sx={{ color: '#5b8a72', fontSize: 10 }}>+{a.score_delta?.toFixed(1)}</Typography>}
                  {a.score_delta < 0 && <Typography variant="caption" sx={{ color: '#c9554d', fontSize: 10 }}>{a.score_delta?.toFixed(1)}</Typography>}
                </Box>
              </Box>
            ))}
          </Paper>

          {/* Agent detail */}
          <Paper sx={{ flex: 1, borderRadius: 3, border: `1px solid ${t.border}`, p: 2 }}>
            {selectedAgent ? (
              <Box>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2 }}>
                  <Box
                    sx={{
                      width: 48, height: 48, borderRadius: '50%', bgcolor: '#f0efec',
                      display: 'flex', alignItems: 'center', justifyContent: 'center',
                      fontWeight: 700, fontSize: 18, color: t.text,
                    }}
                  >
                    {selectedAgent.name?.charAt(0)}
                  </Box>
                  <Box>
                    <Typography variant="h6" sx={{ fontWeight: 700, color: t.text }}>{selectedAgent.name}</Typography>
                    <Typography variant="body2" sx={{ color: t.textMuted }}>{selectedAgent.archetype || ''}</Typography>
                  </Box>
                </Box>

                <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 2, mb: 2 }}>
                  <Box sx={{ p: 1.5, borderRadius: 2, bgcolor: '#fafaf8', textAlign: 'center' }}>
                    <Typography variant="caption" sx={{ color: t.textMuted }}>分数</Typography>
                    <Typography variant="h6" sx={{ fontWeight: 700, color: t.text }}>{formatScore(selectedAgent.score)}</Typography>
                  </Box>
                  <Box sx={{ p: 1.5, borderRadius: 2, bgcolor: '#fafaf8', textAlign: 'center' }}>
                    <Typography variant="caption" sx={{ color: t.textMuted }}>情绪</Typography>
                    <Typography variant="h6" sx={{ fontWeight: 700, color: selectedAgent.mood >= 0.6 ? '#5b8a72' : selectedAgent.mood >= 0.4 ? '#b98538' : '#c9554d' }}>{selectedAgent.mood?.toFixed(2)}</Typography>
                  </Box>
                  <Box sx={{ p: 1.5, borderRadius: 2, bgcolor: '#fafaf8', textAlign: 'center' }}>
                    <Typography variant="caption" sx={{ color: t.textMuted }}>焦虑</Typography>
                    <Typography variant="h6" sx={{ fontWeight: 700, color: selectedAgent.anxiety_level <= 0.4 ? '#5b8a72' : selectedAgent.anxiety_level <= 0.6 ? '#b98538' : '#c9554d' }}>{selectedAgent.anxiety_level?.toFixed(2) || '--'}</Typography>
                  </Box>
                </Box>

                {/* 软状态 */}
                <Paper sx={{ p: 1.5, borderRadius: 2, mb: 2, border: `1px solid ${t.border}`, bgcolor: '#fafaf8' }}>
                  <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>学生状态</Typography>
                  <Box sx={{ display: 'flex', justifyContent: 'space-around' }}>
                    <SoftStateGauge stateKey="motivation" value={selectedAgent?.motivation || 0} size={44} />
                    <SoftStateGauge stateKey="confidence" value={selectedAgent?.confidence || 0} size={44} />
                    <SoftStateGauge stateKey="strategy_clarity" value={selectedAgent?.strategy_clarity || 0} size={44} />
                    <SoftStateGauge stateKey="fatigue" value={selectedAgent?.fatigue || 0} size={44} />
                  </Box>
                </Paper>

                {/* 决策分析 */}
                <DecisionEffectPanel
                  decision={selectedAgent?.last_decision}
                  scoreDelta={selectedAgent?.score_delta}
                />

                {isProfessional && (
                  <Tabs value={agentTab} onChange={(_, v) => setAgentTab(v)} sx={{ mb: 2 }}>
                    <Tab label="趋势" />
                    <Tab label="学科" />
                    <Tab label="历史" />
                  </Tabs>
                )}

                {(!isProfessional || agentTab === 0) && (
                  <Box>
                    <Box sx={{ display: 'flex', gap: 1, mb: 2, flexWrap: 'wrap' }}>
                      <Chip label="成绩变化" size="small" onClick={() => setShowScoreTrend((v) => !v)} color={showScoreTrend ? 'primary' : 'default'} />
                      <Chip label="情绪变化" size="small" onClick={() => setShowMoodTrend((v) => !v)} color={showMoodTrend ? 'primary' : 'default'} />
                      <Chip label="焦虑变化" size="small" onClick={() => setShowAnxietyTrend((v) => !v)} color={showAnxietyTrend ? 'primary' : 'default'} />
                    </Box>
                    {showScoreTrend && (
                      <Paper sx={{ p: 1.5, borderRadius: 2, mb: 2, border: `1px solid ${t.border}` }}>
                        <Typography variant="subtitle2" sx={{ mb: 1 }}>成绩变化</Typography>
                        <Box sx={{ width: '100%', height: 150 }}>
                          <ResponsiveContainer>
                            <LineChart data={trendData}>
                              <XAxis dataKey="idx" tick={{ fontSize: 11 }} />
                              <YAxis tick={{ fontSize: 11 }} />
                              <Tooltip />
                              <Line type="monotone" dataKey="score" stroke="#d97757" dot={false} strokeWidth={2} />
                            </LineChart>
                          </ResponsiveContainer>
                        </Box>
                      </Paper>
                    )}
                    {showMoodTrend && (
                      <Paper sx={{ p: 1.5, borderRadius: 2, mb: 2, border: `1px solid ${t.border}` }}>
                        <Typography variant="subtitle2" sx={{ mb: 1 }}>情绪变化</Typography>
                        <Box sx={{ width: '100%', height: 150 }}>
                          <ResponsiveContainer>
                            <LineChart data={trendData}>
                              <XAxis dataKey="idx" tick={{ fontSize: 11 }} />
                              <YAxis domain={[0, 1]} tick={{ fontSize: 11 }} />
                              <Tooltip />
                              <Line type="monotone" dataKey="mood" stroke="#5b8a72" dot={false} strokeWidth={2} />
                            </LineChart>
                          </ResponsiveContainer>
                        </Box>
                      </Paper>
                    )}
                    {showAnxietyTrend && (
                      <Paper sx={{ p: 1.5, borderRadius: 2, mb: 2, border: `1px solid ${t.border}` }}>
                        <Typography variant="subtitle2" sx={{ mb: 1 }}>焦虑变化</Typography>
                        <Box sx={{ width: '100%', height: 150 }}>
                          <ResponsiveContainer>
                            <LineChart data={trendData}>
                              <XAxis dataKey="idx" tick={{ fontSize: 11 }} />
                              <YAxis domain={[0, 1]} tick={{ fontSize: 11 }} />
                              <Tooltip />
                              <Line type="monotone" dataKey="anxiety" stroke="#6b7fd3" dot={false} strokeWidth={2} />
                            </LineChart>
                          </ResponsiveContainer>
                        </Box>
                      </Paper>
                    )}
                    <Typography variant="body2" sx={{ color: t.text, mb: 1 }}>
                      <strong>决策:</strong> {selectedAgent.last_decision || '无'}
                    </Typography>
                    <Typography variant="body2" sx={{ color: t.text }}>
                      <strong>未来记忆:</strong> {selectedAgent.future_memory || '无'}
                    </Typography>
                    {selectedAgent?.recent_teacher_interactions?.length > 0 && (
                      <Box sx={{ mt: 2 }}>
                        <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>交互记录</Typography>
                        {selectedAgent.recent_teacher_interactions.map((interaction, i) => (
                          <Paper key={i} sx={{ p: 1, mb: 0.5, borderRadius: 1, bgcolor: '#fafaf8', border: `1px solid ${t.border}` }}>
                            <Typography variant="caption" sx={{ color: t.textMuted }}>{interaction.day || '-'}</Typography>
                            <Typography variant="body2">{interaction.message || interaction.content || ''}</Typography>
                          </Paper>
                        ))}
                      </Box>
                    )}
                  </Box>
                )}

                {isProfessional && agentTab === 1 && (
                  <Box>
                    {Object.entries(selectedAgent.subject_scores || {}).map(([sub, val]) => (
                      <Typography key={sub} variant="body2">
                        {sub}: {formatScore(roundToHalf(typeof val === 'object' ? val.score : val))}
                      </Typography>
                    ))}
                  </Box>
                )}
              </Box>
            ) : (
              <Box sx={{ textAlign: 'center', py: 6 }}>
                <Typography variant="body2" sx={{ color: t.textMuted }}>选择一名学生查看详情</Typography>
              </Box>
            )}
          </Paper>
        </Box>
      </Box>
    </Box>
  )
}
