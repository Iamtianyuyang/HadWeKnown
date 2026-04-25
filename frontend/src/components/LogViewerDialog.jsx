import { useEffect, useState } from 'react'

import { Box, Chip, Dialog, DialogContent, DialogTitle, FormControl, IconButton, InputAdornment, MenuItem, Select, TextField, Typography } from '@mui/material'

import CloseIcon from '@mui/icons-material/Close'
import SearchIcon from '@mui/icons-material/Search'

import { simulationApi } from '../api/client'

const LEVEL_COLORS = {
  ERROR: '#d32f2f',
  WARN: '#ed6c02',
  INFO: '#2e7d32',
}

export function LogViewerDialog({ open, onClose }) {
  const [logs, setLogs] = useState([])
  const [search, setSearch] = useState('')
  const [level, setLevel] = useState('ALL')
  const [timeline, setTimeline] = useState('ALL')

  useEffect(() => {
    if (!open) return
    const fetch = () => {
      simulationApi.getLogs({ since: 0, limit: 200 }).then((r) => setLogs(r.data || [])).catch(() => {})
    }
    fetch()
    const timer = setInterval(fetch, 3000)
    return () => clearInterval(timer)
  }, [open])

  const filtered = (Array.isArray(logs) ? logs : []).filter((log) => {
    if (level !== 'ALL' && (log.level || 'INFO').toUpperCase() !== level) return false
    if (timeline !== 'ALL' && (log.timeline || '').toUpperCase() !== timeline) return false
    if (search && !(log.message || '').toLowerCase().includes(search.toLowerCase())) return false
    return true
  })

  return (
    <Dialog open={open} onClose={onClose} maxWidth={false} fullWidth
      PaperProps={{ sx: { width: 750, maxWidth: '90vw', height: 550, maxHeight: '80vh', borderRadius: 3 } }}
    >
      <DialogTitle sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', pb: 1 }}>
        <Typography variant="h6" sx={{ fontWeight: 700 }}>运行日志</Typography>
        <IconButton onClick={onClose} size="small"><CloseIcon /></IconButton>
      </DialogTitle>
      <DialogContent sx={{ p: 2, pt: 1 }}>
        <Box sx={{ display: 'flex', gap: 1.5, mb: 2 }}>
          <TextField size="small" placeholder="搜索日志..." value={search} onChange={(e) => setSearch(e.target.value)}
            sx={{ flex: 1, '& .MuiOutlinedInput-root': { borderRadius: 2 } }}
            InputProps={{ startAdornment: <InputAdornment position="start"><SearchIcon fontSize="small" /></InputAdornment> }} />
          <FormControl size="small" sx={{ minWidth: 100 }}>
            <Select value={level} onChange={(e) => setLevel(e.target.value)} sx={{ borderRadius: 2, fontSize: 13 }}>
              <MenuItem value="ALL">全部级别</MenuItem>
              <MenuItem value="ERROR">ERROR</MenuItem>
              <MenuItem value="WARN">WARN</MenuItem>
              <MenuItem value="INFO">INFO</MenuItem>
            </Select>
          </FormControl>
          <FormControl size="small" sx={{ minWidth: 110 }}>
            <Select value={timeline} onChange={(e) => setTimeline(e.target.value)} sx={{ borderRadius: 2, fontSize: 13 }}>
              <MenuItem value="ALL">全部时间线</MenuItem>
              <MenuItem value="A">Timeline A</MenuItem>
              <MenuItem value="B">Timeline B</MenuItem>
            </Select>
          </FormControl>
        </Box>

        <Box sx={{ display: 'grid', gridTemplateColumns: '50px 60px 1fr', gap: 1, px: 1, py: 0.5, bgcolor: '#f5f5f5', borderRadius: 1, fontSize: 12, fontWeight: 700, color: '#888', mb: 0.5 }}>
          <Box>Day</Box><Box>级别</Box><Box>消息</Box>
        </Box>

        <Box sx={{ maxHeight: 340, overflowY: 'auto' }}>
          {filtered.length === 0 ? (
            <Typography variant="body2" sx={{ color: '#6b645c', textAlign: 'center', py: 4 }}>无匹配日志</Typography>
          ) : filtered.map((log, i) => {
            const lvl = (log.level || 'INFO').toUpperCase()
            const lvlColor = LEVEL_COLORS[lvl] || '#6b645c'
            return (
              <Box key={i} sx={{
                display: 'grid', gridTemplateColumns: '50px 60px 1fr', gap: 1, px: 1, py: 0.8, fontSize: 13,
                borderBottom: '1px solid #f0efec', bgcolor: lvl === 'ERROR' ? '#fff4f4' : 'transparent',
              }}>
                <Typography variant="body2" sx={{ color: '#6b645c', fontFamily: 'monospace' }}>{log.day ?? '-'}</Typography>
                <Chip label={lvl} size="small" sx={{ fontSize: 10, height: 20, bgcolor: lvlColor + '20', color: lvlColor, fontWeight: 700, justifySelf: 'start' }} />
                <Typography variant="body2" sx={{ color: '#1a1a1a', lineHeight: 1.4 }}>{log.message || ''}</Typography>
              </Box>
            )
          })}
        </Box>

        <Typography variant="caption" sx={{ color: '#888', display: 'block', textAlign: 'center', mt: 1 }}>
          共 {filtered.length} 条 · 自动刷新
        </Typography>
      </DialogContent>
    </Dialog>
  )
}
