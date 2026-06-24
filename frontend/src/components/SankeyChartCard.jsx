import { useMemo } from 'react'

import { Box, Typography } from '@mui/material'
import { sankey, sankeyLinkHorizontal, sankeyCenter } from 'd3-sankey'

/**
 * Sankey图卡片组件
 *
 * 功能：
 * - 展示学生在A/B时间线中的流向
 * - 显示进步/退步的学生分布
 * - 使用d3-sankey库实现
 */
export function SankeyChartCard({ data, title = '学生流向分析' }) {
  const sankeyData = useMemo(() => {
    if (!data || !data.nodes || !data.links) return null

    const width = 600
    const height = 300

    const sankeyGenerator = sankey()
      .nodeId((d) => d.id)
      .nodeWidth(20)
      .nodePadding(10)
      .nodeAlign(sankeyCenter)
      .extent([[0, 0], [width, height]])

    try {
      const { nodes, links } = sankeyGenerator({
        nodes: data.nodes.map((d) => ({ ...d })),
        links: data.links.map((d) => ({ ...d })),
      })

      return { nodes, links, width, height }
    } catch (err) {
      console.error('Failed to generate sankey:', err)
      return null
    }
  }, [data])

  if (!sankeyData) {
    return (
      <Box sx={{
        bgcolor: 'var(--color-surface)',
        border: '1px solid var(--color-border)',
        borderRadius: 'var(--radius-xl)',
        boxShadow: 'var(--shadow-card)',
        p: 3,
        textAlign: 'center',
      }}>
        <Typography variant="subtitle2" sx={{ fontWeight: 700, color: 'var(--color-text)', mb: 1 }}>
          {title}
        </Typography>
        <Typography variant="body2" sx={{ color: 'var(--color-text-muted)' }}>
          暂无流向数据
        </Typography>
      </Box>
    )
  }

  return (
    <Box sx={{
      bgcolor: 'var(--color-surface)',
      border: '1px solid var(--color-border)',
      borderRadius: 'var(--radius-xl)',
      boxShadow: 'var(--shadow-card)',
      backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,0.5) 0%, transparent 100%)',
      overflow: 'hidden',
      transition: 'all 200ms ease',
      '&:hover': {
        boxShadow: 'var(--shadow-elevated)',
      },
    }}>
      <Box sx={{ px: 2, pt: 2, pb: 1 }}>
        <Typography variant="subtitle2" sx={{ fontWeight: 700, color: 'var(--color-text)' }}>
          {title}
        </Typography>
        <Typography variant="caption" sx={{ color: 'var(--color-text-muted)' }}>
          Timeline A → Timeline B
        </Typography>
      </Box>
      <Box sx={{ px: 1, pb: 1, overflow: 'auto' }}>
        <svg
          width={sankeyData.width}
          height={sankeyData.height}
          viewBox={`0 0 ${sankeyData.width} ${sankeyData.height}`}
          style={{ maxWidth: '100%', height: 'auto' }}
        >
          {/* 绘制连接线 */}
          {sankeyData.links.map((link, i) => (
            <path
              key={`link-${i}`}
              d={sankeyLinkHorizontal()(link)}
              fill="none"
              stroke={link.source.id.includes('进步') ? 'var(--color-success)' : link.source.id.includes('退步') ? 'var(--color-danger)' : 'var(--color-info)'}
              strokeWidth={Math.max(1, link.width)}
              strokeOpacity={0.5}
            />
          ))}

          {/* 绘制节点 */}
          {sankeyData.nodes.map((node, i) => (
            <g key={`node-${i}`}>
              <rect
                x={node.x0}
                y={node.y0}
                width={node.x1 - node.x0}
                height={Math.max(1, node.y1 - node.y0)}
                fill={node.id.includes('进步') ? 'var(--color-success)' : node.id.includes('退步') ? 'var(--color-danger)' : 'var(--color-info)'}
                rx={4}
              />
              <text
                x={node.x0 < sankeyData.width / 2 ? node.x0 - 5 : node.x1 + 5}
                y={(node.y0 + node.y1) / 2}
                dy="0.35em"
                textAnchor={node.x0 < sankeyData.width / 2 ? 'end' : 'start'}
                fontSize={11}
                fontWeight={600}
                fill="var(--color-text)"
              >
                {node.id} ({node.value})
              </text>
            </g>
          ))}
        </svg>
      </Box>
    </Box>
  )
}