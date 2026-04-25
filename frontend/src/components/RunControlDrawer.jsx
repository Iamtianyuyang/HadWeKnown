import { Box, Button, Drawer, Paper, TextField, Typography } from '@mui/material'

export function RunControlDrawer({ open, onClose, status, settings, onSettingsChange, onSaveSettings, onStart, onPause, onResume, onStop, onRollback, onSnapshot, speed, onSpeedChange }) {
  const isRunning = status?.status === 'running'
  const isPaused = status?.status === 'paused'
  const isDoneA = status?.status === 'done_a'
  const canStart = !isRunning && !isPaused
  const canPause = isRunning
  const canResume = isPaused
  const canStop = isRunning || isPaused
  const canRollback = isDoneA
  const canSnapshot = isRunning || isPaused || isDoneA

  return (
    <Drawer anchor="right" open={open} onClose={onClose} PaperProps={{ sx: { width: 380, p: 2, display: 'flex', flexDirection: 'column', gap: 2 } }}>
      <Typography variant="h6" sx={{ fontWeight: 700 }}>运行控制台</Typography>

      <Paper sx={{ p: 2, bgcolor: '#fafaf8' }}>
        <Typography variant="body2" sx={{ fontWeight: 600 }}>Timeline {status?.timeline || 'A'} · Day {status?.current_day || 0}</Typography>
        <Typography variant="caption" sx={{ color: '#6b645c' }}>{status?.status || 'idle'}</Typography>
      </Paper>

      <Box>
        <Typography variant="subtitle2" sx={{ mb: 1 }}>快速操作</Typography>
        <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
          <Button size="small" variant="contained" disabled={!canStart} onClick={onStart}>▶ 启动</Button>
          <Button size="small" disabled={!canPause} onClick={onPause}>⏸ 暂停</Button>
          <Button size="small" disabled={!canResume} onClick={onResume}>⏯ 恢复</Button>
          <Button size="small" color="error" disabled={!canStop} onClick={onStop}>⏹ 停止</Button>
          <Button size="small" disabled={!canRollback} onClick={onRollback}>⏪ 回溯</Button>
          <Button size="small" disabled={!canSnapshot} onClick={onSnapshot}>📸 快照</Button>
        </Box>
        <Box sx={{ mt: 1, display: 'flex', alignItems: 'center', gap: 1 }}>
          <Typography variant="body2">速度:</Typography>
          <select value={speed} onChange={(e) => onSpeedChange(e.target.value)} disabled={!isRunning && !isPaused}>
            <option value="normal">正常</option>
            <option value="fast">加速</option>
            <option value="max">最快</option>
          </select>
        </Box>
      </Box>

      <Box>
        <Typography variant="subtitle2" sx={{ mb: 1 }}>运行参数</Typography>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
          <TextField size="small" label="起始天" type="number" value={settings?.start_day ?? 0} onChange={(e) => onSettingsChange('start_day', Number(e.target.value))} />
          <TextField size="small" label="结束天" type="number" value={settings?.end_day ?? 10} onChange={(e) => onSettingsChange('end_day', Number(e.target.value))} />
          <TextField size="small" label="回溯天" type="number" value={settings?.rewind_day ?? 5} onChange={(e) => onSettingsChange('rewind_day', Number(e.target.value))} />
          <TextField size="small" label="间隔(秒)" type="number" value={settings?.request_interval_seconds ?? 0} onChange={(e) => onSettingsChange('request_interval_seconds', Number(e.target.value))} />
          <TextField size="small" label="随机种子" type="number" value={settings?.rng_seed ?? ''} onChange={(e) => onSettingsChange('rng_seed', e.target.value === '' ? '' : Number(e.target.value))} />
        </Box>
      </Box>

      <Box sx={{ display: 'flex', gap: 1 }}>
        <Button variant="outlined" onClick={onSaveSettings}>保存参数</Button>
        <Button variant="contained" onClick={() => { onSaveSettings(); onStart(); }}>保存并启动</Button>
      </Box>
    </Drawer>
  )
}
