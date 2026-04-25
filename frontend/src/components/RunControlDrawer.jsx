import { Box, Button, Drawer, FormControl, MenuItem, Paper, Select, TextField, Typography } from '@mui/material'
import { useEffect, useState } from 'react'
import { simulationApi } from '../api/client'
import { theme } from '../theme'

const t = theme.color

export function RunControlDrawer({
  open, onClose, status, settings, onSettingsChange, onSaveSettings,
  onStart, onPause, onResume, onStop, onRollback, onSnapshot,
  speed, onSpeedChange, onSave, llmStatus, onOpenLogs,
  autoRunB, onToggleAutoRunB,
}) {

  const isRunning = status?.status === 'running'
  const isPaused = status?.status === 'paused'
  const isDoneA = status?.status === 'done_a'
  const isDoneAll = status?.status === 'done'
  const canStart = !isRunning && !isPaused
  const canPause = isRunning
  const canResume = isPaused
  const canStop = isRunning || isPaused
  const canRollback = isDoneA
  const canSnapshot = isRunning || isPaused || isDoneA

  const [logsExpanded, setLogsExpanded] = useState(false)
  const [recentLogs, setRecentLogs] = useState([])

  useEffect(() => {
    if (!open) return
    simulationApi.getLogs({ since: 0, limit: 10 }).then((r) => setRecentLogs(r.data || [])).catch(() => {})
  }, [open])

  const llmErrors = llmStatus?.errors ?? 0
  const llmCacheUsed = llmStatus?.cache_used ?? 0
  const llmCacheMax = llmStatus?.cache_max ?? 100
  const llmRequests = llmStatus?.total_requests ?? 0
  const llmAvgLatency = llmStatus?.avg_latency ?? '-'

  const Section = ({ title, children }) => (
    <Box>
      <Typography variant="caption" sx={{ display: 'block', mb: 1.5, color: t.textMuted, fontWeight: 600, letterSpacing: '0.03em', textTransform: 'uppercase', fontSize: 11 }}>{title}</Typography>
      {children}
    </Box>
  )

  const Btn = ({ children, ...props }) => (
    <Button size="small" sx={{ borderRadius: 2, textTransform: 'none', fontWeight: 600, fontSize: 13, px: 1.8, ...props.sx }} {...props}>{children}</Button>
  )

  return (
    <Drawer anchor="right" open={open} onClose={onClose} PaperProps={{ sx: { width: 380, bgcolor: t.canvas, py: 0 } }}>
      <Box sx={{ p: 3, display: 'flex', flexDirection: 'column', gap: 3, height: '100%', overflowY: 'auto' }}>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <Typography variant="h6" sx={{ fontWeight: 700, color: t.text, fontSize: 18 }}>控制台</Typography>
          <Button onClick={onClose} sx={{ minWidth: 0, p: 0.5, color: t.textMuted, fontSize: 20 }}>✕</Button>
        </Box>

        <Section title="状态">
          <Paper sx={{ p: 2.5, borderRadius: 3, border: `1px solid ${t.border}`, bgcolor: t.surface, boxShadow: '0 2px 8px rgba(28,26,23,0.04)' }}>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <Typography sx={{ fontWeight: 700, color: t.text, fontSize: 15 }}>Timeline {status?.timeline || 'A'}</Typography>
              <Box sx={{ px: 1.5, py: 0.4, borderRadius: 999, fontSize: 11, fontWeight: 600, bgcolor: isRunning ? '#e8f5e9' : isDoneAll ? '#e3f2fd' : '#f0efec', color: isRunning ? '#2e7d32' : isDoneAll ? '#1565c0' : t.textMuted }}>
                {isRunning ? '运行中' : isPaused ? '已暂停' : isDoneAll ? '已完成' : isDoneA ? 'A 完成' : '空闲'}
              </Box>
            </Box>
            <Typography sx={{ color: t.textMuted, fontSize: 13, mt: 0.5 }}>Day {status?.current_day || 0} / {status?.total_days || 365}</Typography>
          </Paper>
        </Section>

        <Section title="操作">
          <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
            <Btn variant="contained" disabled={!canStart} onClick={onStart} sx={{ bgcolor: t.text, '&:hover': { bgcolor: '#333' }, color: '#fff' }}>▶ 启动</Btn>
            <Btn variant="outlined" disabled={!canPause} onClick={onPause}>⏸ 暂停</Btn>
            <Btn variant="outlined" disabled={!canResume} onClick={onResume}>⏯ 恢复</Btn>
            <Btn variant="outlined" disabled={!canStop} onClick={onStop} sx={{ borderColor: t.danger, color: t.danger }}>⏹ 停止</Btn>
            <Btn variant="outlined" disabled={!canRollback} onClick={onRollback}>⏪ 回溯</Btn>
            <Btn variant="outlined" disabled={!canSnapshot} onClick={onSnapshot}>📸 快照</Btn>
          </Box>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mt: 1.5 }}>
            <Typography sx={{ color: t.textMuted, fontSize: 13 }}>速度</Typography>
            <FormControl size="small" sx={{ minWidth: 100 }}>
              <Select value={speed} onChange={(e) => onSpeedChange(e.target.value)} disabled={!isRunning && !isPaused}
                sx={{ borderRadius: 2, fontSize: 13, bgcolor: t.surface, '& fieldset': { borderColor: t.border } }}>
                <MenuItem value="normal">正常</MenuItem>
                <MenuItem value="fast">加速</MenuItem>
                <MenuItem value="max">最快</MenuItem>
              </Select>
            </FormControl>
          </Box>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mt: 1 }}>
            <Box
              onClick={onToggleAutoRunB}
              sx={{
                width: 36, height: 20, borderRadius: 10, cursor: 'pointer', position: 'relative',
                bgcolor: autoRunB ? '#2e7d32' : '#ccc', transition: 'background 0.2s',
              }}
            >
              <Box sx={{
                width: 16, height: 16, borderRadius: '50%', bgcolor: '#fff', position: 'absolute', top: 2,
                transition: 'left 0.2s', left: autoRunB ? 18 : 2,
              }} />
            </Box>
            <Typography sx={{ color: t.textMuted, fontSize: 12 }}>A 完成后自动运行 B</Typography>
          </Box>
        </Section>

        <Section title="保存">
          <Btn variant="outlined" onClick={onSave} sx={{ width: '100%' }}>💾 保存当前模拟</Btn>
        </Section>

        <Section title="LLM 状态">
          <Paper sx={{ p: 2, borderRadius: 3, border: `1px solid ${t.border}`, bgcolor: t.surface }}>
            <Typography sx={{ fontSize: 13 }}>🔌 已连接</Typography>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mt: 0.5, fontSize: 12, color: t.textMuted }}>
              <span>错误: {llmErrors}</span>
              <span>缓存: {llmCacheUsed}/{llmCacheMax}</span>
            </Box>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mt: 0.3, fontSize: 12, color: t.textMuted }}>
              <span>请求: {llmRequests}</span>
              <span>平均延迟: {llmAvgLatency}</span>
            </Box>
          </Paper>
        </Section>

        <Section title="参数">
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
            {[
              { key: 'start_day', label: '起始天', default: settings?.start_day ?? 0 },
              { key: 'end_day', label: '结束天', default: settings?.end_day ?? 10 },
              { key: 'rewind_day', label: '回溯天', default: settings?.rewind_day ?? 5 },
              { key: 'request_interval_seconds', label: '间隔(秒)', default: settings?.request_interval_seconds ?? 0 },
              { key: 'rng_seed', label: '随机种子', default: settings?.rng_seed ?? '' },
            ].map((f) => (
              <TextField key={f.key} size="small" label={f.label} type="text" inputMode="numeric"
                defaultValue={f.default}
                onBlur={(e) => {
                  const cleaned = e.target.value.replace(/[^0-9.-]/g, '')
                  if (f.key === 'rng_seed') {
                    onSettingsChange(f.key, cleaned === '' ? '' : Number(cleaned))
                  } else {
                    onSettingsChange(f.key, cleaned === '' ? 0 : Number(cleaned))
                  }
                }}
                sx={{ '& .MuiOutlinedInput-root': { borderRadius: 2, bgcolor: t.surface }, '& .MuiInputLabel-root': { color: t.textMuted } }} />
            ))}
          </Box>
        </Section>

        <Section title="运行日志">
          <Box>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 1, cursor: 'pointer' }} onClick={() => setLogsExpanded((v) => !v)}>
              <Typography sx={{ color: t.textMuted, fontSize: 12 }}>{logsExpanded ? '收起' : '展开'}日志</Typography>
              <Typography sx={{ color: t.textMuted, fontSize: 14 }}>{logsExpanded ? '−' : '+'}</Typography>
            </Box>
            {logsExpanded && (
              <Box sx={{ maxHeight: 150, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 0.3 }}>
                {(recentLogs.length > 0 ? recentLogs : []).map((log, i) => (
                  <Box key={i} sx={{ display: 'flex', gap: 1, fontSize: 11, color: t.textMuted }}>
                    <Typography sx={{ fontFamily: 'monospace', minWidth: 24 }}>{log.day ?? '-'}</Typography>
                    <Typography sx={{
                      fontWeight: 600, fontSize: 10, minWidth: 36,
                      color: log.level === 'error' ? '#c9554d' : log.level === 'warn' ? '#b98538' : '#6b645c',
                    }}>{(log.level || 'INFO').toUpperCase()}</Typography>
                    <Typography sx={{ flex: 1, lineHeight: 1.3, color: '#1a1a1a' }}>{log.message || ''}</Typography>
                  </Box>
                ))}
                <Button size="small" onClick={onOpenLogs} sx={{ mt: 0.5, fontSize: 11, textTransform: 'none', color: '#d97757' }}>
                  查看全部日志 →
                </Button>
              </Box>
            )}
          </Box>
        </Section>

        <Box sx={{ display: 'flex', gap: 1.5, mt: 'auto' }}>
          <Btn variant="outlined" onClick={onSaveSettings} sx={{ flex: 1 }}>保存参数</Btn>
          <Btn variant="contained" onClick={() => { onSaveSettings(); onStart() }}
            sx={{ flex: 1, bgcolor: t.text, '&:hover': { bgcolor: '#333' }, color: '#fff' }}>保存并启动</Btn>
        </Box>
      </Box>
    </Drawer>
  )
}
