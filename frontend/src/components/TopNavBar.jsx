import { AppBar, Box, Button, FormControlLabel, Switch, Toolbar, Typography } from '@mui/material'

export function TopNavBar({ page, onChangePage, mode, onToggleMode, status, connected, onOpenDrawer }) {
  const tabs = [
    { key: 'overview', label: '概览' },
    { key: 'timeline', label: '时间线' },
    { key: 'replay', label: '回放' },
  ]
  const isRunning = status?.status === 'running'
  const isDoneA = status?.status === 'done_a'
  const isDoneAll = status?.status === 'done'

  return (
    <AppBar position="sticky" elevation={0} sx={{ bgcolor: '#fafaf8', borderBottom: '1px solid #e8e5e0', color: '#1a1a1a' }}>
      <Toolbar sx={{ gap: 2, minHeight: 56 }}>
        <Typography variant="h6" sx={{ fontWeight: 700, color: '#1a1a1a', mr: 2 }}>Had We Known</Typography>

        <Box sx={{ display: 'flex', gap: 1, flex: 1, justifyContent: 'center' }}>
          {tabs.map((t) => (
            <Button key={t.key} onClick={() => onChangePage(t.key)} sx={{
              borderRadius: 999, px: 2.5, py: 0.6, textTransform: 'none', fontWeight: 600,
              bgcolor: page === t.key ? '#1a1a1a' : 'transparent',
              color: page === t.key ? '#fff' : '#6b645c',
              '&:hover': { bgcolor: page === t.key ? '#1a1a1a' : '#f0efec' },
            }}>{t.label}</Button>
          ))}
        </Box>

        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <FormControlLabel control={<Switch checked={mode === 'professional'} onChange={onToggleMode} size="small" />}
            label={mode === 'professional' ? '专业' : '简化'} sx={{ mr: 1 }} />
          <Button variant="contained" size="small" onClick={onOpenDrawer}>打开控制台</Button>
          <Box sx={{ px: 1.2, py: 0.4, borderRadius: 999, fontSize: 12, fontWeight: 600,
            bgcolor: isRunning ? '#e8f5e9' : isDoneAll || isDoneA ? '#e3f2fd' : '#f5f5f5',
            color: isRunning ? '#2e7d32' : isDoneAll || isDoneA ? '#1565c0' : '#616161' }}>
            {isRunning ? `Timeline ${status?.timeline || '-'} · 运行中`
              : isDoneAll ? 'A/B 已完成' : isDoneA ? 'A 完成，待回溯' : '未启动'}
          </Box>
          <Box sx={{ px: 1, py: 0.3, borderRadius: 999, fontSize: 11,
            bgcolor: connected ? '#e8f5e9' : '#ffebee',
            color: connected ? '#2e7d32' : '#c62828' }}>
            {connected ? 'WS' : '断'}
          </Box>
        </Box>
      </Toolbar>
    </AppBar>
  )
}
