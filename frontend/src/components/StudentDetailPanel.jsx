import { memo } from 'react'
import Dialog from '@mui/material/Dialog'
import DialogTitle from '@mui/material/DialogTitle'
import DialogContent from '@mui/material/DialogContent'
import Button from '@mui/material/Button'
import Chip from '@mui/material/Chip'
import Card from '@mui/material/Card'
import Typography from '@mui/material/Typography'
import Box from '@mui/material/Box'
import useMediaQuery from '@mui/material/useMediaQuery'
import { useTheme } from '@mui/material/styles'
import { SubjectRadarChart } from './SubjectRadarChart'

const SUBJECT_LABELS = {
  chinese: '语文', math: '数学', english: '英语',
  physics: '物理', chemistry: '化学', biology: '生物',
}

function MetricCard({ label, value, tone = 'default' }) {
  const color = tone === 'primary' ? 'primary.dark' : tone === 'danger' ? 'error.main' : 'text.primary'
  return (
    <Card variant="outlined" sx={{ p: 1.2, height: '100%', background: 'rgba(255,255,255,0.78)' }}>
      <Typography variant="caption" color="text.secondary">{label}</Typography>
      <Typography variant="h6" sx={{ mt: 0.2, color, fontSize: 18 }}>{value}</Typography>
    </Card>
  )
}

function InfoRow({ label, value }) {
  return (
    <Box sx={{ display: 'flex', justifyContent: 'space-between', gap: 1, py: 0.65, borderBottom: '1px solid', borderColor: 'divider' }}>
      <Typography variant="body2" color="text.secondary">{label}</Typography>
      <Typography variant="body2" fontWeight={600} textAlign="right">{value}</Typography>
    </Box>
  )
}

function StableTextBlock({ value, emptyText = '暂无' }) {
  return (
    <Box sx={{ minHeight: 132, maxHeight: 132, overflow: 'auto', pr: 0.5, borderRadius: 1.2, bgcolor: 'rgba(245,250,249,0.78)' }}>
      <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap', lineHeight: 1.7, p: 1 }}>
        {value || emptyText}
      </Typography>
    </Box>
  )
}

function fmt(value, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '--'
  return Number(value).toFixed(digits)
}

function summarizeTimeline(rows) {
  if (!rows || rows.length === 0) {
    return { days: 0, first: null, latest: null, delta: null, avg: null, best: null, worst: null, examCount: 0, examAvg: null }
  }
  const scores = rows.map((r) => Number(r.score || 0))
  const exams = rows.map((r) => r.exam_score).filter((v) => v !== null && v !== undefined)
  const first = scores[0]
  const latest = scores[scores.length - 1]
  return {
    days: rows.length, first, latest, delta: latest - first,
    avg: scores.reduce((a, b) => a + b, 0) / scores.length,
    best: Math.max(...scores), worst: Math.min(...scores),
    examCount: exams.length, examAvg: exams.length ? exams.reduce((a, b) => a + Number(b), 0) / exams.length : null,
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

function buildSubjectEntries(baseAgent, agent) {
  const baseScores = baseAgent?.subject_scores || {}
  const liveScores = agent?.subject_scores || {}
  const baseKeys = Object.keys(baseScores)
  const liveKeys = Object.keys(liveScores)
  const subjectKeys = Array.from(new Set([...baseKeys, ...liveKeys, ...Object.keys(SUBJECT_LABELS)]))

  return subjectKeys.map((key) => {
    const baseRow = baseScores[key] || {}
    const liveRow = liveScores[key] || {}
    return {
      key,
      score: liveRow.score ?? baseRow.score ?? null,
      max_score: liveRow.max_score ?? baseRow.max_score ?? null,
      is_weak: Boolean(liveRow.is_weak ?? baseRow.is_weak),
    }
  })
}

function hasLiveUpdates(baseAgent, agent) {
  if (!baseAgent || !agent) return false
  if (Number(agent.score ?? 0) !== Number(baseAgent.score ?? 0)) return true
  if (Number(agent.score_delta ?? 0) !== Number(baseAgent.score_delta ?? 0)) return true
  if ((agent.last_decision || '') !== (baseAgent.last_decision || '')) return true
  if ((agent.future_memory || '') !== (baseAgent.future_memory || '')) return true
  if ((agent.entertainment_activity || '') !== (baseAgent.entertainment_activity || '')) return true
  return false
}

export const StudentDetailPanel = memo(function StudentDetailPanel({ open, agent, baseAgent, timelineRows, simConfig, onClose }) {
  if (!agent) return null

  const theme = useTheme()
  const isMobile = useMediaQuery(theme.breakpoints.down('sm'))

  const frameAgent = baseAgent || agent
  const fixedRows = [{ score: frameAgent.score, exam_score: frameAgent.exam_score }]
  const liveRows = timelineRows && timelineRows.length > 0
    ? timelineRows
    : [{ score: agent.score, exam_score: agent.exam_score }]
  const fixedStats = summarizeTimeline(fixedRows)
  const liveStats = summarizeTimeline(liveRows)
  const liveToday = liveRows.length ? liveRows[liveRows.length - 1] : null
  const fixedSubjectEntries = buildSubjectEntries(frameAgent, frameAgent)
  const liveSubjectEntries = buildSubjectEntries(frameAgent, agent)
  const fixedScoreDeltaText = frameAgent.score_delta === null || frameAgent.score_delta === undefined ? '--' : `${frameAgent.score_delta >= 0 ? '+' : ''}${fmt(frameAgent.score_delta, 2)}`
  const liveScoreDeltaText = agent.score_delta === null || agent.score_delta === undefined ? '--' : `${agent.score_delta >= 0 ? '+' : ''}${fmt(agent.score_delta, 2)}`
  const fixedEmotionText = frameAgent.emotional_valence === null || frameAgent.emotional_valence === undefined
    ? '--'
    : (frameAgent.emotional_valence > 0.2 ? '积极' : frameAgent.emotional_valence < -0.2 ? '消极' : '中性')
  const liveEmotionText = agent.emotional_valence === null || agent.emotional_valence === undefined
    ? '--'
    : (agent.emotional_valence > 0.2 ? '积极' : agent.emotional_valence < -0.2 ? '消极' : '中性')
  const fixedCheatingText = frameAgent.cheating_result
    ? `${frameAgent.cheating_result.cheat_type || '未知'}${frameAgent.cheating_result.was_caught ? '（被抓）' : '（成功）'} +${Number(frameAgent.cheating_result.score_bonus || 0).toFixed(1)}分`
    : '无'
  const liveCheatingText = agent.cheating_result
    ? `${agent.cheating_result.cheat_type || '未知'}${agent.cheating_result.was_caught ? '（被抓）' : '（成功）'} +${Number(agent.cheating_result.score_bonus || 0).toFixed(1)}分`
    : '无'
  const showLiveSection = hasLiveUpdates(frameAgent, agent)

  const dialogProps = isMobile
    ? { fullScreen: true, maxWidth: false, fullWidth: false }
    : { maxWidth: 'md', fullWidth: true }

  return (
    <Dialog open={Boolean(open && agent)} onClose={onClose} {...dialogProps} PaperProps={{ sx: isMobile ? {} : { background: 'linear-gradient(180deg, #F7FBFA 0%, #EEF5F4 100%)' } }}>
      <DialogTitle sx={{ p: 0 }}>
        <Box
          sx={{
            p: { xs: 1.5, sm: 2 },
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'flex-start',
            gap: 2,
            borderBottom: '1px solid',
            borderColor: 'divider',
            background: 'linear-gradient(135deg, rgba(11,122,117,0.16), rgba(255,255,255,0.92) 55%, rgba(231,111,81,0.10))',
          }}
        >
          <Box sx={{ minWidth: 0 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
              <Typography variant="h6" component="span" sx={{ fontSize: { xs: '1.1rem', sm: '1.25rem' } }}>{frameAgent.name}</Typography>
              <Chip label={`编号 ${frameAgent.id}`} size="small" variant="outlined" />
              <Chip label={frameAgent.archetype || '未定义画像'} size="small" color="primary" variant="outlined" />
            </Box>
            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.8 }}>
              学生详情 · 固定信息面板
            </Typography>
          </Box>
          <Box sx={{ display: 'flex', gap: 1, alignItems: 'center', flexShrink: 0 }}>
            <Chip label={`当前分 ${fmt(agent.score, 1)}`} color="primary" size="small" />
            <Button size="small" variant="outlined" onClick={onClose}>关闭</Button>
          </Box>
        </Box>
      </DialogTitle>
      <DialogContent sx={{ p: { xs: 1.25, sm: 2 } }}>
        {showLiveSection ? (
          <Card variant="outlined" sx={{ p: { xs: 1.25, sm: 1.5 }, mb: 1.5, background: 'linear-gradient(180deg, rgba(255,255,255,0.98), rgba(236,246,244,0.88))' }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', gap: 1, alignItems: 'center', mb: 1 }}>
              <Typography variant="subtitle1" fontWeight={700} sx={{ fontSize: { xs: '1rem', sm: '1.125rem' } }}>最新模拟信息</Typography>
              <Chip label={`第 ${agent.day ?? 0} 天实时结果`} size="small" color="secondary" variant="outlined" />
            </Box>

            <Box
              sx={{
                display: 'grid',
                gridTemplateColumns: { xs: 'repeat(2, minmax(0, 1fr))', md: 'repeat(4, minmax(0, 1fr))' },
                gap: 1.2,
                mb: 1.5,
              }}
            >
              <MetricCard label="当前分数" value={fmt(agent.score, 1)} tone="primary" />
              <MetricCard label="今日变化" value={liveScoreDeltaText} tone={Number(agent.score_delta || 0) < 0 ? 'danger' : 'primary'} />
              <MetricCard label="当前情绪" value={fmt(agent.mood, 3)} />
              <MetricCard label="学习状态" value={studyStatus(agent.study_hours, agent.anxiety_level)} />
            </Box>

            <Box
              sx={{
                display: 'grid',
                gridTemplateColumns: { xs: '1fr', md: '296px minmax(0, 1fr)' },
                gap: 1.5,
                alignItems: 'start',
              }}
            >
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
                <Card variant="outlined" sx={{ p: 1.5 }}>
                  <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>当前成绩统计</Typography>
                  <InfoRow label="记录天数" value={liveStats.days} />
                  <InfoRow label="首日分数" value={fmt(liveStats.first, 1)} />
                  <InfoRow label="最新分数" value={fmt(liveStats.latest, 1)} />
                  <InfoRow label="累计变化" value={liveStats.delta === null ? '--' : `${liveStats.delta >= 0 ? '+' : ''}${fmt(liveStats.delta, 1)}`} />
                  <InfoRow label="平均日分" value={fmt(liveStats.avg, 1)} />
                  <InfoRow label="最高 / 最低" value={`${fmt(liveStats.best, 1)} / ${fmt(liveStats.worst, 1)}`} />
                  <InfoRow label="考试次数" value={liveStats.examCount} />
                  <InfoRow label="平均考试分" value={fmt(liveStats.examAvg, 1)} />
                </Card>

                <Card variant="outlined" sx={{ p: 1.5 }}>
                  <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>当前学习与活动</Typography>
                  <InfoRow label="分数日变化" value={liveScoreDeltaText} />
                  <InfoRow label="焦虑水平" value={fmt(agent.anxiety_level, 3)} />
                  <InfoRow label="睡眠时长" value={`${fmt(agent.sleep_hours, 2)} 小时`} />
                  <InfoRow label="学习时长" value={`${fmt(agent.study_hours, 2)} 小时`} />
                  <InfoRow label="娱乐活动" value={agent.entertainment_activity || liveToday?.entertainment_activity || '未记录'} />
                  <InfoRow label="当日考试" value={agent.exam_score === null || agent.exam_score === undefined ? '无' : fmt(agent.exam_score, 1)} />
                  <InfoRow label="考试难度" value={agent.exam_difficulty ? (agent.exam_difficulty === 'easy' ? '简单' : agent.exam_difficulty === 'hard' ? '困难' : '中等') : '无考试'} />
                  <InfoRow label="情感倾向" value={liveEmotionText} />
                  <InfoRow label="异常事件" value={liveCheatingText} />
                </Card>
              </Box>

              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5, minWidth: 0 }}>
                <Card variant="outlined" sx={{ p: 1.5 }}>
                  <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>学科六维能力雷达</Typography>
                  <SubjectRadarChart baseScores={frameAgent.subject_scores} liveScores={agent.subject_scores} />
                </Card>

                <Card variant="outlined" sx={{ p: 1.5 }}>
                  <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>当前各科成绩</Typography>
                  {liveSubjectEntries.length > 0 ? (
                    <Box
                      sx={{
                        display: 'grid',
                        gridTemplateColumns: { xs: 'repeat(2, minmax(0, 1fr))', md: 'repeat(3, minmax(0, 1fr))' },
                        gap: 1,
                      }}
                    >
                      {liveSubjectEntries.map((subject) => (
                        <Box
                          key={subject.key}
                          sx={{
                            display: 'flex',
                            justifyContent: 'space-between',
                            alignItems: 'center',
                            gap: 1,
                            p: 0.8,
                            bgcolor: subject.is_weak ? 'warning.50' : 'grey.50',
                            borderRadius: 1.2,
                            minHeight: 42,
                          }}
                        >
                          <Typography variant="body2" noWrap>{SUBJECT_LABELS[subject.key] || subject.key}</Typography>
                          <Typography variant="body2" fontWeight={500} color={subject.is_weak ? 'warning.dark' : 'text.primary'} noWrap>
                            {subject.score === null || subject.score === undefined ? '--' : Number(subject.score).toFixed(0)}
                            /{subject.max_score ?? '--'}
                          </Typography>
                        </Box>
                      ))}
                    </Box>
                  ) : (
                    <Typography variant="body2" color="text.secondary">暂无学科分数数据</Typography>
                  )}
                </Card>

                <Card variant="outlined" sx={{ p: 1.5, borderColor: 'secondary.light', background: 'linear-gradient(160deg, rgba(230,244,241,0.92), rgba(255,255,255,0.98))' }}>
                  <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 0.5 }}>最新当日决策</Typography>
                  <StableTextBlock value={agent.last_decision || liveToday?.decision} emptyText="暂无最新决策" />
                </Card>

                <Card variant="outlined" sx={{ p: 1.5 }}>
                  <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 0.5 }}>最新未来记忆</Typography>
                  <StableTextBlock value={agent.future_memory || liveToday?.future_memory} emptyText="暂无未来记忆" />
                </Card>
              </Box>
            </Box>
          </Card>
        ) : null}

        <Card variant="outlined" sx={{ p: { xs: 1.25, sm: 1.5 }, mb: 1.5, background: 'linear-gradient(180deg, rgba(255,255,255,0.96), rgba(242,249,247,0.92))' }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', gap: 1, alignItems: 'center', mb: 1 }}>
            <Typography variant="subtitle1" fontWeight={700} sx={{ fontSize: { xs: '1rem', sm: '1.125rem' } }}>固定基线信息</Typography>
            <Chip label="始终保持初始数据" size="small" variant="outlined" color="primary" />
          </Box>

          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: 'repeat(2, minmax(0, 1fr))', md: 'repeat(4, minmax(0, 1fr))' },
              gap: 1.2,
              mb: 1.5,
            }}
          >
            <MetricCard label="基线分数" value={fmt(frameAgent.score, 1)} tone="primary" />
            <MetricCard label="首日变化" value={fixedScoreDeltaText} tone={Number(frameAgent.score_delta || 0) < 0 ? 'danger' : 'primary'} />
            <MetricCard label="基线情绪" value={fmt(frameAgent.mood, 3)} />
            <MetricCard label="初始状态" value={studyStatus(frameAgent.study_hours, frameAgent.anxiety_level)} />
          </Box>

          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', md: '296px minmax(0, 1fr)' },
              gap: 1.5,
              alignItems: 'start',
            }}
          >
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
              <Card variant="outlined" sx={{ p: 1.5 }}>
                <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>基线成绩统计</Typography>
                <InfoRow label="记录天数" value={fixedStats.days} />
                <InfoRow label="首日分数" value={fmt(fixedStats.first, 1)} />
                <InfoRow label="最新分数" value={fmt(fixedStats.latest, 1)} />
                <InfoRow label="累计变化" value={fixedStats.delta === null ? '--' : `${fixedStats.delta >= 0 ? '+' : ''}${fmt(fixedStats.delta, 1)}`} />
                <InfoRow label="平均日分" value={fmt(fixedStats.avg, 1)} />
                <InfoRow label="最高 / 最低" value={`${fmt(fixedStats.best, 1)} / ${fmt(fixedStats.worst, 1)}`} />
                <InfoRow label="考试次数" value={fixedStats.examCount} />
                <InfoRow label="平均考试分" value={fmt(fixedStats.examAvg, 1)} />
              </Card>

              <Card variant="outlined" sx={{ p: 1.5 }}>
                <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>初始学习与活动</Typography>
                <InfoRow label="分数日变化" value={fixedScoreDeltaText} />
                <InfoRow label="焦虑水平" value={fmt(frameAgent.anxiety_level, 3)} />
                <InfoRow label="睡眠时长" value={`${fmt(frameAgent.sleep_hours, 2)} 小时`} />
                <InfoRow label="学习时长" value={`${fmt(frameAgent.study_hours, 2)} 小时`} />
                <InfoRow label="娱乐活动" value={frameAgent.entertainment_activity || '未记录'} />
                <InfoRow label="当日考试" value={frameAgent.exam_score === null || frameAgent.exam_score === undefined ? '无' : fmt(frameAgent.exam_score, 1)} />
                <InfoRow label="考试难度" value={frameAgent.exam_difficulty ? (frameAgent.exam_difficulty === 'easy' ? '简单' : frameAgent.exam_difficulty === 'hard' ? '困难' : '中等') : '无考试'} />
                <InfoRow label="情感倾向" value={fixedEmotionText} />
                <InfoRow label="异常事件" value={fixedCheatingText} />
              </Card>
            </Box>

            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5, minWidth: 0 }}>
              <Card variant="outlined" sx={{ p: 1.5 }}>
                <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>学科六维能力雷达</Typography>
                <SubjectRadarChart baseScores={frameAgent.subject_scores} liveScores={frameAgent.subject_scores} />
              </Card>

              <Card variant="outlined" sx={{ p: 1.5 }}>
                <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>基线各科成绩</Typography>
                {fixedSubjectEntries.length > 0 ? (
                  <Box
                    sx={{
                      display: 'grid',
                      gridTemplateColumns: { xs: 'repeat(2, minmax(0, 1fr))', md: 'repeat(3, minmax(0, 1fr))' },
                      gap: 1,
                    }}
                  >
                    {fixedSubjectEntries.map((subject) => (
                      <Box
                        key={subject.key}
                        sx={{
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                          gap: 1,
                          p: 0.8,
                          bgcolor: subject.is_weak ? 'warning.50' : 'grey.50',
                          borderRadius: 1.2,
                          minHeight: 42,
                        }}
                      >
                        <Typography variant="body2" noWrap>{SUBJECT_LABELS[subject.key] || subject.key}</Typography>
                        <Typography variant="body2" fontWeight={500} color={subject.is_weak ? 'warning.dark' : 'text.primary'} noWrap>
                          {subject.score === null || subject.score === undefined ? '--' : Number(subject.score).toFixed(0)}
                          /{subject.max_score ?? '--'}
                        </Typography>
                      </Box>
                    ))}
                  </Box>
                ) : (
                  <Typography variant="body2" color="text.secondary">暂无学科分数数据</Typography>
                )}
              </Card>

              <Card variant="outlined" sx={{ p: 1.5, borderColor: 'primary.light', background: 'linear-gradient(160deg, rgba(11,122,117,0.08), rgba(255,255,255,0.95))' }}>
                <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 0.5 }}>基线当日决策</Typography>
                <StableTextBlock value={frameAgent.last_decision} emptyText="本日决策生成中" />
              </Card>

              <Card variant="outlined" sx={{ p: 1.5 }}>
                <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 0.5 }}>基线未来记忆</Typography>
                <StableTextBlock value={frameAgent.future_memory} emptyText="无记忆注入" />
              </Card>
            </Box>
          </Box>
        </Card>

        <Card variant="outlined" sx={{ p: 1.5 }}>
          <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 0.5 }}>当前模拟参数（只读）</Typography>
          <InfoRow label="开始日期" value={simConfig?.runtime?.start_date || simConfig?.run?.start_date || '--'} />
          <InfoRow label="开始天数" value={simConfig?.runtime?.start_day ?? simConfig?.run?.start_day ?? '--'} />
          <InfoRow label="结束天数" value={simConfig?.runtime?.end_day ?? simConfig?.run?.end_day ?? '--'} />
          <InfoRow label="回溯天数" value={simConfig?.runtime?.rewind_day ?? simConfig?.run?.rewind_day ?? '--'} />
          <InfoRow label="请求间隔（秒）" value={simConfig?.runtime?.request_interval_seconds ?? simConfig?.run?.request_interval_seconds ?? '--'} />
          <InfoRow label="随机种子" value={simConfig?.runtime?.rng_seed ?? simConfig?.run?.rng_seed ?? '--'} />
          <InfoRow label="模型请求类型" value={simConfig?.llm_request?.request_type || '--'} />
          <InfoRow label="模型名称" value={simConfig?.llm_request?.model || '--'} />
        </Card>
      </DialogContent>
    </Dialog>
  )
})
