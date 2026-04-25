import { useEffect, useState } from 'react'
import { Box, Button, Chip, FormControl, InputLabel, MenuItem, Paper, Select, Tab, Tabs, TextField, Typography } from '@mui/material'
import { agentsApi, simulationApi } from '../api/client'
import { theme } from '../theme'

const t = theme.color

export function TeacherInteractionPanel() {
  const [tab, setTab] = useState(0)
  const [scope, setScope] = useState('class')
  const [teacherRole, setTeacherRole] = useState('班主任')
  const [message, setMessage] = useState('')
  const [targetIds, setTargetIds] = useState([])
  const [agentOptions, setAgentOptions] = useState([])
  const [events, setEvents] = useState([])
  const [lastEffect, setLastEffect] = useState(null)

  useEffect(() => {
    agentsApi.roster({ fields: 'id,name' }).then((r) => setAgentOptions(r.data || [])).catch(() => {})
  }, [])

  useEffect(() => {
    simulationApi.getTeacherInteractions().then((r) => setEvents(r.data?.events || [])).catch(() => {})
  }, [])

  const handleSubmit = () => {
    if (!message.trim()) return
    simulationApi.createTeacherInteraction({
      scope,
      teacher_role: teacherRole,
      target_agent_ids: scope === 'class' ? [] : targetIds,
      message: message.trim(),
    }).then((r) => {
      const result = r.data
      if (result?.state_effect_summary) setLastEffect(result.state_effect_summary)
      setMessage('')
      return simulationApi.getTeacherInteractions()
    }).then((r) => setEvents(r.data?.events || [])).catch(() => {})
  }

  const toggleAgent = (id) => {
    setTargetIds((prev) => prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id])
  }

  return (
    <Paper sx={{ p: 3, borderRadius: 4, border: `1px solid ${t.border}`, bgcolor: t.surface }}>
      <Typography sx={{ fontWeight: 700, color: t.text, mb: 2, fontSize: 16 }}>老师互动</Typography>
      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2, borderBottom: '1px solid #e8e5e0' }}>
        <Tab label="发送互动" />
        <Tab label="历史记录" />
      </Tabs>

      {tab === 0 && (
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
          <Box sx={{ display: 'flex', gap: 2 }}>
            <FormControl size="small" sx={{ minWidth: 140 }}>
              <InputLabel sx={{ color: t.textMuted }}>范围</InputLabel>
              <Select value={scope} label="范围" onChange={(e) => { setScope(e.target.value); setTargetIds([]) }}
                sx={{ borderRadius: 2, bgcolor: t.surface, '& fieldset': { borderColor: t.border } }}>
                <MenuItem value="class">全班</MenuItem>
                <MenuItem value="group">小组</MenuItem>
                <MenuItem value="individual">单个学生</MenuItem>
              </Select>
            </FormControl>
            <FormControl size="small" sx={{ minWidth: 140 }}>
              <InputLabel sx={{ color: t.textMuted }}>老师身份</InputLabel>
              <Select value={teacherRole} label="老师身份" onChange={(e) => setTeacherRole(e.target.value)}
                sx={{ borderRadius: 2, bgcolor: t.surface, '& fieldset': { borderColor: t.border } }}>
                <MenuItem value="班主任">班主任</MenuItem>
                <MenuItem value="数学老师">数学老师</MenuItem>
                <MenuItem value="英语老师">英语老师</MenuItem>
                <MenuItem value="年级主任">年级主任</MenuItem>
              </Select>
            </FormControl>
          </Box>

          {scope !== 'class' && (
            <Box>
              <Typography sx={{ color: t.textMuted, mb: 1, fontSize: 13 }}>
                {scope === 'individual' ? '选择一名学生' : '选择多名学生'}
              </Typography>
              <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.8, maxHeight: 120, overflowY: 'auto', p: 0.5 }}>
                {agentOptions.map((a) => {
                  const selected = targetIds.includes(a.id)
                  return (
                    <Chip key={a.id} label={a.name} size="small" onClick={() => toggleAgent(a.id)}
                      sx={{ borderRadius: 2, bgcolor: selected ? t.text : t.surfaceMuted, color: selected ? '#fff' : t.text, fontWeight: selected ? 600 : 400,
                        border: selected ? 'none' : `1px solid ${t.border}`, cursor: 'pointer', transition: 'all 0.12s ease', '&:hover': { bgcolor: selected ? t.text : t.border } }} />
                  )
                })}
              </Box>
            </Box>
          )}

          <TextField size="small" multiline minRows={2} label="老师要说的话" value={message} onChange={(e) => setMessage(e.target.value)}
            sx={{ '& .MuiOutlinedInput-root': { borderRadius: 2, bgcolor: t.surface }, '& .MuiInputLabel-root': { color: t.textMuted } }} />

          {lastEffect && (
            <Box sx={{ p: 1.5, borderRadius: 2, bgcolor: '#e8f5e9', borderLeft: '3px solid #4caf50' }}>
              <Typography variant="caption" sx={{ fontWeight: 600, color: '#2e7d32' }}>上次发送效果:</Typography>
              <Typography variant="body2" sx={{ color: '#1a1a1a', mt: 0.3 }}>{lastEffect}</Typography>
            </Box>
          )}

          <Button variant="contained" disabled={!message.trim() || (scope !== 'class' && targetIds.length === 0)} onClick={handleSubmit}
            sx={{ borderRadius: 2, textTransform: 'none', fontWeight: 600, py: 1.2, bgcolor: t.accent, color: '#fff',
              '&:hover': { bgcolor: '#c66a4a' }, '&.Mui-disabled': { bgcolor: t.border, color: t.textMuted } }}>
            发送干预
          </Button>
        </Box>
      )}

      {tab === 1 && (
        <Box>
          {events.length === 0 ? (
            <Typography variant="body2" sx={{ color: '#6b645c', textAlign: 'center', py: 4 }}>暂无互动记录</Typography>
          ) : (
            events.slice(0, 20).map((event) => (
              <Box key={event.id} sx={{ mb: 1.5, pb: 1.5, borderBottom: '1px solid #f0efec' }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 0.5 }}>
                  <Chip label={event.teacher_role} size="small" sx={{ fontSize: 10 }} />
                  <Chip label={event.scope} size="small" sx={{ fontSize: 10 }} />
                  <Chip label={event.source === 'llm_teacher' ? 'LLM' : '用户'} size="small"
                    sx={{ fontSize: 10, bgcolor: event.source === 'llm_teacher' ? '#f3e5f5' : '#e3f2fd', color: event.source === 'llm_teacher' ? '#7b1fa2' : '#1565c0' }} />
                  <Typography variant="caption" sx={{ color: '#6b645c' }}>Day {event.day}</Typography>
                </Box>
                <Typography variant="body2">{event.message}</Typography>
                {event.state_effect_summary && (
                  <Typography variant="caption" sx={{ color: '#2e7d32', mt: 0.5, display: 'block' }}>
                    影响: {event.state_effect_summary}
                  </Typography>
                )}
              </Box>
            ))
          )}
        </Box>
      )}
    </Paper>
  )
}
