import { memo } from 'react'
import Card from '@mui/material/Card'
import CardActionArea from '@mui/material/CardActionArea'
import Chip from '@mui/material/Chip'
import Typography from '@mui/material/Typography'
import Box from '@mui/material/Box'
import { MoodBar } from './MoodBar'

const TIER_COLORS = {
  S: 'secondary', A: 'success', B: 'info', C: 'warning', D: 'error', F: 'error',
}

function scoreTier(score) {
  if (score >= 650) return 'S'
  if (score >= 600) return 'A'
  if (score >= 550) return 'B'
  if (score >= 480) return 'C'
  if (score >= 400) return 'D'
  return 'F'
}

export const AgentCard = memo(function AgentCard({ agent, onClick, selected = false }) {
  const tier = scoreTier(agent.score)
  const dayText = agent.day === null || agent.day === undefined ? '未开始' : `第 ${agent.day} 天`

  return (
    <Card
      variant="outlined"
      sx={{
        borderColor: selected ? 'primary.main' : 'divider',
        boxShadow: selected ? '0 0 0 3px rgba(11,122,117,0.18), 0 12px 24px rgba(7,34,33,0.12)' : undefined,
        background: selected
          ? 'linear-gradient(180deg, rgba(241,252,250,0.95) 0%, rgba(255,255,255,1) 100%)'
          : 'linear-gradient(180deg, rgba(255,255,255,1) 0%, rgba(245,249,248,0.7) 100%)',
        transition: 'all 0.18s ease',
        minHeight: 148,
        '&:hover': { transform: 'translateY(-2px)', boxShadow: '0 12px 24px rgba(7,34,33,0.12)' },
      }}
    >
      <CardActionArea onClick={onClick} sx={{ p: 1.2, textAlign: 'left', height: 148 }}>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 0.5 }}>
          <Typography variant="body2" fontWeight={500} noWrap>{agent.name}</Typography>
          <Chip label={tier} size="small" color={TIER_COLORS[tier] || 'default'} sx={{ height: 20, fontSize: 11 }} />
        </Box>
        <Typography variant="h5" fontWeight={500} sx={{ mb: 0.5 }}>{Number(agent.score).toFixed(0)}</Typography>
        <MoodBar value={agent.mood} sx={{ mb: 0.3 }} />
        <Typography variant="caption" color="text.secondary" sx={{ mb: 0.5, display: 'block' }}>
          {Number(agent.mood || 0).toFixed(2)}
        </Typography>
        <Box sx={{ display: 'flex', gap: 0.6, mt: 1, alignItems: 'center', flexWrap: 'wrap' }}>
          <Chip label={dayText} size="small" variant="outlined" sx={{ fontSize: 10, height: 20 }} />
          <Chip label={agent.id} size="small" variant="outlined" sx={{ fontSize: 10, height: 20, maxWidth: 88 }} />
          {agent.exam_difficulty && (
            <Chip
              label={`难度:${agent.exam_difficulty === 'easy' ? '简单' : agent.exam_difficulty === 'hard' ? '困难' : '中等'}`}
              size="small"
              color={agent.exam_difficulty === 'easy' ? 'success' : agent.exam_difficulty === 'hard' ? 'error' : 'default'}
              sx={{ fontSize: 9, height: 18 }}
            />
          )}
        </Box>
      </CardActionArea>
    </Card>
  )
})
