import { useEffect, useState } from 'react'

import {
  Box,
  Button,
  Chip,
  Paper,
  Slider,
  Tab,
  Tabs,
  Typography,
} from '@mui/material'
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

import { agentsApi, resultsApi, simulationApi } from '../api/client'
import { useMode } from '../hooks/useMode'
import { formatScore, roundToHalf } from '../utils/format'
import { TeacherEventFeed } from '../components/TeacherEventFeed'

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

  useEffect(() => {
    simulationApi.getSessions().then((r) => setSessions(r.data?.sessions || []))
  }, [])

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

  const agents = dayData?.agents || []
  const selectedAgent = agents.find((a) => a.id === selectedAgentId)
  const trendData = historyRows.map((row, idx) => ({
    idx: row.day ?? idx + 1,
    score: roundToHalf(Number(row.score || 0)),
    mood: Number(row.mood || 0),
    anxiety: Number(row.anxiety_level || 0),
  }))

  return (
    <Box sx={{ display: 'flex', height: 'calc(100vh - 120px)' }}>
      {/* Left sidebar */}
      <Paper sx={{ width: 280, borderRadius: 0, borderRight: '1px solid #e8e5e0', overflowY: 'auto', p: 2 }}>
        <Typography variant="h6" sx={{ fontWeight: 700, mb: 2 }}>回放会话</Typography>
        <Paper
          sx={{ p: 1.5, mb: 1, borderRadius: 2, cursor: 'pointer', bgcolor: selectedSession === 'current' ? '#f0efec' : '#fff', border: '1px solid #e8e5e0' }}
          onClick={() => setSelectedSession('current')}
        >
          <Typography variant="body2" sx={{ fontWeight: 600 }}>当前运行</Typography>
          <Box sx={{ display: 'flex', gap: 0.5, mt: 0.5 }}>
            <Chip label="A" size="small" sx={{ fontSize: 10 }} />
            <Chip label="B" size="small" sx={{ fontSize: 10 }} />
          </Box>
        </Paper>
        {sessions.map((s) => (
          <Paper
            key={s.id}
            sx={{ p: 1.5, mb: 1, borderRadius: 2, cursor: 'pointer', bgcolor: selectedSession === s.id ? '#f0efec' : '#fff', border: '1px solid #e8e5e0' }}
            onClick={() => setSelectedSession(s.id)}
          >
            <Typography variant="body2" sx={{ fontWeight: 600 }}>{s.name || s.id}</Typography>
            <Typography variant="caption" sx={{ color: '#6b645c' }}>{s.created_at}</Typography>
          </Paper>
        ))}
      </Paper>

      {/* Main */}
      <Box sx={{ flex: 1, p: 3, overflowY: 'auto' }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2 }}>
          <Button variant={timeline === 'A' ? 'contained' : 'outlined'} size="small" onClick={() => setTimeline('A')}>Timeline A</Button>
          <Button variant={timeline === 'B' ? 'contained' : 'outlined'} size="small" onClick={() => setTimeline('B')}>Timeline B</Button>
          <Box sx={{ flex: 1 }} />
          <Typography variant="body2" sx={{ color: '#6b645c' }}>Day {day} / {Math.max(...days, 1)}</Typography>
        </Box>

        <Slider
          value={day}
          min={Math.min(...days, 1)}
          max={Math.max(...days, 1)}
          onChange={(_, v) => setDay(v)}
          sx={{ mb: 2 }}
        />

        <Box sx={{ display: 'flex', gap: 2 }}>
          {/* Student list */}
          <Paper sx={{ width: 200, borderRadius: 3, border: '1px solid #e8e5e0', p: 2 }}>
            <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>学生列表</Typography>
            {agents.map((a) => (
              <Box
                key={a.id}
                onClick={() => setSelectedAgentId(a.id)}
                sx={{
                  p: 1,
                  borderRadius: 1,
                  cursor: 'pointer',
                  bgcolor: selectedAgentId === a.id ? '#f0efec' : 'transparent',
                  '&:hover': { bgcolor: '#fafaf8' },
                }}
              >
                <Typography variant="body2" sx={{ fontWeight: 600 }}>{a.name}</Typography>
                <Typography variant="caption" sx={{ color: '#6b645c' }}>{formatScore(a.score)}</Typography>
              </Box>
            ))}
          </Paper>

          {/* Agent detail */}
          <Paper sx={{ flex: 1, borderRadius: 3, border: '1px solid #e8e5e0', p: 2 }}>
            {selectedAgent ? (
              <Box>
                <Typography variant="h6" sx={{ fontWeight: 700, mb: 2 }}>{selectedAgent.name}</Typography>
                <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 2, mb: 2 }}>
                  <Box sx={{ p: 1.5, borderRadius: 2, bgcolor: '#fafaf8', textAlign: 'center' }}>
                    <Typography variant="caption" sx={{ color: '#6b645c' }}>分数</Typography>
                    <Typography variant="h6" sx={{ fontWeight: 700 }}>{formatScore(selectedAgent.score)}</Typography>
                  </Box>
                  <Box sx={{ p: 1.5, borderRadius: 2, bgcolor: '#fafaf8', textAlign: 'center' }}>
                    <Typography variant="caption" sx={{ color: '#6b645c' }}>情绪</Typography>
                    <Typography variant="h6" sx={{ fontWeight: 700 }}>{selectedAgent.mood?.toFixed(2)}</Typography>
                  </Box>
                  <Box sx={{ p: 1.5, borderRadius: 2, bgcolor: '#fafaf8', textAlign: 'center' }}>
                    <Typography variant="caption" sx={{ color: '#6b645c' }}>焦虑</Typography>
                    <Typography variant="h6" sx={{ fontWeight: 700 }}>{selectedAgent.anxiety_level?.toFixed(2) || '--'}</Typography>
                  </Box>
                </Box>

                {isProfessional && (
                  <Tabs value={agentTab} onChange={(_, v) => setAgentTab(v)} sx={{ mb: 2 }}>
                    <Tab label="概览" />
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
                      <Box sx={{ width: '100%', height: 150, mb: 2 }}>
                        <ResponsiveContainer>
                          <LineChart data={trendData}>
                            <XAxis dataKey="idx" tick={{ fontSize: 11 }} />
                            <YAxis tick={{ fontSize: 11 }} />
                            <Tooltip />
                            <Line type="monotone" dataKey="score" stroke="#d97757" dot={false} strokeWidth={2} />
                          </LineChart>
                        </ResponsiveContainer>
                      </Box>
                    )}
                    {showMoodTrend && (
                      <Box sx={{ width: '100%', height: 150, mb: 2 }}>
                        <ResponsiveContainer>
                          <LineChart data={trendData}>
                            <XAxis dataKey="idx" tick={{ fontSize: 11 }} />
                            <YAxis domain={[0, 1]} tick={{ fontSize: 11 }} />
                            <Tooltip />
                            <Line type="monotone" dataKey="mood" stroke="#5b8a72" dot={false} strokeWidth={2} />
                          </LineChart>
                        </ResponsiveContainer>
                      </Box>
                    )}
                    {showAnxietyTrend && (
                      <Box sx={{ width: '100%', height: 150, mb: 2 }}>
                        <ResponsiveContainer>
                          <LineChart data={trendData}>
                            <XAxis dataKey="idx" tick={{ fontSize: 11 }} />
                            <YAxis domain={[0, 1]} tick={{ fontSize: 11 }} />
                            <Tooltip />
                            <Line type="monotone" dataKey="anxiety" stroke="#6b7fd3" dot={false} strokeWidth={2} />
                          </LineChart>
                        </ResponsiveContainer>
                      </Box>
                    )}
                    <Typography variant="body2" sx={{ color: '#1a1a1a', mb: 1 }}>
                      <strong>决策:</strong> {selectedAgent.last_decision || '无'}
                    </Typography>
                    <Typography variant="body2" sx={{ color: '#1a1a1a' }}>
                      <strong>未来记忆:</strong> {selectedAgent.future_memory || '无'}
                    </Typography>
                    {selectedAgent?.recent_teacher_interactions?.length > 0 && (
                      <Box sx={{ mt: 2 }}>
                        <TeacherEventFeed events={selectedAgent.recent_teacher_interactions} />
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
              <Typography variant="body2" sx={{ color: '#6b645c' }}>选择一名学生查看详情</Typography>
            )}
          </Paper>
        </Box>
      </Box>
    </Box>
  )
}
