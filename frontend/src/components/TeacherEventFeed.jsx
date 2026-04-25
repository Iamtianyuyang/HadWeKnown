import { Box, Chip, Paper, Typography } from '@mui/material'

export function TeacherEventFeed({ events = [] }) {
  if (!events.length) return null
  return (
    <Paper sx={{ p: 2, borderRadius: 3, border: '1px solid #e8e5e0', bgcolor: '#fff' }}>
      <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>最近老师互动</Typography>
      {events.slice(0, 5).map((event) => (
        <Box key={event.id} sx={{ mb: 1.5, pb: 1, borderBottom: '1px solid #f0efec' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 0.5 }}>
            <Chip label={event.teacher_role} size="small" sx={{ fontSize: 10 }} />
            <Chip label={event.scope} size="small" sx={{ fontSize: 10 }} />
            <Typography variant="caption" sx={{ color: '#6b645c' }}>
              {event.source === 'llm_teacher' ? 'LLM' : '用户'} · Day {event.day}
            </Typography>
          </Box>
          <Typography variant="body2">{event.message}</Typography>
          {event.state_effect_summary && (
            <Typography variant="caption" sx={{ color: '#6b645c', mt: 0.5, display: 'block' }}>
              影响: {event.state_effect_summary}
            </Typography>
          )}
        </Box>
      ))}
    </Paper>
  )
}
