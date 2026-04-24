import { useEffect, useMemo, useRef, useState } from 'react'
import {
  Box, Paper, Card, Typography, Grid, LinearProgress, Chip,
  Accordion, AccordionSummary, AccordionDetails,
  TextField, Switch, FormControlLabel, FormControl, Select, MenuItem, InputLabel,
  Button, Alert, useMediaQuery, useTheme,
} from '@mui/material'
import ExpandMoreIcon from '@mui/icons-material/ExpandMore'
import { api } from '../api/client'
import { AgentCard } from '../components/AgentCard'
import { StudentDetailPanel } from '../components/StudentDetailPanel'

export function SimulationDashboard({ dayData, connected, status, settings, onSettingsChange, onSaveSettings, compact = false }) {
  const theme = useTheme()
  const isMobile = useMediaQuery(theme.breakpoints.down('sm'))
  const [simConfig, setSimConfig] = useState(null)
  const [selectedAgentId, setSelectedAgentId] = useState(null)
  const [settingsExpanded, setSettingsExpanded] = useState(true)
  const [llmExpanded, setLlmExpanded] = useState(false)
  const [logs, setLogs] = useState([])
  const [polledAgents, setPolledAgents] = useState([])
  const [rosterAgents, setRosterAgents] = useState([])
  const [latestSeq, setLatestSeq] = useState(0)
  const [logFilter, setLogFilter] = useState('all') // all, info, warn, error
  const [autoScroll, setAutoScroll] = useState(true)
  const latestSeqRef = useRef(0)
  const logEndRef = useRef(null)

  useEffect(() => {
    api.get('/simulation/config').then((r) => setSimConfig(r.data))
    api.get('/agents/roster').then((r) => {
      const rows = r.data || []
      setRosterAgents(rows)
    }).catch(() => {})
    api.get('/agents').then((r) => {
      const rows = r.data || []
      setPolledAgents(rows)
    }).catch(() => {})
  }, [])

  useEffect(() => {
    let alive = true
    let timer = null

    const pullAgents = () => {
      api.get('/agents').then((r) => {
        if (!alive) return
        const rows = r.data || []
        setPolledAgents(rows)
      }).catch(() => {})
    }

    const shouldPollAgents = (!connected && (status?.status === 'running' || status?.status === 'paused')) || !dayData?.agents?.length
    if (shouldPollAgents) {
      pullAgents()
      timer = setInterval(pullAgents, status?.status === 'running' ? 4000 : 8000)
    }

    return () => {
      alive = false
      if (timer) clearInterval(timer)
    }
  }, [connected, status?.status, dayData?.agents?.length])

  const wsAgents = dayData?.agents || []
  const wsDay = Number(dayData?.day ?? wsAgents[0]?.day ?? -1)
  const pollDay = Number(polledAgents[0]?.day ?? -1)
  const wsFresh = wsAgents.length && wsDay >= pollDay
  const liveAgents = wsFresh ? wsAgents : polledAgents
  const agents = useMemo(() => {
    const baseAgents = rosterAgents.length ? rosterAgents : liveAgents
    const liveAgentById = new Map(liveAgents.map((agent) => [agent.id, agent]))
    return baseAgents.map((agent) => ({
      ...agent,
      ...(liveAgentById.get(agent.id) || {}),
    }))
  }, [rosterAgents, liveAgents])
  const displayAgents = agents
  const liveDay = Math.max(
    wsDay,
    Number(status?.current_day ?? 0),
    pollDay,
  )
  const totalDays = status?.total_days ?? 365
  const pct = Math.round((liveDay / Math.max(1, totalDays)) * 100)
  const selectedAgent = useMemo(() => agents.find((a) => a.id === selectedAgentId) || null, [agents, selectedAgentId])
  const selectedBaseAgent = useMemo(
    () => rosterAgents.find((a) => a.id === selectedAgentId) || selectedAgent || null,
    [rosterAgents, selectedAgent, selectedAgentId],
  )
  const isRunning = status?.status === 'running' || status?.status === 'paused'
  const dashboardStats = useMemo(() => {
    if (!agents.length) return { avgScore: 0, avgMood: 0, avgDelta: 0, abnormalCount: 0, caughtCount: 0, highDeltaCount: 0 }
    return {
      avgScore: agents.reduce((s, a) => s + Number(a.score || 0), 0) / agents.length,
      avgMood: agents.reduce((s, a) => s + Number(a.mood || 0), 0) / agents.length,
      avgDelta: agents.reduce((s, a) => s + Number(a.score_delta || 0), 0) / agents.length,
      abnormalCount: agents.filter(a => a.cheating_result).length,
      caughtCount: agents.filter(a => a.cheating_result?.was_caught).length,
      highDeltaCount: agents.filter(a => a.score_delta >= 10).length,
    }
  }, [agents])
  const { avgScore, avgMood, avgDelta, abnormalCount, caughtCount, highDeltaCount } = dashboardStats

  useEffect(() => {
    if (isRunning) setSettingsExpanded(false)
  }, [isRunning])

  useEffect(() => {
    latestSeqRef.current = latestSeq
  }, [latestSeq])

  useEffect(() => {
    let timer = null
    let alive = true

    const pull = () => {
      api.get('/simulation/logs', { params: { since: latestSeqRef.current, limit: 80 } }).then((r) => {
        if (!alive) return
        const nextLogs = r.data?.logs || []
        const seq = Number(r.data?.latest_seq || latestSeqRef.current)
        if (nextLogs.length > 0) {
          setLogs((prev) => [...prev, ...nextLogs].slice(-100))
        }
        setLatestSeq(seq)
      }).catch(() => {})
    }

    pull()
    timer = setInterval(pull, 4000)
    return () => {
      alive = false
      if (timer) clearInterval(timer)
    }
  }, [])

  useEffect(() => {
    if (autoScroll && logEndRef.current) {
      logEndRef.current.scrollIntoView({ behavior: 'auto' })
    }
  }, [logs, autoScroll])

  const handleLLMSettingsChange = (key, value) => {
    onSettingsChange('llm_request', {
      ...settings.llm_request,
      [key]: value,
    })
  }

  const clearLogs = () => {
    setLogs([])
  }

  const closeDetail = () => {
    setSelectedAgentId(null)
  }

  const filteredLogs = useMemo(() => logs.filter(log => {
    if (logFilter === 'all') return true
    return log.level === logFilter
  }), [logs, logFilter])

  const progressHint = `当前进度：Timeline ${dayData?.timeline || status?.timeline || '-'} · Day ${liveDay}/${totalDays} · WS ${connected ? '连接中' : '断开'}`

  return (
    <Box sx={{ maxWidth: 1240, mx: 'auto', p: { xs: '10px 8px', sm: '16px 18px' } }}>
      <Paper
        sx={{
          p: { xs: 1.5, sm: 2.2 },
          mb: 1.75,
          background: 'linear-gradient(120deg, rgba(11,122,117,0.10), rgba(255,255,255,0.95) 45%, rgba(231,111,81,0.10))',
        }}
      >
        <Box
          sx={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: { xs: 'stretch', sm: 'flex-start' },
            flexDirection: { xs: 'column', sm: 'row' },
            gap: { xs: 1, sm: 0 },
          }}
        >
          <Box>
            <Typography variant="subtitle1">
              Timeline {dayData?.timeline || status?.timeline || '-'} — 实时模拟
            </Typography>
            <Box sx={{ mt: 0.5, display: 'flex', gap: 1, alignItems: 'center', flexWrap: 'wrap' }}>
              <Chip label={`今日事件：${dayData?.event || '常规学习日'}`} size="small" color="warning" variant="outlined" />
              {dayData?.events?.[0] && (
                <Chip label={`校园：${dayData.events[0].replace(/【|】/g, '').slice(0, 12)}`} size="small" color="info" variant="outlined" />
              )}
              <Chip label={connected ? 'WS 实时连接中' : 'WS 断开'} size="small" variant="outlined" />
            </Box>
          </Box>
          <Typography variant="body2" color="text.secondary" sx={{ textAlign: { xs: 'left', sm: 'right' } }}>
            Day {liveDay} / {totalDays} · {pct}%
          </Typography>
        </Box>
        <LinearProgress variant="determinate" value={pct} sx={{ mt: 1.2, height: 8, borderRadius: 999 }} />
      </Paper>

      <Grid container spacing={1.5} sx={{ mb: 1.75 }}>
        <Grid item xs={6} sm={3} md={2}>
          <Card sx={{ p: 1.25, background: 'linear-gradient(180deg, #FFFFFF 0%, #F4FAF8 100%)', height: '100%' }}>
            <Typography variant="caption" color="text.secondary">参与人数</Typography>
            <Typography variant="h5">{agents.length || status?.total_agents || 0}</Typography>
            <Typography variant="caption" color="text.secondary">学生</Typography>
          </Card>
        </Grid>
        <Grid item xs={6} sm={3} md={2}>
          <Card sx={{ p: 1.25, background: 'linear-gradient(180deg, #FFFFFF 0%, #F5FAFF 100%)', height: '100%' }}>
            <Typography variant="caption" color="text.secondary">平均分数</Typography>
            <Typography variant="h5">{avgScore.toFixed(0)}</Typography>
            <Typography variant="caption" color={avgDelta >= 0 ? 'success.main' : 'error.main'}>
              {avgDelta >= 0 ? '+' : ''}{avgDelta.toFixed(1)}
            </Typography>
          </Card>
        </Grid>
        <Grid item xs={6} sm={3} md={2}>
          <Card sx={{ p: 1.25, background: 'linear-gradient(180deg, #FFFFFF 0%, #F8F7FF 100%)', height: '100%' }}>
            <Typography variant="caption" color="text.secondary">平均情绪</Typography>
            <Typography variant="h5">{avgMood.toFixed(2)}</Typography>
            <Typography variant="caption" color="text.secondary">稳定度</Typography>
          </Card>
        </Grid>
        <Grid item xs={6} sm={3} md={2}>
          <Card sx={{ p: 1.25, background: 'linear-gradient(180deg, #FFFFFF 0%, #FFF0F0 100%)', height: '100%' }}>
            <Typography variant="caption" color="text.secondary">今日异常</Typography>
            <Typography variant="h5">{abnormalCount}</Typography>
            <Typography variant="caption" color="text.secondary">
              {caughtCount}作弊 {highDeltaCount}超常
            </Typography>
          </Card>
        </Grid>
        <Grid item xs={6} sm={3} md={2}>
          <Card sx={{ p: 1.25, background: 'linear-gradient(180deg, #FFFFFF 0%, #F0F8FF 100%)', height: '100%' }}>
            <Typography variant="caption" color="text.secondary">当前天数</Typography>
            <Typography variant="h5">{liveDay}</Typography>
            <Typography variant="caption" color="text.secondary">/ {totalDays}天</Typography>
          </Card>
        </Grid>
        <Grid item xs={6} sm={3} md={2}>
          <Card sx={{ p: 1.25, background: 'linear-gradient(180deg, #FFFFFF 0%, #F8FFF0 100%)', height: '100%' }}>
            <Typography variant="caption" color="text.secondary">模拟状态</Typography>
            <Typography variant="h5" color={isRunning ? 'success.main' : 'text.secondary'}>
              {isRunning ? '运行中' : '待启动'}
            </Typography>
            <Typography variant="caption" color="text.secondary">{pct}%进度</Typography>
          </Card>
        </Grid>
      </Grid>

      {!compact && (
      <Paper sx={{ mb: 1.5 }}>
        <Accordion expanded={settingsExpanded} onChange={(e, v) => setSettingsExpanded(v)}>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography>开跑前参数设置</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Grid container spacing={1.5}>
              <Grid item xs={12} sm={6} md={4}>
                <TextField label="开始日期" size="small" fullWidth value={settings.start_date} onChange={(e) => onSettingsChange('start_date', e.target.value)} disabled={isRunning} />
              </Grid>
              <Grid item xs={12} sm={6} md={4}>
                <TextField label="开始天数" type="number" size="small" fullWidth value={settings.start_day} onChange={(e) => onSettingsChange('start_day', e.target.value)} disabled={isRunning} />
              </Grid>
              <Grid item xs={12} sm={6} md={4}>
                <TextField label="结束天数" type="number" size="small" fullWidth value={settings.end_day} onChange={(e) => onSettingsChange('end_day', e.target.value)} disabled={isRunning} />
              </Grid>
              <Grid item xs={12} sm={6} md={4}>
                <TextField label="回溯天数" type="number" size="small" fullWidth value={settings.rewind_day} onChange={(e) => onSettingsChange('rewind_day', e.target.value)} disabled={isRunning} />
              </Grid>
              <Grid item xs={12} sm={6} md={4}>
                <TextField label="请求间隔（秒）" type="number" inputProps={{ step: 0.1 }} size="small" fullWidth value={settings.request_interval_seconds} onChange={(e) => onSettingsChange('request_interval_seconds', e.target.value)} disabled={isRunning} />
              </Grid>
              <Grid item xs={12} sm={6} md={4}>
                <TextField label="随机种子" type="number" size="small" fullWidth value={settings.rng_seed} onChange={(e) => onSettingsChange('rng_seed', e.target.value)} disabled={isRunning} />
              </Grid>
            </Grid>
          </AccordionDetails>
        </Accordion>

        <Accordion expanded={llmExpanded} onChange={(e, v) => setLlmExpanded(v)}>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography>LLM 性能优化</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Grid container spacing={1.5}>
              <Grid item xs={12} sm={6} md={4}>
                <TextField label="最大并发数" type="number" size="small" fullWidth inputProps={{ min: 1, max: 32 }} value={settings.llm_request?.max_concurrency ?? 8} onChange={(e) => handleLLMSettingsChange('max_concurrency', Number(e.target.value))} disabled={isRunning} />
              </Grid>
              <Grid item xs={12} sm={6} md={4}>
                <TextField label="重试次数" type="number" size="small" fullWidth inputProps={{ min: 0, max: 10 }} value={settings.llm_request?.max_retries ?? 3} onChange={(e) => handleLLMSettingsChange('max_retries', Number(e.target.value))} disabled={isRunning} />
              </Grid>
              <Grid item xs={12} sm={6} md={4}>
                <TextField label="初始退避(秒)" type="number" size="small" fullWidth inputProps={{ step: 0.1, min: 0.1, max: 5 }} value={settings.llm_request?.retry_base_seconds ?? 0.5} onChange={(e) => handleLLMSettingsChange('retry_base_seconds', Number(e.target.value))} disabled={isRunning} />
              </Grid>
              <Grid item xs={12} sm={6} md={4}>
                <TextField label="最大退避(秒)" type="number" size="small" fullWidth inputProps={{ step: 0.5, min: 1, max: 30 }} value={settings.llm_request?.retry_max_seconds ?? 4.0} onChange={(e) => handleLLMSettingsChange('retry_max_seconds', Number(e.target.value))} disabled={isRunning} />
              </Grid>
              <Grid item xs={12} sm={6}>
                <FormControlLabel control={<Switch checked={settings.llm_request?.enable_response_cache ?? true} onChange={(e) => handleLLMSettingsChange('enable_response_cache', e.target.checked)} disabled={isRunning} />} label="启用响应缓存" />
              </Grid>
              <Grid item xs={12} sm={6} md={4}>
                <TextField label="缓存条目数" type="number" size="small" fullWidth inputProps={{ min: 100, max: 10000 }} value={settings.llm_request?.cache_max_entries ?? 1000} onChange={(e) => handleLLMSettingsChange('cache_max_entries', Number(e.target.value))} disabled={isRunning} />
              </Grid>
              <Grid item xs={12}>
                <FormControlLabel control={<Switch checked={settings.llm_request?.cache_semantic_key ?? true} onChange={(e) => handleLLMSettingsChange('cache_semantic_key', e.target.checked)} disabled={isRunning} />} label="语义化缓存键（忽略分数/情绪微小变化，大幅提升缓存命中率）" />
              </Grid>
              <Grid item xs={12}>
                <FormControlLabel control={<Switch checked={settings.llm_request?.enable_batch_requests ?? false} onChange={(e) => handleLLMSettingsChange('enable_batch_requests', e.target.checked)} disabled={isRunning} />} label="启用批量请求（实验性功能：将多个 prompt 合并到一次 API 请求中，可能提升速度）" />
              </Grid>
              <Grid item xs={12} sm={6} md={4}>
                <TextField label="每批请求数" type="number" size="small" fullWidth inputProps={{ min: 2, max: 16 }} value={settings.llm_request?.batch_size ?? 4} onChange={(e) => handleLLMSettingsChange('batch_size', Number(e.target.value))} disabled={isRunning || !settings.llm_request?.enable_batch_requests} />
              </Grid>
              <Grid item xs={12} sm={6} md={4}>
                <FormControl size="small" fullWidth disabled={isRunning || !settings.llm_request?.enable_batch_requests}>
                  <InputLabel>批量格式</InputLabel>
                  <Select value={settings.llm_request?.batch_format ?? 'json'} label="批量格式" onChange={(e) => handleLLMSettingsChange('batch_format', e.target.value)}>
                    <MenuItem value="json">JSON 数组（推荐）</MenuItem>
                    <MenuItem value="separator">分隔线</MenuItem>
                  </Select>
                </FormControl>
              </Grid>
            </Grid>
          </AccordionDetails>
        </Accordion>

        <Box sx={{ px: 2, pb: 1 }}>
          <Alert severity="info" sx={{ mb: 1 }}>
            {isRunning ? '模拟运行中，参数已锁定；停止后可修改。' : '参数在启动 Timeline A 前生效。'} 当前配置: 请求模式={simConfig?.llm_request?.request_type || '--'} 模型={simConfig?.llm_request?.model || '--'}
          </Alert>
          <Box sx={{ display: 'flex', gap: 1 }}>
            <Button variant="contained" size="small" onClick={onSaveSettings}>💾 保存参数</Button>
            <Button
              variant="outlined"
              size="small"
              onClick={() => {
                const name = prompt('输入会话名称（可选）：', `manual_save_${new Date().toLocaleDateString('zh-CN')}`)
                if (name !== null) {
                  api.post('/simulation/sessions/save-current', { name }).then(() => {
                    alert('会话已保存！')
                  }).catch(err => {
                    alert('保存失败: ' + (err.message || '未知错误'))
                  })
                }
              }}
            >
              📦 保存会话
            </Button>
          </Box>
        </Box>
      </Paper>
      )}

      <Grid container spacing={1} sx={{ mb: 1.75 }}>
        {displayAgents.map((a) => (
          <Grid item xs={6} sm={4} md={3} lg={2} key={a.id}>
            <AgentCard
              agent={a}
              selected={a.id === selectedAgentId}
              onClick={() => setSelectedAgentId(a.id)}
            />
          </Grid>
        ))}
      </Grid>

      {!compact && (
      <Paper sx={{ p: { xs: 1.25, sm: 2 } }}>
        <Box
          sx={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: { xs: 'stretch', sm: 'center' },
            mb: 1,
            flexWrap: 'wrap',
            gap: 1,
            flexDirection: { xs: 'column', sm: 'row' },
          }}
        >
          <Typography variant="subtitle1">运行日志</Typography>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.25, flexWrap: 'wrap', justifyContent: { xs: 'flex-start', sm: 'flex-end' } }}>
            <FormControl size="small">
              <Select value={logFilter} onChange={(e) => setLogFilter(e.target.value)}>
                <MenuItem value="all">全部</MenuItem>
                <MenuItem value="info">信息</MenuItem>
                <MenuItem value="warn">警告</MenuItem>
                <MenuItem value="error">错误</MenuItem>
              </Select>
            </FormControl>
            <FormControlLabel control={<Switch size="small" checked={autoScroll} onChange={(e) => setAutoScroll(e.target.checked)} />} label="自动滚动" sx={{ mr: 0 }} />
            <Button variant="outlined" size="small" onClick={clearLogs}>清空</Button>
            <Chip label={progressHint} size="small" variant="outlined" />
          </Box>
        </Box>
        <Box sx={{ maxHeight: { xs: 220, sm: 280 }, overflow: 'auto', border: 1, borderColor: 'divider', borderRadius: 1.5, bgcolor: 'rgba(245, 250, 249, 0.85)' }}>
          {filteredLogs.length === 0 ? (
            <Typography variant="body2" color="text.secondary" sx={{ p: 2, textAlign: 'center' }}>
              暂无日志，启动模拟后会实时显示执行进度。
            </Typography>
          ) : null}
          {filteredLogs.map((log) => (
            <Box
              key={log.seq}
              sx={{
                display: 'grid',
                gridTemplateColumns: isMobile ? '1fr' : '50px 1fr auto',
                px: 1,
                py: 0.25,
                fontSize: isMobile ? 11 : 12,
                fontFamily: 'monospace',
                bgcolor: log.level === 'warn' ? 'warning.50' : log.level === 'error' ? 'error.50' : 'transparent',
              }}
            >
              <span>#{log.seq}</span>
              <span>{log.message}</span>
              <span>
                {log.timeline ? `T=${log.timeline}` : ''}
                {log.day !== null && log.day !== undefined ? ` Day=${log.day}` : ''}
                {log.agents ? ` agents=${log.agents}` : ''}
                {log.llm_calls_delta ? ` llm+${log.llm_calls_delta}` : ''}
                {log.llm_calls_total ? ` llm_total=${log.llm_calls_total}` : ''}
                {log.event ? ` event=${log.event}` : ''}
              </span>
            </Box>
          ))}
          <div ref={logEndRef} />
        </Box>
      </Paper>
      )}

      <StudentDetailPanel
        open={Boolean(selectedAgent || selectedBaseAgent)}
        agent={selectedAgent || selectedBaseAgent}
        baseAgent={selectedBaseAgent}
        timelineRows={[]}
        simConfig={simConfig}
        onClose={closeDetail}
      />
    </Box>
  )
}
