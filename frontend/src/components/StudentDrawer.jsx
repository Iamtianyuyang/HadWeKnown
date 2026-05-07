import { useEffect, useMemo, useState } from 'react'

import {
  Box,
  Button,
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

import { formatMood, formatScore, getTierColor, getTierLabel, roundToHalf } from '../utils/format'
import { band, stressLabel } from '../utils/studentState'
import { ComparisonDialog } from './ComparisonDialog'
import { DecisionEffectPanel } from './DecisionEffectPanel'
import { SoftStateBar } from './SoftStateGauge'
import { SubjectRadarChart } from './SubjectRadarChart'

export function StudentDrawer({
  open,
  agent,
  onClose,
  onPrev,
  onNext,
  dayData,
}) {
  const theme = useTheme()
  const isMobile = useMediaQuery(theme.breakpoints.down('md'))
  const [historyA, setHistoryA] = useState([])
  const [historyB, setHistoryB] = useState([])
  const [dialogOpen, setDialogOpen] = useState(false)
  const [showScoreTrend, setShowScoreTrend] = useState(true)
  const [showMoodTrend, setShowMoodTrend] = useState(false)
  const [showAnxietyTrend, setShowAnxietyTrend] = useState(false)
  const [showRadar, setShowRadar] = useState(true)

  useEffect(() => {
    if (!open || !agent?.id) {
      setHistoryA([])
      setHistoryB([])
      return
    }
    const metrics = 'score,mood,anxiety_level,subject_scores,day'
    agentsApi.history(agent.id, { timeline: 'A', metrics, limit: 30 }).then((r) =>
      setHistoryA(Array.isArray(r.data) ? r.data : [])
    ).catch(() => setHistoryA([]))
    agentsApi.history(agent.id, { timeline: 'B', metrics, limit: 30 }).then((r) =>
      setHistoryB(Array.isArray(r.data) ? r.data : [])
    ).catch(() => setHistoryB([]))
  }, [open, agent?.id])

  // Live sync: refresh the active timeline side when dayData changes
  useEffect(() => {
    if (!open || !agent?.id || !dayData?.timeline) return
    const tl = String(dayData.timeline).toUpperCase()
    if (tl !== 'A' && tl !== 'B') return
    const metrics = 'score,mood,anxiety_level,subject_scores,day'
    agentsApi.history(agent.id, { timeline: tl, metrics, limit: 30 }).then((r) => {
      const data = Array.isArray(r.data) ? r.data : []
      if (tl === 'A') setHistoryA(data)
      else setHistoryB(data)
    }).catch(() => {})
  }, [open, agent?.id, dayData?.day, dayData?.timeline])

  const lastA = historyA.length > 0 ? historyA[historyA.length - 1] : null
  const lastB = historyB.length > 0 ? historyB[historyB.length - 1] : null
  const delta = lastA && lastB ? (lastB.score || 0) - (lastA.score || 0) : null

  const renderSubjectScores = (scores) => {
    if (!scores) return null
    return Object.entries(scores).slice(0, 6).map(([sub, val]) => (
      <Typography key={sub} variant="caption" sx={{ fontSize: 10, color: '#6b645c' }}>
        {sub}: <strong>{formatScore(typeof val === 'object' ? val.score : val)}</strong>
      </Typography>
    ))
  }

  const dualTrendData = useMemo(() => {
    const maxLen = Math.max(historyA.length, historyB.length)
    return Array.from({ length: maxLen }, (_, i) => ({
      day: i + 1,
      scoreA: roundToHalf(Number(historyA[i]?.score || 0)),
      moodA: Number(historyA[i]?.mood || 0),
      anxietyA: Number(historyA[i]?.anxiety_level || 0),
      scoreB: roundToHalf(Number(historyB[i]?.score || 0)),
      moodB: Number(historyB[i]?.mood || 0),
      anxietyB: Number(historyB[i]?.anxiety_level || 0),
    }))
  }, [historyA, historyB])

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
    { label: '学习时长', value: `${agent?.study_hours?.toFixed(1) || '--'}h` },
    { label: '考试成绩', value: agent?.exam_score != null ? formatScore(agent.exam_score) : '无' },
  ]

  const content = (
    <Box sx={{ width: isMobile ? '100%' : 440, p: 3, height: '100%', overflowY: 'auto', pb: 10 }}>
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

      <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 1.5, mb: 2 }}>
        {metrics.map((m) => (
          <Paper key={m.label} sx={{ p: 1.5, borderRadius: 2, bgcolor: '#fafaf8', textAlign: 'center' }}>
            <Typography variant="caption" sx={{ color: '#6b645c' }}>{m.label}</Typography>
            <Typography variant="h6" sx={{ fontWeight: 700, color: m.color || '#1a1a1a' }}>{m.value}</Typography>
          </Paper>
        ))}
      </Box>

      {/* A/B Final Comparison */}
      <Paper sx={{ p: 1.5, borderRadius: 2, mb: 2, border: '1px solid #e8e5e0' }}>
        <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>A/B 最终对比</Typography>
        <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1.5 }}>
          <Box sx={{ p: 1.5, borderRadius: 2, borderLeft: '3px solid #6b7fd3', bgcolor: '#fafaf8' }}>
            <Typography variant="caption" sx={{ fontWeight: 600, color: '#6b7fd3' }}>Timeline A</Typography>
            <Typography variant="body2" sx={{ mt: 0.5 }}>总分: <strong>{formatScore(lastA?.score || 0)}</strong></Typography>
            <Typography variant="caption" sx={{ color: '#6b645c' }}>
              情绪 {formatMood(lastA?.mood || 0)} | 焦虑 {formatMood(lastA?.anxiety_level || 0)}
            </Typography>
            <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 0.5, mt: 0.5 }}>
              {renderSubjectScores(lastA?.subject_scores)}
            </Box>
          </Box>
          <Box sx={{ p: 1.5, borderRadius: 2, borderLeft: '3px solid #d97757', bgcolor: '#fafaf8' }}>
            <Typography variant="caption" sx={{ fontWeight: 600, color: '#d97757' }}>Timeline B</Typography>
            <Typography variant="body2" sx={{ mt: 0.5 }}>
              总分: <strong>{formatScore(lastB?.score || 0)}</strong>
              {delta != null && (
                <Typography component="span" variant="caption" sx={{ color: delta >= 0 ? '#5b8a72' : '#c9554d', fontWeight: 600, ml: 0.5 }}>
                  {delta >= 0 ? '+' : ''}{formatScore(delta)}
                </Typography>
              )}
            </Typography>
            <Typography variant="caption" sx={{ color: '#6b645c' }}>
              情绪 {formatMood(lastB?.mood || 0)} | 焦虑 {formatMood(lastB?.anxiety_level || 0)}
            </Typography>
            <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 0.5, mt: 0.5 }}>
              {renderSubjectScores(lastB?.subject_scores)}
            </Box>
          </Box>
        </Box>
      </Paper>

      {/* Today's Decision & Memory */}
      {(agent?.last_decision || agent?.future_memory) && (
        <Paper sx={{ p: 1.5, borderRadius: 2, mb: 2, border: '1px solid #e8e5e0', bgcolor: '#fafaf8' }}>
          <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1.5 }}>今日决策与记忆</Typography>
          {agent?.last_decision && (
            <Box sx={{ mb: agent?.future_memory ? 1.5 : 0 }}>
              <Typography variant="caption" sx={{ color: '#d97757', fontWeight: 600, display: 'flex', alignItems: 'center', gap: 0.5, mb: 0.3 }}>
                <Box component="span" sx={{ width: 6, height: 6, borderRadius: '50%', bgcolor: '#d97757', display: 'inline-block' }} />
                决策
              </Typography>
              <Paper sx={{ p: 1.5, borderRadius: 2, bgcolor: '#fff', border: '1px solid #f0efec' }}>
                <Typography variant="body2" sx={{ color: '#1a1a1a', lineHeight: 1.5 }}>{agent.last_decision}</Typography>
              </Paper>
            </Box>
          )}
          {agent?.future_memory && (
            <Box>
              <Typography variant="caption" sx={{ color: '#6b7fd3', fontWeight: 600, display: 'flex', alignItems: 'center', gap: 0.5, mb: 0.3 }}>
                <Box component="span" sx={{ width: 6, height: 6, borderRadius: '50%', bgcolor: '#6b7fd3', display: 'inline-block' }} />
                未来记忆
              </Typography>
              <Paper sx={{ p: 1.5, borderRadius: 2, bgcolor: '#fff', border: '1px solid #f0efec' }}>
                <Typography variant="body2" sx={{ color: '#1a1a1a', lineHeight: 1.5, fontStyle: 'italic' }}>{agent.future_memory}</Typography>
              </Paper>
            </Box>
          )}
        </Paper>
      )}

      <DecisionEffectPanel
        decision={agent?.last_decision}
        scoreDelta={agent?.score_delta}
        moodDelta={agent?.mood ? agent.mood - (lastA?.mood || agent.mood) : 0}
        anxietyDelta={agent?.anxiety_level ? agent.anxiety_level - (lastA?.anxiety_level || agent.anxiety_level) : 0}
      />

      <Paper sx={{ p: 1.5, borderRadius: 2, mb: 2, border: '1px solid #e8e5e0' }}>
        <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1.5 }}>学生状态</Typography>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
          <SoftStateBar stateKey="motivation" value={agent?.motivation || 0} />
          <SoftStateBar stateKey="confidence" value={agent?.confidence || 0} />
          <SoftStateBar stateKey="strategy_clarity" value={agent?.strategy_clarity || 0} />
          <SoftStateBar stateKey="teacher_trust" value={agent?.teacher_trust || 0} />
          <SoftStateBar stateKey="fatigue" value={agent?.fatigue || 0} />
          <SoftStateBar stateKey="discipline_risk" value={agent?.discipline_risk || 0} />
          <SoftStateBar stateKey="support_need" value={agent?.support_need || 0} />
        </Box>
        <Box sx={{ mt: 1.5, display: 'flex', alignItems: 'center', gap: 1 }}>
          <Typography variant="caption" sx={{ color: '#6b645c' }}>压力反应:</Typography>
          <Chip label={stressLabel(agent?.stress_response)} size="small" sx={{ fontSize: 11, height: 22 }} />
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
              <LineChart data={dualTrendData}>
                <XAxis dataKey="day" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="scoreA" stroke="#6b7fd3" dot={false} strokeWidth={2} name="A" />
                <Line type="monotone" dataKey="scoreB" stroke="#d97757" dot={false} strokeWidth={2} name="B" />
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
              <LineChart data={dualTrendData}>
                <XAxis dataKey="day" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 1]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="moodA" stroke="#6b7fd3" dot={false} strokeWidth={2} name="A" />
                <Line type="monotone" dataKey="moodB" stroke="#d97757" dot={false} strokeWidth={2} name="B" />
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
              <LineChart data={dualTrendData}>
                <XAxis dataKey="day" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 1]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="anxietyA" stroke="#6b7fd3" dot={false} strokeWidth={2} name="A" />
                <Line type="monotone" dataKey="anxietyB" stroke="#d97757" dot={false} strokeWidth={2} name="B" />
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
          <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>交互记录</Typography>
          {agent.recent_teacher_interactions.map((interaction, i) => (
            <Paper key={i} sx={{ p: 1, mb: 0.5, borderRadius: 1, bgcolor: '#fafaf8', border: '1px solid #e8e5e0' }}>
              <Typography variant="caption" sx={{ color: '#6b645c' }}>{interaction.day || '-'}</Typography>
              <Typography variant="body2">{interaction.message || interaction.content || ''}</Typography>
            </Paper>
          ))}
        </Box>
      )}

      {/* View Full Comparison Button */}
      <Box sx={{ textAlign: 'center', mt: 2, mb: 1 }}>
        <Button
          variant="contained"
          onClick={() => setDialogOpen(true)}
          sx={{ bgcolor: '#d97757', '&:hover': { bgcolor: '#c96a4a' }, borderRadius: 2, px: 3 }}
        >
          查看完整对比 →
        </Button>
      </Box>

      <ComparisonDialog
        open={dialogOpen}
        agentId={agent?.id}
        agentName={agent?.name}
        onClose={() => setDialogOpen(false)}
      />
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
