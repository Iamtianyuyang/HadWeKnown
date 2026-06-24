import { useState } from 'react'

import { Box, Chip, Collapse, IconButton, Typography } from '@mui/material'
import { CaretDown, CaretUp, Warning, ArrowUp, ArrowDown } from '@phosphor-icons/react'

/**
 * 因果链卡片
 * 展示单条因果链，点击展开查看详细状态变化
 */
export function CausalChainCard({ chain, index }) {
  const [expanded, setExpanded] = useState(false)
  const isPositive = chain.outcome_delta > 0

  const stateKeys = [
    { key: 'score', label: '分数' },
    { key: 'mood', label: '心情' },
    { key: 'anxiety_level', label: '焦虑' },
    { key: 'sleep_hours', label: '睡眠' },
    { key: 'study_hours', label: '学习时长' },
  ]

  return (
    <Box sx={{
      bgcolor: 'var(--color-surface)',
      border: '1px solid var(--color-border)',
      borderRadius: 'var(--radius-xl)',
      boxShadow: 'var(--shadow-card)',
      overflow: 'hidden',
      transition: 'all 200ms ease',
      '&:hover': { boxShadow: 'var(--shadow-elevated)' },
    }}>
      {/* Header */}
      <Box
        sx={{ px: 2, pt: 1.5, pb: 1, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 1 }}
        onClick={() => setExpanded(!expanded)}
      >
        <Typography variant="subtitle2" sx={{ fontWeight: 700, color: 'var(--color-text)', flex: 1 }}>
          #{index + 1} {chain.agent_name}
        </Typography>

        {chain.is_paradox && (
          <Chip
            icon={<Warning size={14} />}
            label="悖论"
            size="small"
            sx={{ bgcolor: 'var(--color-warning-bg, #fff3e0)', color: 'var(--color-warning, #e65100)', fontWeight: 600, fontSize: '0.7rem' }}
          />
        )}

        <Chip
          icon={isPositive ? <ArrowUp size={14} /> : <ArrowDown size={14} />}
          label={`${chain.outcome_delta > 0 ? '+' : ''}${chain.outcome_delta.toFixed(1)}`}
          size="small"
          sx={{
            bgcolor: isPositive ? 'var(--color-success-bg, #e8f5e9)' : 'var(--color-error-bg, #ffebee)',
            color: isPositive ? 'var(--color-success, #2e7d32)' : 'var(--color-error, #c62828)',
            fontWeight: 600,
            fontSize: '0.75rem',
          }}
        />

        <Typography variant="caption" sx={{ color: 'var(--color-text-muted)' }}>
          置信度 {(chain.confidence * 100).toFixed(0)}%
        </Typography>

        <IconButton size="small" sx={{ color: 'var(--color-text-muted)' }}>
          {expanded ? <CaretUp size={16} /> : <CaretDown size={16} />}
        </IconButton>
      </Box>

      {/* Summary line */}
      <Box sx={{ px: 2, pb: 1 }}>
        <Typography variant="caption" sx={{ color: 'var(--color-text-secondary)', lineHeight: 1.5 }}>
          Day {chain.turning_point_day} · {chain.trigger_event.slice(0, 40)}{chain.trigger_event.length > 40 ? '...' : ''}
        </Typography>
      </Box>

      {/* Expanded details */}
      <Collapse in={expanded} timeout="auto">
        <Box sx={{ px: 2, pb: 2, borderTop: '1px solid var(--color-border-light)' }}>
          {/* Decision change */}
          <Box sx={{ mt: 1.5, mb: 1 }}>
            <Typography variant="caption" sx={{ fontWeight: 600, color: 'var(--color-text)' }}>
              决策变化
            </Typography>
            <Typography variant="caption" sx={{ display: 'block', color: 'var(--color-text-secondary)', mt: 0.5, lineHeight: 1.5 }}>
              {chain.decision_change}
            </Typography>
          </Box>

          {/* State comparison table */}
          <Box sx={{ mt: 1.5 }}>
            <Typography variant="caption" sx={{ fontWeight: 600, color: 'var(--color-text)' }}>
              状态变化
            </Typography>
            <Box component="table" sx={{ width: '100%', mt: 0.5, fontSize: '0.75rem' }}>
              <Box component="thead">
                <Box component="tr">
                  <Box component="th" sx={{ textAlign: 'left', color: 'var(--color-text-muted)', fontWeight: 500, pb: 0.5, pr: 2 }}>指标</Box>
                  <Box component="th" sx={{ textAlign: 'right', color: 'var(--color-text-muted)', fontWeight: 500, pb: 0.5, pr: 2 }}>A轮</Box>
                  <Box component="th" sx={{ textAlign: 'right', color: 'var(--color-text-muted)', fontWeight: 500, pb: 0.5, pr: 2 }}>B轮</Box>
                  <Box component="th" sx={{ textAlign: 'right', color: 'var(--color-text-muted)', fontWeight: 500, pb: 0.5 }}>变化</Box>
                </Box>
              </Box>
              <Box component="tbody">
                {stateKeys.map(({ key, label }) => {
                  const before = chain.state_before?.[key]
                  const after = chain.state_after?.[key]
                  if (before === undefined || after === undefined) return null
                  const delta = after - before
                  return (
                    <Box component="tr" key={key} sx={{ borderTop: '1px solid var(--color-border-light)' }}>
                      <Box component="td" sx={{ py: 0.5, pr: 2, color: 'var(--color-text)' }}>{label}</Box>
                      <Box component="td" sx={{ py: 0.5, pr: 2, textAlign: 'right', color: 'var(--color-text-secondary)' }}>{before.toFixed(2)}</Box>
                      <Box component="td" sx={{ py: 0.5, pr: 2, textAlign: 'right', color: 'var(--color-text-secondary)' }}>{after.toFixed(2)}</Box>
                      <Box component="td" sx={{
                        py: 0.5,
                        textAlign: 'right',
                        fontWeight: 600,
                        color: delta > 0 ? 'var(--color-success, #2e7d32)' : delta < 0 ? 'var(--color-error, #c62828)' : 'var(--color-text-muted)',
                      }}>
                        {delta > 0 ? '+' : ''}{delta.toFixed(2)}
                      </Box>
                    </Box>
                  )
                })}
              </Box>
            </Box>
          </Box>

          {/* Narrative */}
          <Box sx={{ mt: 1.5 }}>
            <Typography variant="caption" sx={{ fontWeight: 600, color: 'var(--color-text)' }}>
              叙述
            </Typography>
            <Typography variant="caption" sx={{ display: 'block', color: 'var(--color-text-secondary)', mt: 0.5, lineHeight: 1.6, fontStyle: 'italic' }}>
              {chain.narrative}
            </Typography>
          </Box>
        </Box>
      </Collapse>
    </Box>
  )
}
