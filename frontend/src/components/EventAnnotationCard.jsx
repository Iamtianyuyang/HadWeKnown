import { useState } from 'react'

import { Box, Chip, Collapse, IconButton, Typography } from '@mui/material'
import { CaretDown, CaretUp, Warning, TrendUp, TrendDown, Brain } from '@phosphor-icons/react'

const EVENT_CONFIG = {
  score_surge: { label: '分数骤升', icon: TrendUp, color: 'var(--color-success, #2e7d32)', bg: 'var(--color-success-bg, #e8f5e9)' },
  score_drop: { label: '分数骤降', icon: TrendDown, color: 'var(--color-error, #c62828)', bg: 'var(--color-error-bg, #ffebee)' },
  mood_collapse: { label: '情绪崩溃', icon: Warning, color: 'var(--color-warning, #e65100)', bg: 'var(--color-warning-bg, #fff3e0)' },
  anxiety_spike: { label: '焦虑飙升', icon: Brain, color: 'var(--color-error, #c62828)', bg: 'var(--color-error-bg, #ffebee)' },
}

/**
 * 关键事件标注卡片
 * 展示单条关键事件，点击展开查看详情
 */
export function EventAnnotationCard({ event, index }) {
  const [expanded, setExpanded] = useState(false)
  const config = EVENT_CONFIG[event.event_type] || EVENT_CONFIG.score_drop
  const Icon = config.icon

  return (
    <Box sx={{
      bgcolor: 'var(--color-surface)',
      border: '1px solid var(--color-border)',
      borderRadius: 'var(--radius-lg)',
      overflow: 'hidden',
      transition: 'all 150ms ease',
      '&:hover': { boxShadow: 'var(--shadow-elevated)' },
    }}>
      <Box
        sx={{ px: 1.5, py: 1, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 1 }}
        onClick={() => setExpanded(!expanded)}
      >
        <Box sx={{
          width: 28, height: 28, borderRadius: '50%',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          bgcolor: config.bg, color: config.color, flexShrink: 0,
        }}>
          <Icon size={14} />
        </Box>

        <Box sx={{ flex: 1, minWidth: 0 }}>
          <Typography variant="caption" sx={{ fontWeight: 600, color: 'var(--color-text)', display: 'block', lineHeight: 1.3 }}>
            Day {event.day} · {event.agent_name}
          </Typography>
          <Typography variant="caption" sx={{ color: 'var(--color-text-secondary)', display: 'block', lineHeight: 1.3 }}>
            {event.description}
          </Typography>
        </Box>

        <Chip
          label={config.label}
          size="small"
          sx={{ bgcolor: config.bg, color: config.color, fontWeight: 600, fontSize: '0.65rem', height: 20 }}
        />

        <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', whiteSpace: 'nowrap' }}>
          {(event.severity * 100).toFixed(0)}%
        </Typography>

        <IconButton size="small" sx={{ color: 'var(--color-text-muted)', p: 0 }}>
          {expanded ? <CaretUp size={14} /> : <CaretDown size={14} />}
        </IconButton>
      </Box>

      <Collapse in={expanded} timeout="auto">
        <Box sx={{ px: 1.5, pb: 1.5, borderTop: '1px solid var(--color-border-light)' }}>
          <Box component="table" sx={{ width: '100%', mt: 1, fontSize: '0.75rem' }}>
            <Box component="tbody">
              <Box component="tr">
                <Box component="td" sx={{ pr: 2, color: 'var(--color-text-muted)' }}>事件类型</Box>
                <Box component="td" sx={{ color: 'var(--color-text)', fontWeight: 500 }}>{config.label}</Box>
              </Box>
              <Box component="tr">
                <Box component="td" sx={{ pr: 2, color: 'var(--color-text-muted)' }}>严重度</Box>
                <Box component="td" sx={{ color: 'var(--color-text)' }}>{(event.severity * 100).toFixed(0)}%</Box>
              </Box>
              <Box component="tr">
                <Box component="td" sx={{ pr: 2, color: 'var(--color-text-muted)' }}>数值变化</Box>
                <Box component="td" sx={{ color: 'var(--color-text)' }}>{event.metric_before} → {event.metric_after}</Box>
              </Box>
            </Box>
          </Box>
        </Box>
      </Collapse>
    </Box>
  )
}
