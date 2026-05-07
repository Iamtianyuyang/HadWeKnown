import { useEffect, useMemo, useState } from 'react'

import { Box, Chip, Paper, Typography } from '@mui/material'

import { simulationApi } from '../api/client'
import { useMode } from '../hooks/useMode'
import { formatDelta, formatScore, getMoodColor } from '../utils/format'
import { HeatmapChart } from './HeatmapChart'
import { RankingEvolutionChart } from './RankingEvolutionChart'
import { theme } from '../theme'

const t = theme.color

export function CompareRanking({ compareData, onSelectAgent, selectedAgentId }) {
  const { isProfessional } = useMode()
  const [viewMode, setViewMode] = useState('chart') // 'chart' or 'list'
  const [heatmapData, setHeatmapData] = useState(null)
  const [sortBy, setSortBy] = useState('delta')

  useEffect(() => {
    simulationApi.getHeatmapData({ metric: 'mood', timeline: 'A' }).then((r) => setHeatmapData(r.data))
  }, [compareData])

  const agents = useMemo(() => {
    const list = [...(compareData?.agents || [])]
    switch (sortBy) {
      case 'mood':
        return list.sort((a, b) => ((b?.mood_b || 0) - (b?.mood_a || 0)) - ((a?.mood_b || 0) - (a?.mood_a || 0)))
      case 'anxiety':
        return list.sort((a, b) => ((a?.anxiety_b || 0) - (a?.anxiety_a || 0)) - ((b?.anxiety_b || 0) - (b?.anxiety_a || 0)))
      case 'score_a':
        return list.sort((a, b) => (b?.score_a || 0) - (a?.score_a || 0))
      case 'score_b':
        return list.sort((a, b) => (b?.score_b || 0) - (a?.score_b || 0))
      case 'delta':
      default:
        return list.sort((a, b) => ((b?.score_b || 0) - (b?.score_a || 0)) - ((a?.score_b || 0) - (a?.score_a || 0)))
    }
  }, [compareData, sortBy])

  const pills = [
    { key: 'delta', label: '分数变化' },
    { key: 'score_a', label: 'A 轮分数' },
    { key: 'score_b', label: 'B 轮分数' },
    { key: 'mood', label: '情绪变化' },
    { key: 'anxiety', label: '焦虑变化' },
  ]

  // 计算排名变化
  const rankChanges = useMemo(() => {
    const sortedA = [...agents].sort((a, b) => (b?.score_a || 0) - (a?.score_a || 0))
    const sortedB = [...agents].sort((a, b) => (b?.score_b || 0) - (a?.score_b || 0))
    const result = {}
    agents.forEach((agent) => {
      const rankA = sortedA.findIndex((a) => a?.id === agent?.id) + 1
      const rankB = sortedB.findIndex((a) => a?.id === agent?.id) + 1
      result[agent?.id] = { rankA, rankB, change: rankA - rankB }
    })
    return result
  }, [agents])

  return (
    <Box>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
        <Typography variant="h6" sx={{ fontWeight: 700, color: t.text }}>
          排名对比
        </Typography>
        <Box sx={{ display: 'flex', gap: 1 }}>
          <Chip
            label="走势图"
            size="small"
            onClick={() => setViewMode('chart')}
            sx={{
              bgcolor: viewMode === 'chart' ? t.text : '#f0efec',
              color: viewMode === 'chart' ? '#fff' : t.textMuted,
              fontWeight: 600, fontSize: 11, height: 24,
              cursor: 'pointer',
            }}
          />
          <Chip
            label="列表"
            size="small"
            onClick={() => setViewMode('list')}
            sx={{
              bgcolor: viewMode === 'list' ? t.text : '#f0efec',
              color: viewMode === 'list' ? '#fff' : t.textMuted,
              fontWeight: 600, fontSize: 11, height: 24,
              cursor: 'pointer',
            }}
          />
        </Box>
      </Box>

      {viewMode === 'chart' ? (
        <RankingEvolutionChart
          compareData={compareData}
          selectedAgentId={selectedAgentId}
          onSelectAgent={onSelectAgent}
        />
      ) : (
        <Box>
          <Box sx={{ display: 'flex', gap: 1, mb: 2 }}>
            {pills.map((p) => (
              <Box
                key={p.key}
                onClick={() => setSortBy(p.key)}
                sx={{
                  px: 1.5,
                  py: 0.5,
                  borderRadius: 999,
                  fontSize: 12,
                  fontWeight: 600,
                  cursor: 'pointer',
                  bgcolor: sortBy === p.key ? t.text : 'transparent',
                  color: sortBy === p.key ? '#fff' : t.textMuted,
                  '&:hover': { bgcolor: sortBy === p.key ? t.text : '#f0efec' },
                  transition: 'all 0.15s ease',
                }}
              >
                {p.label}
              </Box>
            ))}
          </Box>

          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
            {agents.map((agent, idx) => {
              const delta = (agent?.score_b || 0) - (agent?.score_a || 0)
              const isSelected = selectedAgentId === agent?.id
              const rankInfo = rankChanges[agent?.id] || {}
              const rankChange = rankInfo.change || 0

              return (
                <Paper
                  key={agent?.id}
                  onClick={() => onSelectAgent?.(agent?.id)}
                  sx={{
                    p: 1.5,
                    borderRadius: 2,
                    border: isSelected ? `2px solid ${t.accent}` : `1px solid ${t.border}`,
                    bgcolor: isSelected ? '#fafaf8' : '#fff',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: 2,
                    transition: 'all 0.15s ease',
                    '&:hover': { borderColor: t.accent, bgcolor: '#fafaf8' },
                  }}
                >
                  {/* 排名 */}
                  <Box sx={{ minWidth: 32, textAlign: 'center' }}>
                    <Typography sx={{ fontSize: 14, fontWeight: 700, color: idx < 3 ? t.accent : t.textMuted }}>
                      {idx + 1}
                    </Typography>
                    {rankChange !== 0 && (
                      <Typography sx={{ fontSize: 10, color: rankChange > 0 ? '#5b8a72' : '#c9554d' }}>
                        {rankChange > 0 ? `↑${rankChange}` : `↓${Math.abs(rankChange)}`}
                      </Typography>
                    )}
                  </Box>

                  {/* 名称 */}
                  <Box sx={{ minWidth: 80 }}>
                    <Typography variant="body2" sx={{ fontWeight: 600, color: t.text }}>
                      {agent?.name}
                    </Typography>
                    <Typography variant="caption" sx={{ color: t.textMuted, fontSize: 10 }}>
                      {agent?.archetype || ''}
                    </Typography>
                  </Box>

                  {/* 热力图 */}
                  {isProfessional && heatmapData && (
                    <Box sx={{ flex: 1, height: 30 }}>
                      <HeatmapChart
                        data={{
                          agents: heatmapData.agents?.filter((a) => a.id === agent?.id),
                        }}
                        metric="mood"
                      />
                    </Box>
                  )}

                  {/* 分数 */}
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, minWidth: 160 }}>
                    <Box sx={{ textAlign: 'right' }}>
                      <Typography variant="caption" sx={{ color: '#6b7fd3', fontSize: 10 }}>A</Typography>
                      <Typography variant="body2" sx={{ fontWeight: 600, color: '#6b7fd3' }}>
                        {formatScore(agent?.score_a)}
                      </Typography>
                    </Box>
                    <Typography sx={{ color: t.textMuted, fontSize: 12 }}>→</Typography>
                    <Box sx={{ textAlign: 'right' }}>
                      <Typography variant="caption" sx={{ color: '#d97757', fontSize: 10 }}>B</Typography>
                      <Typography variant="body2" sx={{ fontWeight: 600, color: '#d97757' }}>
                        {formatScore(agent?.score_b)}
                      </Typography>
                    </Box>
                  </Box>

                  {/* 变化 */}
                  <Box sx={{ minWidth: 70, textAlign: 'right' }}>
                    <Chip
                      label={`${delta >= 0 ? '+' : ''}${formatScore(delta)}`}
                      size="small"
                      sx={{
                        bgcolor: delta >= 0 ? '#e8f5e9' : '#ffebee',
                        color: delta >= 0 ? '#2e7d32' : '#c62828',
                        fontWeight: 700,
                        fontSize: 12,
                        height: 24,
                      }}
                    />
                  </Box>
                </Paper>
              )
            })}
          </Box>
        </Box>
      )}
    </Box>
  )
}
