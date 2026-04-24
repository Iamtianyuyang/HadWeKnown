import { useMemo, useState, useEffect } from 'react'
import Dialog from '@mui/material/Dialog'
import DialogTitle from '@mui/material/DialogTitle'
import DialogContent from '@mui/material/DialogContent'
import Button from '@mui/material/Button'
import IconButton from '@mui/material/IconButton'
import List from '@mui/material/List'
import ListItemButton from '@mui/material/ListItemButton'
import Typography from '@mui/material/Typography'
import Box from '@mui/material/Box'
import Grid from '@mui/material/Grid'
import Card from '@mui/material/Card'
import Chip from '@mui/material/Chip'
import Slider from '@mui/material/Slider'
import Select from '@mui/material/Select'
import MenuItem from '@mui/material/MenuItem'
import FormControl from '@mui/material/FormControl'
import InputLabel from '@mui/material/InputLabel'
import ToggleButton from '@mui/material/ToggleButton'
import ToggleButtonGroup from '@mui/material/ToggleButtonGroup'
import LinearProgress from '@mui/material/LinearProgress'
import Tooltip from '@mui/material/Tooltip'
import Alert from '@mui/material/Alert'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableContainer from '@mui/material/TableContainer'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import Divider from '@mui/material/Divider'
import useMediaQuery from '@mui/material/useMediaQuery'
import { useTheme } from '@mui/material/styles'
import PlayArrowIcon from '@mui/icons-material/PlayArrow'
import PauseIcon from '@mui/icons-material/Pause'
import SkipPreviousIcon from '@mui/icons-material/SkipPrevious'
import SkipNextIcon from '@mui/icons-material/SkipNext'
import DeleteIcon from '@mui/icons-material/Delete'
import RefreshIcon from '@mui/icons-material/Refresh'
import ArrowBackIcon from '@mui/icons-material/ArrowBack'
import MemoryIcon from '@mui/icons-material/Memory'
import FileDownloadDoneIcon from '@mui/icons-material/FileDownloadDone'
import { useReplay } from '../hooks/useReplay'

const FIELD_LABELS = {
  day: '天数',
  date: '日期',
  timeline: '时间线',
  event: '事件',
  agent_id: '学生编号',
  name: '姓名',
  decision: '当日决策',
  daily_score: '当日分数',
  score: '分数',
  score_delta: '分数变化',
  mood: '情绪',
  anxiety_level: '焦虑水平',
  sleep_hours: '睡眠时长(小时)',
  study_hours: '学习时长(小时)',
  entertainment_activity: '活动类型',
  exam_score: '考试分数',
  exam_label: '考试标签',
  future_memory: '未来记忆',
  had_future_memory: '是否有未来记忆',
  archetype: '画像类型',
  profile: '人物画像',
  history: '历史记录',
  today: '今日数据',
  state_snapshot: '状态池快照',
}

function labelForKey(key) {
  return FIELD_LABELS[key] || key
}

function mapObjectKeysToChinese(value) {
  if (Array.isArray(value)) {
    return value.map(mapObjectKeysToChinese)
  }
  if (value && typeof value === 'object') {
    const out = {}
    Object.entries(value).forEach(([k, v]) => {
      out[labelForKey(k)] = mapObjectKeysToChinese(v)
    })
    return out
  }
  return value
}

function formatFieldValue(value) {
  if (value === null || value === undefined || value === '') return '--'
  if (typeof value === 'boolean') return value ? '是' : '否'
  return String(value)
}

function fmtNum(v, digits = 2) {
  const n = Number(v)
  if (Number.isNaN(n)) return '--'
  return n.toFixed(digits)
}

function formatDate(dateStr) {
  if (!dateStr) return '--'
  return new Date(dateStr).toLocaleString('zh-CN')
}

export function ReplayPanel({ onClose }) {
  const theme = useTheme()
  const isMobile = useMediaQuery(theme.breakpoints.down('md'))
  const {
    sessions,
    currentSession,
    currentTimeline,
    currentDay,
    dayData,
    availableDays,
    isPlaying,
    playSpeed,
    loading,
    error,
    prefetchState,
    loadSessions,
    selectSession,
    switchTimeline,
    goToDay,
    prevDay,
    nextDay,
    togglePlay,
    setPlaySpeed,
    deleteSession,
    loadSessionToCurrent,
    getAgentMemory,
  } = useReplay()

  const [showSessionList, setShowSessionList] = useState(true)
  const [selectedAgentId, setSelectedAgentId] = useState('')
  const [detailMode, setDetailMode] = useState('overview')
  const [scrubDay, setScrubDay] = useState(0)

  const sortedDaysA = useMemo(() => [...(availableDays.A || [])].sort((a, b) => a - b), [availableDays.A])
  const sortedDaysB = useMemo(() => [...(availableDays.B || [])].sort((a, b) => a - b), [availableDays.B])
  const currentSortedDays = currentTimeline === 'A' ? sortedDaysA : sortedDaysB
  const dayIdx = Math.max(0, currentSortedDays.indexOf(currentDay))
  const progress = currentSortedDays.length > 1 ? Math.round((dayIdx / (currentSortedDays.length - 1)) * 100) : 0

  const agents = dayData?.agents || []
  const selectedAgent = useMemo(() => {
    if (!selectedAgentId) return agents[0] || null
    return agents.find((a) => String(a.id) === String(selectedAgentId)) || agents[0] || null
  }, [agents, selectedAgentId])

  const selectedToday = selectedAgent?.today || {}
  const memoryRows = useMemo(() => {
    if (!selectedAgent?.id) return []
    return getAgentMemory(selectedAgent.id, currentTimeline)
  }, [selectedAgent, currentTimeline, getAgentMemory])
  const todayEntries = useMemo(() => {
    const entries = Object.entries(selectedToday || {})
    return entries.sort(([a], [b]) => {
      if (a === 'decision') return -1
      if (b === 'decision') return 1
      return 0
    })
  }, [selectedToday])
  const localizedStateSnapshot = useMemo(
    () => mapObjectKeysToChinese(selectedAgent?.state_snapshot || {}),
    [selectedAgent],
  )

  useEffect(() => {
    if (!selectedAgent && agents.length > 0) {
      setSelectedAgentId(String(agents[0].id))
      return
    }
    if (selectedAgent && String(selectedAgentId) !== String(selectedAgent.id)) {
      setSelectedAgentId(String(selectedAgent.id))
    }
  }, [agents, selectedAgent, selectedAgentId])

  useEffect(() => {
    if (!isMobile) {
      setShowSessionList(true)
    }
  }, [isMobile])

  useEffect(() => {
    setScrubDay(Number(currentDay || 0))
  }, [currentDay])

  return (
    <Dialog
      fullScreen
      open
      onClose={onClose}
      PaperProps={{
        sx: {
          background: 'linear-gradient(180deg, rgba(245,250,249,0.95) 0%, rgba(239,246,245,0.92) 100%)',
        },
      }}
    >
      <DialogTitle sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid', borderColor: 'divider' }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <MemoryIcon color="primary" />
          <Typography variant="h6">记忆回放面板</Typography>
        </Box>
        <Button onClick={onClose}>关闭</Button>
      </DialogTitle>

      <DialogContent sx={{ p: { xs: 1, sm: 1.5 } }}>
        {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

        <Box sx={{ display: 'flex', gap: 1.5, height: 'calc(100vh - 132px)' }}>
          {showSessionList && (
            <Card
              variant="outlined"
              sx={{
                width: { xs: 260, sm: 300, md: 320 },
                flexShrink: 0,
                display: 'flex',
                flexDirection: 'column',
                p: 1,
                borderRadius: 2,
                background: 'linear-gradient(180deg, rgba(255,255,255,0.96) 0%, rgba(247,251,250,0.92) 100%)',
                overflow: 'hidden',
              }}
            >
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1 }}>
                <Typography variant="subtitle1">历史会话</Typography>
                <Tooltip title="刷新">
                  <IconButton size="small" onClick={loadSessions} disabled={loading}>
                    <RefreshIcon fontSize="small" />
                  </IconButton>
                </Tooltip>
              </Box>
              <List sx={{ flex: 1, overflow: 'auto' }}>
                {sessions.length === 0 ? (
                  <Typography variant="body2" color="text.secondary" sx={{ p: 2 }}>暂无历史会话</Typography>
                ) : sessions.map((session) => (
                  <ListItemButton
                    key={session.id}
                    selected={currentSession?.id === session.id}
                    sx={{
                      borderRadius: 1.5,
                      mb: 0.6,
                      border: '1px solid',
                      borderColor: 'divider',
                      alignItems: 'flex-start',
                      '&.Mui-selected': {
                        bgcolor: 'rgba(11,122,117,0.12)',
                        borderColor: 'primary.light',
                      },
                      display: 'flex',
                      justifyContent: 'space-between',
                      gap: 1,
                      width: '100%',
                      overflow: 'hidden',
                    }}
                    onClick={() => {
                      selectSession(session)
                      if (isMobile) setShowSessionList(false)
                    }}
                  >
                    <Box sx={{ minWidth: 0, flex: 1, pr: 0.25, overflow: 'hidden' }}>
                      <Tooltip title={session.name}>
                        <Typography variant="body2" fontWeight={600} noWrap>
                          {session.name}
                        </Typography>
                      </Tooltip>
                      <Typography variant="caption" color="text.secondary" noWrap sx={{ display: 'block', mt: 0.15 }}>
                        {formatDate(session.created_at)}
                      </Typography>
                    </Box>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, flexShrink: 0 }}>
                      <Chip
                        label={`${session.has_timeline_a ? 'A' : ''}${session.has_timeline_b ? '/B' : ''}`}
                        size="small"
                        color="primary"
                      />
                      <Tooltip title="加载到当前运行">
                        <IconButton
                          size="small"
                          onClick={async (e) => {
                            e.stopPropagation()
                            const result = await loadSessionToCurrent(session.id)
                            if (result?.success) {
                              alert('已加载到当前运行环境')
                            } else {
                              alert('加载失败，请稍后重试')
                            }
                          }}
                        >
                          <FileDownloadDoneIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                      <Tooltip title="删除">
                        <IconButton
                          size="small"
                          onClick={(e) => {
                            e.stopPropagation()
                            if (confirm('确定要删除这个会话吗？')) deleteSession(session.id)
                          }}
                        >
                          <DeleteIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                    </Box>
                  </ListItemButton>
                ))}
              </List>
            </Card>
          )}

          <Box sx={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 1.5, minWidth: 0 }}>
            {currentSession ? (
              <>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 1 }}>
                  {isMobile ? (
                    <Button startIcon={<ArrowBackIcon />} onClick={() => setShowSessionList(true)} sx={{ alignSelf: 'flex-start' }}>
                      返回会话列表
                    </Button>
                  ) : (
                    <Typography variant="subtitle2" color="text.secondary">
                      当前会话
                    </Typography>
                  )}
                  <Chip label={`缓存天数：时间线A=${sortedDaysA.length} / 时间线B=${sortedDaysB.length}`} size="small" variant="outlined" />
                </Box>

                <Card
                  variant="outlined"
                  sx={{
                    p: 1.5,
                    borderRadius: 2,
                    background: 'linear-gradient(145deg, rgba(255,255,255,0.98), rgba(243,249,248,0.92))',
                  }}
                >
                  <Typography variant="h6">{currentSession.name}</Typography>
                  <Typography variant="body2" color="text.secondary">{currentSession.description || '暂无描述'}</Typography>
                  <Box sx={{ mt: 0.8, display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                    <Chip label={dayData?.date ? `日期 ${dayData.date}` : '日期 --'} size="small" variant="outlined" />
                    <Chip label={dayData?.event ? `事件 ${dayData.event}` : '事件 常规日'} size="small" variant="outlined" />
                    {dayData?.events?.[0] && (
                      <Chip
                        label={`${dayData.events[0].replace(/【|】/g, '').slice(0, 10)}`}
                        size="small"
                        color="info"
                        variant="outlined"
                      />
                    )}
                  </Box>

                  <Box sx={{ mt: 1.2, display: 'flex', gap: 1, alignItems: 'center', flexWrap: 'wrap' }}>
                    <ToggleButtonGroup
                      value={currentTimeline}
                      exclusive
                      onChange={(_, v) => v && switchTimeline(v)}
                      size="small"
                    >
                      <ToggleButton value="A" disabled={!currentSession.has_timeline_a}>时间线 A</ToggleButton>
                      <ToggleButton value="B" disabled={!currentSession.has_timeline_b}>时间线 B</ToggleButton>
                    </ToggleButtonGroup>

                    <Chip label={`第 ${currentDay} 天`} color="primary" size="small" />
                    <Chip label={`进度 ${progress}%`} size="small" variant="outlined" />
                    <Chip label={`可用天数 ${currentSortedDays.length}`} size="small" variant="outlined" />
                  </Box>

                  <Box sx={{ mt: 1.25 }}>
                    <LinearProgress variant="determinate" value={progress} sx={{ mb: 1, height: 8, borderRadius: 999 }} />
                    <Slider
                      min={currentSortedDays[0] || 0}
                      max={currentSortedDays[currentSortedDays.length - 1] || 0}
                      value={scrubDay}
                      onChange={(_, v) => setScrubDay(Number(v))}
                      onChangeCommitted={(_, v) => goToDay(Number(v))}
                      disabled={currentSortedDays.length === 0}
                    />
                  </Box>

                  <Box sx={{ mt: 0.8, display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
                    <Tooltip title="上一天"><IconButton onClick={prevDay} disabled={dayIdx <= 0}><SkipPreviousIcon /></IconButton></Tooltip>
                    <IconButton color="primary" onClick={togglePlay}>{isPlaying ? <PauseIcon /> : <PlayArrowIcon />}</IconButton>
                    <Tooltip title="下一天"><IconButton onClick={nextDay} disabled={dayIdx >= currentSortedDays.length - 1}><SkipNextIcon /></IconButton></Tooltip>
                    <FormControl size="small" sx={{ minWidth: 92 }}>
                      <InputLabel>速度</InputLabel>
                      <Select value={playSpeed} label="速度" onChange={(e) => setPlaySpeed(Number(e.target.value))}>
                        <MenuItem value={0.5}>0.5x</MenuItem>
                        <MenuItem value={1}>1x</MenuItem>
                        <MenuItem value={2}>2x</MenuItem>
                        <MenuItem value={4}>4x</MenuItem>
                      </Select>
                    </FormControl>
                    {prefetchState.active && (
                      <Chip
                        size="small"
                        color="info"
                        label={`预加载 时间线${prefetchState.timeline}: ${prefetchState.loaded}/${prefetchState.total}`}
                      />
                    )}
                  </Box>
                </Card>

                <Box sx={{ minHeight: 0, flex: 1, display: 'flex', gap: 1.5 }}>
                  <Box sx={{ width: '34%', minWidth: 260, display: 'flex', minHeight: 0 }}>
                    <Card
                      variant="outlined"
                      sx={{
                        p: 1,
                        width: '100%',
                        display: 'flex',
                        flexDirection: 'column',
                        minHeight: 0,
                        borderRadius: 2,
                        background: 'linear-gradient(180deg, rgba(255,255,255,0.98) 0%, rgba(246,251,250,0.9) 100%)',
                      }}
                    >
                      <Box sx={{ px: 0.5, mb: 0.75, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <Typography variant="subtitle2">当日学生列表</Typography>
                        <Chip size="small" label={`${agents.length} 人`} variant="outlined" />
                      </Box>
                      {agents.length === 0 && (
                        <Alert severity="info" sx={{ mb: 1 }}>当前天没有学生数据</Alert>
                      )}
                      <List dense sx={{ flex: 1, overflow: 'auto', pr: 0.25 }}>
                        {agents.map((agent) => {
                          const today = agent.today || {}
                          return (
                            <ListItemButton
                              key={agent.id}
                              selected={String(selectedAgent?.id || '') === String(agent.id)}
                              onClick={() => setSelectedAgentId(String(agent.id))}
                              sx={{
                                borderRadius: 1.25,
                                mb: 0.5,
                                border: '1px solid',
                                borderColor: 'divider',
                                alignItems: 'center',
                                px: 1,
                                py: 0.8,
                                '&.Mui-selected': {
                                  bgcolor: 'rgba(11,122,117,0.12)',
                                  borderColor: 'primary.light',
                                },
                              }}
                            >
                              <Box
                                sx={{
                                  width: 34,
                                  height: 34,
                                  borderRadius: 1.2,
                                  background: 'linear-gradient(145deg, rgba(11,122,117,0.20), rgba(11,122,117,0.08))',
                                  border: '1px solid rgba(11,122,117,0.22)',
                                  display: 'grid',
                                  placeItems: 'center',
                                  color: 'primary.dark',
                                  fontSize: 13,
                                  fontWeight: 700,
                                  mr: 1,
                                  flexShrink: 0,
                                }}
                              >
                                {String(agent.name || '').slice(0, 1) || '?'}
                              </Box>
                              <Box sx={{ flex: 1, minWidth: 0 }}>
                                <Typography variant="body2" fontWeight={700} noWrap>
                                  {agent.name}
                                </Typography>
                                <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, mt: 0.25, minWidth: 0 }}>
                                  <Chip size="small" variant="outlined" label={agent.id} sx={{ height: 18, fontSize: 10 }} />
                                  <Typography variant="caption" color="text.secondary" noWrap sx={{ minWidth: 0 }}>
                                    {today.entertainment_activity || '未记录'}
                                  </Typography>
                                </Box>
                              </Box>
                              <Box
                                sx={{
                                  ml: 1,
                                  minWidth: 86,
                                  flexShrink: 0,
                                  borderRadius: 1.2,
                                  border: '1px solid',
                                  borderColor: 'divider',
                                  backgroundColor: 'rgba(255,255,255,0.86)',
                                  px: 0.8,
                                  py: 0.5,
                                }}
                              >
                                <Typography variant="caption" color="text.secondary" sx={{ display: 'block', lineHeight: 1.1 }}>
                                  分数
                                </Typography>
                                <Typography variant="body2" fontWeight={700} color="primary.dark" sx={{ lineHeight: 1.2 }}>
                                  {fmtNum(today.daily_score || today.score || 0, 1)}
                                </Typography>
                                <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.2, lineHeight: 1.1 }}>
                                  情绪 {fmtNum(today.mood, 3)}
                                </Typography>
                              </Box>
                            </ListItemButton>
                          )
                        })}
                      </List>
                    </Card>
                  </Box>

                  <Box sx={{ flex: 1, minWidth: 0, display: 'flex', minHeight: 0 }}>
                    <Card
                      variant="outlined"
                      sx={{
                        p: 1.25,
                        width: '100%',
                        display: 'flex',
                        flexDirection: 'column',
                        minHeight: 0,
                        borderRadius: 2,
                        background: 'linear-gradient(180deg, rgba(255,255,255,0.98) 0%, rgba(246,251,250,0.9) 100%)',
                      }}
                    >
                      {selectedAgent ? (
                        <>
                          <Box
                            sx={{
                              p: 1,
                              borderRadius: 1.5,
                              border: '1px solid',
                              borderColor: 'divider',
                              background: 'linear-gradient(145deg, rgba(11,122,117,0.10), rgba(255,255,255,0.95))',
                            }}
                          >
                            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 1 }}>
                              <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.8, minWidth: 0 }}>
                                <Typography variant="subtitle1" sx={{ fontWeight: 700 }} noWrap>
                                  {selectedAgent.name}
                                </Typography>
                                <Chip size="small" variant="outlined" label={selectedAgent.id} />
                              </Box>
                              <Chip size="small" variant="outlined" label={`活动 ${selectedToday.entertainment_activity || '未记录'}`} />
                            </Box>
                            <Grid container spacing={1} sx={{ mt: 0.2 }}>
                              <Grid item xs={4} sm={2}>
                                <Card variant="outlined" sx={{ p: 0.8 }}>
                                  <Typography variant="caption" color="text.secondary">分数</Typography>
                                  <Typography variant="body2" fontWeight={700} color="primary.dark">
                                    {fmtNum(selectedToday.daily_score || selectedToday.score || 0, 1)}
                                  </Typography>
                                </Card>
                              </Grid>
                              <Grid item xs={4} sm={2}>
                                <Card variant="outlined" sx={{ p: 0.8 }}>
                                  <Typography variant="caption" color="text.secondary">情绪</Typography>
                                  <Typography variant="body2" fontWeight={700}>
                                    {fmtNum(selectedToday.mood, 3)}
                                  </Typography>
                                </Card>
                              </Grid>
                              <Grid item xs={4} sm={2}>
                                <Card variant="outlined" sx={{ p: 0.8 }}>
                                  <Typography variant="caption" color="text.secondary">焦虑</Typography>
                                  <Typography variant="body2" fontWeight={700}>
                                    {fmtNum(selectedToday.anxiety_level, 3)}
                                  </Typography>
                                </Card>
                              </Grid>
                              <Grid item xs={4} sm={2}>
                                <Card variant="outlined" sx={{ p: 0.8 }}>
                                  <Typography variant="caption" color="text.secondary">学习时长</Typography>
                                  <Typography variant="body2" fontWeight={700}>
                                    {fmtNum(selectedToday.study_hours, 1)}h
                                  </Typography>
                                </Card>
                              </Grid>
                              <Grid item xs={4} sm={2}>
                                <Card variant="outlined" sx={{ p: 0.8 }}>
                                  <Typography variant="caption" color="text.secondary">睡眠</Typography>
                                  <Typography variant="body2" fontWeight={700}>
                                    {fmtNum(selectedToday.sleep_hours, 1)}h
                                  </Typography>
                                </Card>
                              </Grid>
                              <Grid item xs={4} sm={2}>
                                <Card variant="outlined" sx={{ p: 0.8, bgcolor: selectedToday.exam_difficulty ? 'warning.50' : undefined }}>
                                  <Typography variant="caption" color="text.secondary">难度</Typography>
                                  <Typography variant="body2" fontWeight={700}>
                                    {selectedToday.exam_difficulty === 'easy' ? '简单' : selectedToday.exam_difficulty === 'hard' ? '困难' : selectedToday.exam_difficulty || '--'}
                                  </Typography>
                                </Card>
                              </Grid>
                            </Grid>
                          </Box>

                          <ToggleButtonGroup
                            sx={{ mt: 1, width: '100%' }}
                            size="small"
                            value={detailMode}
                            exclusive
                            onChange={(_, v) => v && setDetailMode(v)}
                          >
                            <ToggleButton sx={{ flex: 1 }} value="overview">今日全字段</ToggleButton>
                            <ToggleButton sx={{ flex: 1 }} value="state">状态池快照</ToggleButton>
                            <ToggleButton sx={{ flex: 1 }} value="history">跨天记忆轨迹</ToggleButton>
                          </ToggleButtonGroup>

                          <Divider sx={{ my: 1 }} />

                          <Box sx={{ flex: 1, overflow: 'auto' }}>
                            {detailMode === 'overview' && (
                              <Grid container spacing={1}>
                                {todayEntries.map(([key, value]) => {
                                  const isDecision = key === 'decision'
                                  return (
                                  <Grid item xs={12} sm={isDecision ? 12 : 6} key={key}>
                                    <Card
                                      variant="outlined"
                                      sx={{
                                        p: 1,
                                        borderColor: isDecision ? 'primary.light' : 'divider',
                                        background: isDecision
                                          ? 'linear-gradient(160deg, rgba(11,122,117,0.10), rgba(255,255,255,0.98))'
                                          : undefined,
                                      }}
                                    >
                                      <Typography variant="caption" color="text.secondary">{labelForKey(key)}</Typography>
                                      <Typography
                                        variant={isDecision ? 'body1' : 'body2'}
                                        sx={{
                                          mt: 0.25,
                                          whiteSpace: 'pre-wrap',
                                          wordBreak: 'break-word',
                                          fontWeight: isDecision ? 600 : 400,
                                          lineHeight: isDecision ? 1.65 : 1.45,
                                        }}
                                      >
                                        {formatFieldValue(value)}
                                      </Typography>
                                    </Card>
                                  </Grid>
                                  )
                                })}
                              </Grid>
                            )}

                            {detailMode === 'state' && (
                              <Box
                                component="pre"
                                sx={{
                                  m: 0,
                                  p: 1,
                                  borderRadius: 1,
                                  border: '1px solid',
                                  borderColor: 'divider',
                                  bgcolor: 'background.default',
                                  fontSize: 12,
                                  lineHeight: 1.45,
                                  whiteSpace: 'pre-wrap',
                                  wordBreak: 'break-word',
                                }}
                              >
                                {JSON.stringify(localizedStateSnapshot, null, 2)}
                              </Box>
                            )}

                            {detailMode === 'history' && (
                              <TableContainer sx={{ maxHeight: '100%' }}>
                                <Table size="small" stickyHeader>
                                  <TableHead>
                                    <TableRow>
                                      <TableCell>天数</TableCell>
                                      <TableCell>日期</TableCell>
                                      <TableCell>分数</TableCell>
                                      <TableCell>情绪</TableCell>
                                      <TableCell>焦虑</TableCell>
                                      <TableCell>睡眠</TableCell>
                                      <TableCell>学习</TableCell>
                                      <TableCell>活动</TableCell>
                                      <TableCell>事件</TableCell>
                                    </TableRow>
                                  </TableHead>
                                  <TableBody>
                                    {memoryRows.map((row) => (
                                      <TableRow key={`${row.day}-${row.timeline}`}>
                                        <TableCell>{row.day}</TableCell>
                                        <TableCell>{row.date || '--'}</TableCell>
                                        <TableCell>{fmtNum(row.today?.daily_score || row.today?.score || 0, 1)}</TableCell>
                                        <TableCell>{fmtNum(row.today?.mood, 3)}</TableCell>
                                        <TableCell>{fmtNum(row.today?.anxiety_level, 3)}</TableCell>
                                        <TableCell>{fmtNum(row.today?.sleep_hours, 2)}</TableCell>
                                        <TableCell>{fmtNum(row.today?.study_hours, 2)}</TableCell>
                                        <TableCell>{row.today?.entertainment_activity || '--'}</TableCell>
                                        <TableCell>{row.event || '--'}</TableCell>
                                      </TableRow>
                                    ))}
                                  </TableBody>
                                </Table>
                              </TableContainer>
                            )}
                          </Box>
                        </>
                      ) : (
                        <Alert severity="info">当前天没有学生数据</Alert>
                      )}
                    </Card>
                  </Box>
                </Box>
              </>
            ) : (
              <Card
                variant="outlined"
                sx={{
                  flex: 1,
                  display: 'grid',
                  placeItems: 'center',
                  borderRadius: 2,
                  background: 'linear-gradient(180deg, rgba(255,255,255,0.98) 0%, rgba(246,251,250,0.9) 100%)',
                }}
              >
                <Box sx={{ textAlign: 'center', p: 2 }}>
                  <Typography variant="h6" sx={{ mb: 1 }}>请选择一个历史会话</Typography>
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
                    选择后即可在同一视图里按天回放，并查看每位学生完整记忆轨迹。
                  </Typography>
                  {isMobile && (
                    <Button variant="contained" onClick={() => setShowSessionList(true)}>
                      打开会话列表
                    </Button>
                  )}
                </Box>
              </Card>
            )}
          </Box>
        </Box>
      </DialogContent>
    </Dialog>
  )
}
