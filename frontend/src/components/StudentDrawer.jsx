import { useEffect, useMemo, useState } from 'react'

import {
  Box,
  Chip,
  Drawer,
  IconButton,
  Paper,
  SwipeableDrawer,
  Typography,
  useMediaQuery,
  useTheme,
} from '@mui/material'

import CloseIcon from '@mui/icons-material/Close'
import ChevronLeftIcon from '@mui/icons-material/ChevronLeft'
import ChevronRightIcon from '@mui/icons-material/ChevronRight'
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

import { agentsApi } from '../api/client'
import { useMode } from '../hooks/useMode'
import { formatMood, formatScore, getTierColor, getTierLabel, roundToHalf } from '../utils/format'
import { band, stressLabel } from '../utils/studentState'
import { TeacherEventFeed } from './TeacherEventFeed'
import { SubjectRadarChart } from './SubjectRadarChart'

export function StudentDrawer({
  open,
  agent,
  onClose,
  onPrev,
  onNext,
}) {
  const { isProfessional } = useMode()
  const theme = useTheme()
  const isMobile = useMediaQuery(theme.breakpoints.down('md'))
  const [historyRows, setHistoryRows] = useState([])
  const [showScoreTrend, setShowScoreTrend] = useState(true)
  const [showMoodTrend, setShowMoodTrend] = useState(false)
  const [showAnxietyTrend, setShowAnxietyTrend] = useState(false)
  const [showRadar, setShowRadar] = useState(true)

  useEffect(() => {
    if (!open || !agent?.id) {
      setHistoryRows([])
      return
    }
    agentsApi
      .history(agent.id, { timeline: 'current', metrics: 'score,mood,anxiety_level,day', limit: 30 })
      .then((r) => setHistoryRows(Array.isArray(r.data) ? r.data : []))
      .catch(() => setHistoryRows([]))
  }, [open, agent?.id])

  const tier = getTierLabel(agent?.score || 0)
  const tierColor = getTierColor(tier)

  const metrics = [
    { label: '分数', value: formatScore(agent?.score || 0) },
    {
      label: '情绪',
      value: formatMood(agent?.mood || 0),
      color: agent?.mood >= 0.6 ? '#5b8a72' : agent?.mood >= 0.4 ? '#b98538' : '#c9554d',
    },
    { label: '焦虑', value: formatMood(agent?.anxiety_level || 0) },
    { label: '睡眠', value: `${agent?.sleep_hours?.toFixed(1) || '--'}h` },
  ]

  const trendData = useMemo(() => {
    if (!historyRows.length) return []
    return historyRows.map((row, idx) => ({
      idx: row.day ?? idx + 1,
      score: roundToHalf(Number(row.score || 0)),
      mood: Number(row.mood || 0),
      anxiety: Number(row.anxiety_level || 0),
    }))
  }, [historyRows])

  const content = (
    <Box sx={{ width: isMobile ? '100%' : 440, p: 3, height: '100%', overflowY: 'auto' }}>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <Box
            sx={{
              width: 48,
              height: 48,
              borderRadius: '50%',
              bgcolor: '#f0efec',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontWeight: 700,
              fontSize: 16,
            }}
          >
            {agent?.name?.charAt(0)}
          </Box>
          <Box>
            <Typography variant="h6" sx={{ fontWeight: 700, color: '#1a1a1a' }}>
              {agent?.name}
            </Typography>
            <Typography variant="body2" sx={{ color: '#6b645c' }}>
              {agent?.archetype}
            </Typography>
          </Box>
        </Box>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
          <IconButton size="small" onClick={onPrev}><ChevronLeftIcon /></IconButton>
          <IconButton size="small" onClick={onNext}><ChevronRightIcon /></IconButton>
          <IconButton size="small" onClick={onClose}><CloseIcon /></IconButton>
        </Box>
      </Box>

      <Chip
        label={`${tier} 档`}
        sx={{
          alignSelf: 'flex-start',
          mb: 2,
          bgcolor: tierColor + '18',
          color: tierColor,
          fontWeight: 700,
        }}
      />

      <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1.5, mb: 2 }}>
        {metrics.map((m) => (
          <Paper key={m.label} sx={{ p: 1.5, borderRadius: 2, bgcolor: '#fafaf8', textAlign: 'center' }}>
            <Typography variant="caption" sx={{ color: '#6b645c' }}>{m.label}</Typography>
            <Typography variant="h6" sx={{ fontWeight: 700, color: m.color || '#1a1a1a' }}>{m.value}</Typography>
          </Paper>
        ))}
      </Box>

      <Paper sx={{ p: 1.5, borderRadius: 2, mb: 2, border: '1px solid #e8e5e0' }}>
        <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>学生状态</Typography>
        <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1 }}>
          <Box><Typography variant="caption">动机</Typography><Typography variant="body2">{band(agent?.motivation)}</Typography></Box>
          <Box><Typography variant="caption">信心</Typography><Typography variant="body2">{band(agent?.confidence)}</Typography></Box>
          <Box><Typography variant="caption">压力反应</Typography><Typography variant="body2">{stressLabel(agent?.stress_response)}</Typography></Box>
          <Box><Typography variant="caption">老师信任</Typography><Typography variant="body2">{band(agent?.teacher_trust)}</Typography></Box>
          <Box><Typography variant="caption">策略清晰度</Typography><Typography variant="body2">{band(agent?.strategy_clarity)}</Typography></Box>
          <Box><Typography variant="caption">疲惫</Typography><Typography variant="body2">{band(agent?.fatigue)}</Typography></Box>
          <Box><Typography variant="caption">纪律风险</Typography><Typography variant="body2">{band(agent?.discipline_risk)}</Typography></Box>
          <Box><Typography variant="caption">支持需求</Typography><Typography variant="body2">{band(agent?.support_need)}</Typography></Box>
        </Box>
      </Paper>

      <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, mb: 2 }}>
        <Chip label="成绩变化" size="small" onClick={() => setShowScoreTrend((v) => !v)} color={showScoreTrend ? 'primary' : 'default'} />
        <Chip label="情绪变化" size="small" onClick={() => setShowMoodTrend((v) => !v)} color={showMoodTrend ? 'primary' : 'default'} />
        <Chip label="焦虑变化" size="small" onClick={() => setShowAnxietyTrend((v) => !v)} color={showAnxietyTrend ? 'primary' : 'default'} />
        <Chip label="学科雷达" size="small" onClick={() => setShowRadar((v) => !v)} color={showRadar ? 'primary' : 'default'} />
      </Box>

      {showScoreTrend && (
        <Paper sx={{ p: 1.5, borderRadius: 2, mb: 2, border: '1px solid #e8e5e0' }}>
          <Typography variant="subtitle2" sx={{ mb: 1 }}>成绩变化</Typography>
          <Box sx={{ width: '100%', height: 160 }}>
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
        <Paper sx={{ p: 1.5, borderRadius: 2, mb: 2, border: '1px solid #e8e5e0' }}>
          <Typography variant="subtitle2" sx={{ mb: 1 }}>情绪变化</Typography>
          <Box sx={{ width: '100%', height: 160 }}>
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
        <Paper sx={{ p: 1.5, borderRadius: 2, mb: 2, border: '1px solid #e8e5e0' }}>
          <Typography variant="subtitle2" sx={{ mb: 1 }}>焦虑变化</Typography>
          <Box sx={{ width: '100%', height: 160 }}>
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

      <Paper sx={{ p: 1.5, borderRadius: 2, mb: 2, border: '1px solid #e8e5e0' }}>
        <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>学科成绩</Typography>
        <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 1 }}>
          {Object.entries(agent?.subject_scores || {}).map(([sub, val]) => {
            const score = typeof val === 'object' ? val.score : val
            const rounded = roundToHalf(score)
            const isWeak = (agent?.weak_subjects || []).includes(sub)
            return (
              <Box key={sub} sx={{ p: 1, borderRadius: 1, bgcolor: isWeak ? '#ffebee' : '#f5f5f5', textAlign: 'center' }}>
                <Typography variant="caption" sx={{ color: '#6b645c' }}>{sub}</Typography>
                <Typography variant="body2" sx={{ fontWeight: 700, color: isWeak ? '#c62828' : '#1a1a1a' }}>
                  {formatScore(rounded)}
                </Typography>
              </Box>
            )
          })}
        </Box>
      </Paper>

      {showRadar && (
        <Paper sx={{ p: 1.5, borderRadius: 2, mb: 2, border: '1px solid #e8e5e0' }}>
          <SubjectRadarChart
            baseScores={agent?.base_subject_scores || agent?.subject_scores}
            liveScores={agent?.subject_scores}
            examScores={agent?.future_exam_subject_scores || agent?.future_subject_scores || agent?.future_memory_subject_scores || {}}
          />
        </Paper>
      )}

      {agent?.recent_teacher_interactions?.length > 0 && (
        <Box sx={{ mb: 2 }}>
          <TeacherEventFeed events={agent.recent_teacher_interactions} />
        </Box>
      )}

      {(isProfessional || agent?.last_decision || agent?.future_memory) && (
        <Box>
          <Typography variant="body2" sx={{ color: '#1a1a1a', mb: 1 }}>
            <strong>决策:</strong> {agent?.last_decision || '无记录'}
          </Typography>
          <Typography variant="body2" sx={{ color: '#1a1a1a' }}>
            <strong>未来记忆:</strong> {agent?.future_memory || '无记录'}
          </Typography>
        </Box>
      )}
    </Box>
  )

  if (isMobile) {
    return (
      <SwipeableDrawer
        anchor="bottom"
        open={open}
        onClose={onClose}
        onOpen={() => {}}
        PaperProps={{ sx: { borderRadius: '16px 16px 0 0', maxHeight: '70vh' } }}
      >
        {content}
      </SwipeableDrawer>
    )
  }

  return (
    <Drawer anchor="right" open={open} onClose={onClose} PaperProps={{ sx: { borderRadius: 0 } }}>
      {content}
    </Drawer>
  )
}
