import { useState } from 'react'
import { Box, Button, FormControl, InputLabel, MenuItem, Paper, Select, TextField, Typography } from '@mui/material'

export function TeacherPanel({ onSubmit }) {
  const [scope, setScope] = useState('class')
  const [teacherRole, setTeacherRole] = useState('班主任')
  const [message, setMessage] = useState('')
  const [targetIds, setTargetIds] = useState([])

  const handleSubmit = () => {
    if (!message.trim()) return
    onSubmit({
      scope,
      teacher_role: teacherRole,
      target_agent_ids: scope === 'class' ? [] : targetIds,
      message: message.trim(),
    })
    setMessage('')
  }

  return (
    <Paper sx={{ p: 2, borderRadius: 3, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
      <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 2 }}>老师互动</Typography>
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
        <FormControl size="small">
          <InputLabel>范围</InputLabel>
          <Select value={scope} label="范围" onChange={(e) => setScope(e.target.value)}>
            <MenuItem value="class">全班</MenuItem>
            <MenuItem value="group">小组</MenuItem>
            <MenuItem value="individual">单个学生</MenuItem>
          </Select>
        </FormControl>
        <FormControl size="small">
          <InputLabel>老师身份</InputLabel>
          <Select value={teacherRole} label="老师身份" onChange={(e) => setTeacherRole(e.target.value)}>
            <MenuItem value="班主任">班主任</MenuItem>
            <MenuItem value="数学老师">数学老师</MenuItem>
            <MenuItem value="英语老师">英语老师</MenuItem>
            <MenuItem value="年级主任">年级主任</MenuItem>
          </Select>
        </FormControl>
        <TextField size="small" multiline minRows={3} label="老师要说的话" value={message} onChange={(e) => setMessage(e.target.value)} />
        <Button variant="contained" disabled={!message.trim()} onClick={handleSubmit}>发送干预</Button>
      </Box>
    </Paper>
  )
}
