import { useMemo } from 'react'

import { Box, Typography } from '@mui/material'

/**
 * 学生关系图组件
 *
 * 功能：
 * - 展示学生之间的互动关系（互助/竞争/社交）
 * - 使用力导向图布局
 * - 颜色和线宽表示关系强度
 */
export function StudentRelationshipGraph({ data, title = '学生关系网络' }) {
  const graphData = useMemo(() => {
    if (!data || !data.students || !data.relationships) return null

    const width = 600
    const height = 400
    const centerX = width / 2
    const centerY = height / 2
    const radius = 150

    // 计算每个学生的位置（圆形布局）
    const students = data.students.map((student, index) => {
      const angle = (2 * Math.PI * index) / data.students.length
      return {
        id: student.id,
        name: student.name,
        x: centerX + radius * Math.cos(angle),
        y: centerY + radius * Math.sin(angle),
        score: student.score || 0,
        mood: student.mood || 0,
      }
    })

    // 计算关系线
    const relationships = data.relationships.map((rel) => ({
      source: students.find((s) => s.id === rel.source_id),
      target: students.find((s) => s.id === rel.target_id),
      type: rel.type, // 'help', 'compete', 'social'
      strength: rel.strength || 1,
    })).filter((rel) => rel.source && rel.target)

    return { students, relationships, width, height, centerX, centerY }
  }, [data])

  const getRelationshipColor = (type) => {
    switch (type) {
      case 'help': return 'var(--color-success)'
      case 'compete': return 'var(--color-danger)'
      case 'social': return 'var(--color-info)'
      default: return 'var(--color-text-muted)'
    }
  }

  const getStudentColor = (score) => {
    if (score >= 650) return 'var(--color-success)' // S级
    if (score >= 600) return 'var(--color-info)' // A级
    if (score >= 550) return 'var(--color-warning)' // B级
    return 'var(--color-danger)' // C/D/F级
  }

  if (!graphData) {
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
          暂无关系数据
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
          互助 (绿) / 竞争 (红) / 社交 (蓝)
        </Typography>
      </Box>
      <Box sx={{ px: 1, pb: 1, overflow: 'auto' }}>
        <svg
          width={graphData.width}
          height={graphData.height}
          viewBox={`0 0 ${graphData.width} ${graphData.height}`}
          style={{ maxWidth: '100%', height: 'auto' }}
        >
          {/* 绘制关系线 */}
          {graphData.relationships.map((rel, i) => (
            <line
              key={`rel-${i}`}
              x1={rel.source.x}
              y1={rel.source.y}
              x2={rel.target.x}
              y2={rel.target.y}
              stroke={getRelationshipColor(rel.type)}
              strokeWidth={Math.max(1, rel.strength)}
              strokeOpacity={0.6}
            />
          ))}

          {/* 绘制学生节点 */}
          {graphData.students.map((student, i) => (
            <g key={`student-${i}`}>
              <circle
                cx={student.x}
                cy={student.y}
                r={20}
                fill={getStudentColor(student.score)}
                stroke="var(--color-surface)"
                strokeWidth={2}
              />
              <text
                x={student.x}
                y={student.y}
                dy="0.35em"
                textAnchor="middle"
                fontSize={10}
                fontWeight={600}
                fill="#fff"
              >
                {student.name?.slice(0, 2)}
              </text>
            </g>
          ))}
        </svg>
      </Box>
    </Box>
  )
}