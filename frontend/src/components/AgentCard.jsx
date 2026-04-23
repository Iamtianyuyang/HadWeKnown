import Card from '@mui/material/Card'
import CardActionArea from '@mui/material/CardActionArea'
import Chip from '@mui/material/Chip'
import Typography from '@mui/material/Typography'
import Tooltip from '@mui/material/Tooltip'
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

const ACTIVITY_COLORS = {
  '旅游出行': 'info', '开小差/走神': 'error', '娱乐放松': 'secondary',
  '体育运动': 'success', '社交活动': 'primary', '休息恢复': 'default',
  '课堂学习': 'warning', '自习复习': 'info',
}

export function AgentCard({ agent, onClick, selected = false }) {
  const tier = scoreTier(agent.score)
  const memoryText = String(agent.future_memory || '').trim()
  const memoryStrength = memoryText.length > 180 ? '强记忆' : memoryText.length > 90 ? '中记忆' : '弱记忆'

  return (
    <Card
      variant="outlined"
      sx={{
        borderColor: selected ? 'primary.main' : agent.future_memory ? 'primary.light' : 'divider',
        boxShadow: selected ? '0 0 0 3px rgba(11,122,117,0.18), 0 12px 24px rgba(7,34,33,0.12)' : undefined,
        background: selected
          ? 'linear-gradient(180deg, rgba(241,252,250,0.95) 0%, rgba(255,255,255,1) 100%)'
          : 'linear-gradient(180deg, rgba(255,255,255,1) 0%, rgba(245,249,248,0.7) 100%)',
        transition: 'all 0.18s ease',
        '&:hover': { transform: 'translateY(-2px)', boxShadow: '0 12px 24px rgba(7,34,33,0.12)' },
      }}
    >
      <CardActionArea onClick={onClick} sx={{ p: 1.2, textAlign: 'left' }}>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 0.5 }}>
          <Typography variant="body2" fontWeight={500} noWrap>{agent.name}</Typography>
          <Chip label={tier} size="small" color={TIER_COLORS[tier] || 'default'} sx={{ height: 20, fontSize: 11 }} />
        </Box>
        <Typography variant="h5" fontWeight={500} sx={{ mb: 0.5 }}>{Number(agent.score).toFixed(0)}</Typography>
        <MoodBar value={agent.mood} sx={{ mb: 0.3 }} />
        <Typography variant="caption" color="text.secondary" sx={{ mb: 0.5, display: 'block' }}>
          {Number(agent.mood || 0).toFixed(2)}
        </Typography>
        <Typography variant="caption" color="text.secondary" sx={{
          display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden', lineHeight: 1.4, mb: 0.5,
        }}>
          {agent.last_decision || '暂无决策记录'}
        </Typography>
        <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap', mt: 0.5 }}>
          {agent.entertainment_activity && agent.entertainment_activity !== '学习复盘' && agent.entertainment_activity !== '未记录' && (
            <Chip label={agent.entertainment_activity} size="small" variant="outlined" color={ACTIVITY_COLORS[agent.entertainment_activity] || 'default'} sx={{ fontSize: 9, height: 18 }} />
          )}
          {agent.future_memory && (
            <Tooltip title={memoryText}>
              <Chip label={memoryStrength} size="small" color="primary" variant="outlined" sx={{ fontSize: 10, height: 18 }} />
            </Tooltip>
          )}
          {agent.weak_subjects && agent.weak_subjects.length > 0 && (
            <Chip label={`弱科:${agent.weak_subjects.join(',')}`} size="small" color="warning" variant="outlined" sx={{ fontSize: 9, height: 18 }} />
          )}
          {agent.cheating_result && (
            <Chip label={`作弊${agent.cheating_result.was_caught ? '被抓' : '成功'}`} size="small" color="error" variant="outlined" sx={{ fontSize: 9, height: 18 }} />
          )}
          {agent.emotional_valence !== null && agent.emotional_valence !== undefined && (
            <Box sx={{ width: 10, height: 10, borderRadius: '50%', bgcolor: agent.emotional_valence > 0.2 ? 'success.main' : agent.emotional_valence < -0.2 ? 'error.main' : 'grey.400', alignSelf: 'center' }} />
          )}
        </Box>
      </CardActionArea>
    </Card>
  )
}
