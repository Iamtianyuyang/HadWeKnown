import Dialog from '@mui/material/Dialog'
import DialogTitle from '@mui/material/DialogTitle'
import DialogContent from '@mui/material/DialogContent'
import Button from '@mui/material/Button'
import Chip from '@mui/material/Chip'
import Grid from '@mui/material/Grid'
import Card from '@mui/material/Card'
import Typography from '@mui/material/Typography'
import Box from '@mui/material/Box'
import List from '@mui/material/List'
import ListItem from '@mui/material/ListItem'
import ListItemText from '@mui/material/ListItemText'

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

export function StudentDetailPanel({ open, agent, timelineRows, timelineName, simConfig, onClose }) {
  if (!agent) return null

  const rows = timelineRows || []
  const stats = summarizeTimeline(rows)
  const today = rows.length ? rows[rows.length - 1] : null

  return (
    <Dialog open={Boolean(open && agent)} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <Box>
          <Typography variant="h6" component="span">{agent.name} 详细信息</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
            {agent.id} · {agent.archetype || '未定义画像'} · 时间线 {timelineName || '-'} · Day {agent.day}
          </Typography>
        </Box>
        <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
          <Chip label={`当前分 ${fmt(agent.score, 1)}`} size="small" />
          <Button size="small" onClick={onClose}>关闭</Button>
        </Box>
      </DialogTitle>
      <DialogContent>
        <Grid container spacing={1.5} sx={{ mb: 1.5 }}>
          <Grid item xs={12} md={6}>
            <Card variant="outlined" sx={{ p: 1.5 }}>
              <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>成绩变化统计</Typography>
              <List dense>
                <ListItem><ListItemText primary="天数" secondary={stats.days} /></ListItem>
                <ListItem><ListItemText primary="首日分" secondary={fmt(stats.first, 1)} /></ListItem>
                <ListItem><ListItemText primary="最新分" secondary={fmt(stats.latest, 1)} /></ListItem>
                <ListItem><ListItemText primary="累计变化" secondary={stats.delta === null ? '--' : `${stats.delta >= 0 ? '+' : ''}${fmt(stats.delta, 1)}`} /></ListItem>
                <ListItem><ListItemText primary="平均日分" secondary={fmt(stats.avg, 1)} /></ListItem>
                <ListItem><ListItemText primary="最高/最低" secondary={`${fmt(stats.best, 1)} / ${fmt(stats.worst, 1)}`} /></ListItem>
                <ListItem><ListItemText primary="考试次数" secondary={stats.examCount} /></ListItem>
                <ListItem><ListItemText primary="平均考试分" secondary={fmt(stats.examAvg, 1)} /></ListItem>
              </List>
            </Card>
          </Grid>
          <Grid item xs={12} md={6}>
            <Card variant="outlined" sx={{ p: 1.5 }}>
              <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>当天学习与活动</Typography>
              <List dense>
                <ListItem><ListItemText primary="分数日变化" secondary={agent.score_delta === null || agent.score_delta === undefined ? '--' : `${agent.score_delta >= 0 ? '+' : ''}${fmt(agent.score_delta, 2)}`} /></ListItem>
                <ListItem><ListItemText primary="情绪" secondary={fmt(agent.mood, 3)} /></ListItem>
                <ListItem><ListItemText primary="焦虑" secondary={fmt(agent.anxiety_level, 3)} /></ListItem>
                <ListItem><ListItemText primary="睡眠" secondary={`${fmt(agent.sleep_hours, 2)} h`} /></ListItem>
                <ListItem><ListItemText primary="学习时长" secondary={`${fmt(agent.study_hours, 2)} h`} /></ListItem>
                <ListItem><ListItemText primary="学习状态" secondary={studyStatus(agent.study_hours, agent.anxiety_level)} /></ListItem>
                <ListItem><ListItemText primary="娱乐活动" secondary={agent.entertainment_activity || today?.entertainment_activity || '未记录'} /></ListItem>
                <ListItem><ListItemText primary="当日考试" secondary={agent.exam_score === null || agent.exam_score === undefined ? '无' : fmt(agent.exam_score, 1)} /></ListItem>
                <ListItem><ListItemText primary="情感倾向" secondary={agent.emotional_valence === null || agent.emotional_valence === undefined ? '--' : (agent.emotional_valence > 0.2 ? '积极' : agent.emotional_valence < -0.2 ? '消极' : '中性')} /></ListItem>
                <ListItem><ListItemText primary="作弊事件" secondary={agent.cheating_result ? `${agent.cheating_result.cheat_type || '未知'}${agent.cheating_result.was_caught ? '（被抓）' : '（成功）'} +${Number(agent.cheating_result.score_bonus || 0).toFixed(1)}分` : '无'} /></ListItem>
              </List>
            </Card>
          </Grid>
          <Grid item xs={12}>
            <Card variant="outlined" sx={{ p: 1.5, mb: 1.5 }}>
              <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>各科成绩</Typography>
              {agent.subject_scores ? (
                <Grid container spacing={1}>
                  {Object.entries(agent.subject_scores).map(([subj, data]) => (
                    <Grid item xs={6} sm={4} key={subj}>
                      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', p: 0.5, bgcolor: data.is_weak ? 'warning.50' : 'grey.50', borderRadius: 1 }}>
                        <Typography variant="body2">{subj}</Typography>
                        <Typography variant="body2" fontWeight={500} color={data.is_weak ? 'warning.dark' : 'text.primary'}>
                          {Number(data.score).toFixed(0)}/{data.max_score}
                        </Typography>
                      </Box>
                    </Grid>
                  ))}
                </Grid>
              ) : (
                <Typography variant="body2" color="text.secondary">暂无学科分数数据</Typography>
              )}
            </Card>
          </Grid>
        </Grid>

        <Card variant="outlined" sx={{ p: 1.5, mb: 1.5 }}>
          <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 0.5 }}>当日决策</Typography>
          <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>{agent.last_decision || today?.decision || '暂无'}</Typography>
        </Card>

        <Card variant="outlined" sx={{ p: 1.5, mb: 1.5 }}>
          <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 0.5 }}>未来记忆</Typography>
          <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>{agent.future_memory || today?.future_memory || '无记忆注入'}</Typography>
        </Card>

        <Card variant="outlined" sx={{ p: 1.5 }}>
          <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 0.5 }}>当前模拟参数（只读）</Typography>
          <List dense>
            <ListItem><ListItemText primary="start_date" secondary={simConfig?.runtime?.start_date || simConfig?.run?.start_date || '--'} /></ListItem>
            <ListItem><ListItemText primary="start_day" secondary={simConfig?.runtime?.start_day ?? simConfig?.run?.start_day ?? '--'} /></ListItem>
            <ListItem><ListItemText primary="end_day" secondary={simConfig?.runtime?.end_day ?? simConfig?.run?.end_day ?? '--'} /></ListItem>
            <ListItem><ListItemText primary="rewind_day" secondary={simConfig?.runtime?.rewind_day ?? simConfig?.run?.rewind_day ?? '--'} /></ListItem>
            <ListItem><ListItemText primary="request_interval_seconds" secondary={simConfig?.runtime?.request_interval_seconds ?? simConfig?.run?.request_interval_seconds ?? '--'} /></ListItem>
            <ListItem><ListItemText primary="rng_seed" secondary={simConfig?.runtime?.rng_seed ?? simConfig?.run?.rng_seed ?? '--'} /></ListItem>
            <ListItem><ListItemText primary="llm.request_type" secondary={simConfig?.llm_request?.request_type || '--'} /></ListItem>
            <ListItem><ListItemText primary="llm.model" secondary={simConfig?.llm_request?.model || '--'} /></ListItem>
          </List>
        </Card>
      </DialogContent>
    </Dialog>
  )
}
