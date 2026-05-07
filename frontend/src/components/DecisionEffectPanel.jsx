import { Box, Chip, Paper, Typography } from '@mui/material'

const EFFECT_KEYWORDS = {
  // 学习行为
  '复盘': { type: 'study', impact: 'positive', label: '高效学习' },
  '错题': { type: 'study', impact: 'positive', label: '高效学习' },
  '整理': { type: 'study', impact: 'positive', label: '高效学习' },
  '总结': { type: 'study', impact: 'positive', label: '高效学习' },
  '请教': { type: 'study', impact: 'positive', label: '高效学习' },
  '专项': { type: 'study', impact: 'positive', label: '高效学习' },
  '刷题': { type: 'study', impact: 'neutral', label: '中效学习' },
  '做题': { type: 'study', impact: 'neutral', label: '中效学习' },
  '复习': { type: 'study', impact: 'neutral', label: '中效学习' },
  '看书': { type: 'study', impact: 'neutral', label: '中效学习' },
  // 娱乐行为
  '游戏': { type: 'entertainment', impact: 'mixed', label: '娱乐放松' },
  '视频': { type: 'entertainment', impact: 'mixed', label: '娱乐放松' },
  '小说': { type: 'entertainment', impact: 'mixed', label: '娱乐放松' },
  '追剧': { type: 'entertainment', impact: 'mixed', label: '娱乐放松' },
  '发呆': { type: 'entertainment', impact: 'negative', label: '低效行为' },
  '走神': { type: 'entertainment', impact: 'negative', label: '低效行为' },
  // 运动
  '运动': { type: 'physical', impact: 'positive', label: '体育锻炼' },
  '打球': { type: 'physical', impact: 'positive', label: '体育锻炼' },
  '跑步': { type: 'physical', impact: 'positive', label: '体育锻炼' },
  '散步': { type: 'physical', impact: 'positive', label: '放松散步' },
  // 社交
  '聊天': { type: 'social', impact: 'positive', label: '社交互动' },
  '聚会': { type: 'social', impact: 'positive', label: '社交互动' },
  '朋友': { type: 'social', impact: 'positive', label: '社交互动' },
  // 休息
  '睡觉': { type: 'rest', impact: 'positive', label: '休息恢复' },
  '补觉': { type: 'rest', impact: 'positive', label: '休息恢复' },
  '休息': { type: 'rest', impact: 'positive', label: '休息恢复' },
  // 负面
  '崩溃': { type: 'negative', impact: 'negative', label: '情绪崩溃' },
  '放弃': { type: 'negative', impact: 'negative', label: '放弃态度' },
  '焦虑': { type: 'negative', impact: 'negative', label: '焦虑情绪' },
  '撕书': { type: 'negative', impact: 'negative', label: '极端行为' },
  '哭': { type: 'negative', impact: 'negative', label: '情绪宣泄' },
}

function analyzeDecision(decision) {
  if (!decision) return { tags: [], primaryType: 'unknown' }

  const found = []
  for (const [keyword, meta] of Object.entries(EFFECT_KEYWORDS)) {
    if (decision.includes(keyword)) {
      found.push({ keyword, ...meta })
    }
  }

  const primaryType = found.length > 0 ? found[0].type : 'unknown'
  return { tags: found.slice(0, 4), primaryType }
}

const TYPE_COLORS = {
  study: '#5b8a72',
  entertainment: '#b98538',
  physical: '#6b7fd3',
  social: '#d97757',
  rest: '#5b8a72',
  negative: '#c9554d',
  unknown: '#6b645c',
}

const IMPACT_COLORS = {
  positive: '#5b8a72',
  neutral: '#b98538',
  mixed: '#b98538',
  negative: '#c9554d',
}

export function DecisionEffectPanel({ decision, scoreDelta, moodDelta, anxietyDelta }) {
  const { tags, primaryType } = analyzeDecision(decision)
  const typeColor = TYPE_COLORS[primaryType] || '#6b645c'

  return (
    <Paper sx={{ p: 1.5, borderRadius: 2, mb: 2, border: '1px solid #e8e5e0', bgcolor: '#fafaf8' }}>
      <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1.5 }}>决策分析</Typography>

      {decision && (
        <Box sx={{ mb: 1.5 }}>
          <Paper sx={{ p: 1.5, borderRadius: 2, bgcolor: '#fff', border: '1px solid #f0efec' }}>
            <Typography variant="body2" sx={{ color: '#1a1a1a', lineHeight: 1.5 }}>{decision}</Typography>
          </Paper>
        </Box>
      )}

      {tags.length > 0 && (
        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5, mb: 1.5 }}>
          {tags.map((tag, i) => (
            <Chip
              key={i}
              label={tag.label}
              size="small"
              sx={{
                bgcolor: (IMPACT_COLORS[tag.impact] || '#6b645c') + '18',
                color: IMPACT_COLORS[tag.impact] || '#6b645c',
                fontSize: 10,
                height: 22,
                fontWeight: 600,
              }}
            />
          ))}
        </Box>
      )}

      <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 1 }}>
        <Box sx={{ textAlign: 'center', p: 1, borderRadius: 1, bgcolor: '#fff' }}>
          <Typography sx={{ fontSize: 10, color: '#6b645c' }}>成绩变化</Typography>
          <Typography sx={{
            fontSize: 16,
            fontWeight: 700,
            color: scoreDelta > 0 ? '#5b8a72' : scoreDelta < 0 ? '#c9554d' : '#1a1a1a',
          }}>
            {scoreDelta > 0 ? '+' : ''}{(scoreDelta || 0).toFixed(1)}
          </Typography>
        </Box>
        <Box sx={{ textAlign: 'center', p: 1, borderRadius: 1, bgcolor: '#fff' }}>
          <Typography sx={{ fontSize: 10, color: '#6b645c' }}>情绪变化</Typography>
          <Typography sx={{
            fontSize: 16,
            fontWeight: 700,
            color: moodDelta > 0 ? '#5b8a72' : moodDelta < 0 ? '#c9554d' : '#1a1a1a',
          }}>
            {moodDelta > 0 ? '+' : ''}{(moodDelta || 0).toFixed(2)}
          </Typography>
        </Box>
        <Box sx={{ textAlign: 'center', p: 1, borderRadius: 1, bgcolor: '#fff' }}>
          <Typography sx={{ fontSize: 10, color: '#6b645c' }}>焦虑变化</Typography>
          <Typography sx={{
            fontSize: 16,
            fontWeight: 700,
            color: anxietyDelta < 0 ? '#5b8a72' : anxietyDelta > 0 ? '#c9554d' : '#1a1a1a',
          }}>
            {anxietyDelta > 0 ? '+' : ''}{(anxietyDelta || 0).toFixed(2)}
          </Typography>
        </Box>
      </Box>
    </Paper>
  )
}
