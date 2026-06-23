import { forwardRef, useMemo } from 'react'

import { Box, Typography } from '@mui/material'
import { Users, ChatCircle, Handshake, Lightning } from '@phosphor-icons/react'

/**
 * 学生互动卡片
 *
 * 展示学生之间的互动：
 * - 互助（帮助学习）
 * - 竞争（成绩对比）
 * - 社交（聊天、活动）
 *
 * 拟物化设计：公告板质感
 */
export const StudentInteractionCard = forwardRef(function StudentInteractionCard(
  { agents, events, sx = {}, ...props },
  ref
) {
  // 生成互动数据（基于决策内容推断）
  const interactions = useMemo(() => {
    if (!agents || agents.length === 0) return []

    const result = []
    const keywords = {
      help: ['帮助', '请教', '讨论', '讲解', '辅导'],
      compete: ['竞争', '比较', '超越', '追赶', '对手'],
      social: ['聊天', '一起', '朋友', '聚会', '运动'],
    }

    agents.forEach((agent) => {
      const decision = agent.decision || ''
      const name = agent.name || agent.id

      // 检测互动类型
      if (keywords.help.some((k) => decision.includes(k))) {
        result.push({ type: 'help', name, text: decision.slice(0, 50) })
      }
      if (keywords.compete.some((k) => decision.includes(k))) {
        result.push({ type: 'compete', name, text: decision.slice(0, 50) })
      }
      if (keywords.social.some((k) => decision.includes(k))) {
        result.push({ type: 'social', name, text: decision.slice(0, 50) })
      }
    })

    return result.slice(0, 6) // 最多显示6条
  }, [agents])

  const typeConfig = {
    help: { icon: <Handshake size={14} />, color: 'var(--color-success)', label: '互助' },
    compete: { icon: <Lightning size={14} />, color: 'var(--color-warning)', label: '竞争' },
    social: { icon: <ChatCircle size={14} />, color: 'var(--color-info)', label: '社交' },
  }

  return (
    <Box
      ref={ref}
      sx={{
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        bgcolor: 'var(--color-surface)',
        border: '1px solid var(--color-border)',
        borderRadius: 'var(--radius-xl)',
        boxShadow: 'var(--shadow-card)',
        backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,0.4) 0%, transparent 100%)',
        p: 2,
        ...sx,
      }}
      {...props}
    >
      {/* 标题 */}
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1.5 }}>
        <Users size={18} style={{ color: 'var(--color-accent)' }} />
        <Typography variant="subtitle2" sx={{ fontWeight: 700, color: 'var(--color-text)' }}>
          学生互动
        </Typography>
      </Box>

      {/* 互动列表 */}
      <Box sx={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 1 }}>
        {interactions.length > 0 ? (
          interactions.map((item, i) => {
            const config = typeConfig[item.type]
            return (
              <Box
                key={i}
                sx={{
                  display: 'flex',
                  alignItems: 'flex-start',
                  gap: 1,
                  p: 1,
                  borderRadius: 'var(--radius-md)',
                  bgcolor: 'var(--color-surface-muted)',
                  border: '1px solid var(--color-border-light)',
                }}
              >
                <Box sx={{ color: config.color, mt: 0.25 }}>
                  {config.icon}
                </Box>
                <Box sx={{ flex: 1, minWidth: 0 }}>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, mb: 0.25 }}>
                    <Typography variant="caption" sx={{ fontWeight: 600, color: 'var(--color-text)' }}>
                      {item.name}
                    </Typography>
                    <Box sx={{
                      px: 0.5,
                      py: 0.1,
                      borderRadius: 'var(--radius-sm)',
                      bgcolor: config.color + '20',
                      color: config.color,
                      fontSize: 9,
                      fontWeight: 600,
                    }}>
                      {config.label}
                    </Box>
                  </Box>
                  <Typography variant="caption" sx={{
                    color: 'var(--color-text-muted)',
                    fontSize: 10,
                    display: '-webkit-box',
                    WebkitLineClamp: 2,
                    WebkitBoxOrient: 'vertical',
                    overflow: 'hidden',
                  }}>
                    {item.text}
                  </Typography>
                </Box>
              </Box>
            )
          })
        ) : (
          <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <Typography variant="caption" sx={{ color: 'var(--color-text-muted)' }}>
              暂无互动记录
            </Typography>
          </Box>
        )}
      </Box>
    </Box>
  )
})

StudentInteractionCard.displayName = 'StudentInteractionCard'
