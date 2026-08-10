import { useEffect, useMemo, useState } from 'react'

import { Box, Chip, Typography } from '@mui/material'
import { Users, TrendUp, Brain, BookOpen } from '@phosphor-icons/react'
import {
  LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Legend,
} from 'recharts'

import { agentsApi } from '../api/client'
import { extractNarrative, formatScore } from '../utils/format'

/**
 * 学生全面对比组件
 *
 * 三个维度的对比：
 * 1. 成绩趋势对比 - 折线图
 * 2. 心理状态对比 - 柱状图
 * 3. 决策对比 - 列表
 */

const COLORS = [
  '#6b7fd3', '#d97757', '#5b8a72', '#c9554d', '#b98538',
  '#8b5a5a', '#7c6b8a', '#4a8b6b', '#d4a76a', '#6b8b8b',
]

export function StudentComparison({ agents = [] }) {
  const [histories, setHistories] = useState({})
  const [selectedStudents, setSelectedStudents] = useState([])
  const [loading, setLoading] = useState(true)

  // 默认选择前5个学生
  useEffect(() => {
    if (agents.length > 0 && selectedStudents.length === 0) {
      setSelectedStudents(agents.slice(0, 5).map((a) => a.id))
    }
  }, [agents])

  // 获取选中学生的历史数据
  useEffect(() => {
    if (selectedStudents.length === 0) return

    setLoading(true)
    const fetchPromises = selectedStudents.map((id) =>
      agentsApi.history(id, {
        timeline: 'current',
        metrics: 'score,mood,anxiety_level,sleep_hours,study_hours,day',
        limit: 30,
      }).then((r) => ({ id, data: Array.isArray(r.data) ? r.data : [] }))
        .catch(() => ({ id, data: [] }))
    )

    Promise.all(fetchPromises).then((results) => {
      const newHistories = {}
      results.forEach(({ id, data }) => {
        newHistories[id] = data
      })
      setHistories(newHistories)
      setLoading(false)
    })
  }, [selectedStudents])

  // 成绩趋势数据
  const scoreTrendData = useMemo(() => {
    const maxLen = Math.max(...Object.values(histories).map((h) => h.length), 0)
    return Array.from({ length: maxLen }, (_, i) => {
      const row = { day: i + 1 }
      selectedStudents.forEach((id) => {
        const h = histories[id]
        if (h && h[i]) {
          row[id] = Number(h[i].score || 0)
        }
      })
      return row
    })
  }, [histories, selectedStudents])

  // 心理状态数据（最新一天）
  const psychData = useMemo(() => {
    return selectedStudents.map((id) => {
      const h = histories[id]
      const latest = h && h.length > 0 ? h[h.length - 1] : {}
      const agent = agents.find((a) => a.id === id)
      return {
        name: agent?.name || id,
        mood: Number((latest.mood || agent?.mood || 0).toFixed(2)),
        anxiety: Number((latest.anxiety_level || agent?.anxiety_level || 0).toFixed(2)),
        sleep: Number((latest.sleep_hours || agent?.sleep_hours || 0).toFixed(1)),
        study: Number((latest.study_hours || agent?.study_hours || 0).toFixed(1)),
      }
    })
  }, [histories, selectedStudents, agents])

  // 决策对比数据（最新一天）
  const decisionData = useMemo(() => {
    return selectedStudents.map((id) => {
      const h = histories[id]
      const latest = h && h.length > 0 ? h[h.length - 1] : {}
      const agent = agents.find((a) => a.id === id)
      return {
        id,
        name: agent?.name || id,
        decision: extractNarrative(agent?.last_decision || latest.decision) || '暂无决策',
        score: agent?.score || 0,
        mood: agent?.mood || 0.5,
      }
    })
  }, [histories, selectedStudents, agents])

  // 切换学生选择
  const toggleStudent = (id) => {
    setSelectedStudents((prev) => {
      if (prev.includes(id)) {
        return prev.filter((s) => s !== id)
      }
      if (prev.length >= 8) return prev // 最多选8个
      return [...prev, id]
    })
  }

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
      {/* 学生选择器 */}
      <Box>
        <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1, color: 'var(--color-text)' }}>
          选择对比学生（最多 8 人）
        </Typography>
        <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap' }}>
          {agents.map((agent) => (
            <Chip
              key={agent.id}
              label={agent.name || agent.id}
              size="small"
              onClick={() => toggleStudent(agent.id)}
              sx={{
                cursor: 'pointer',
                bgcolor: selectedStudents.includes(agent.id)
                  ? 'var(--color-accent-light)'
                  : 'var(--color-surface-muted)',
                color: selectedStudents.includes(agent.id)
                  ? 'var(--color-accent)'
                  : 'var(--color-text-muted)',
                fontWeight: 600,
                '&:hover': {
                  bgcolor: selectedStudents.includes(agent.id)
                    ? 'var(--color-accent-light)'
                    : 'var(--color-border)',
                },
              }}
            />
          ))}
        </Box>
      </Box>

      {loading ? (
        <Box sx={{ textAlign: 'center', py: 4 }}>
          <Typography sx={{ color: 'var(--color-text-muted)' }}>加载中...</Typography>
        </Box>
      ) : (
        <>
          {/* 成绩趋势对比 */}
          <ComparisonChart
            title="成绩趋势对比"
            subtitle={`${selectedStudents.length} 名学生`}
            icon={<TrendUp size={18} />}
          >
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={scoreTrendData}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border-light)" />
                <XAxis dataKey="day" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                {selectedStudents.map((id, i) => {
                  const agent = agents.find((a) => a.id === id)
                  return (
                    <Line
                      key={id}
                      type="monotone"
                      dataKey={id}
                      name={agent?.name || id}
                      stroke={COLORS[i % COLORS.length]}
                      strokeWidth={2}
                      dot={false}
                    />
                  )
                })}
              </LineChart>
            </ResponsiveContainer>
          </ComparisonChart>

          {/* 心理状态对比 */}
          <ComparisonChart
            title="心理状态对比"
            subtitle="情绪 · 焦虑 · 睡眠 · 学习"
            icon={<Brain size={18} />}
          >
            <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2 }}>
              <MiniBarChart
                data={psychData}
                dataKey="mood"
                label="情绪"
                color="var(--color-success)"
              />
              <MiniBarChart
                data={psychData}
                dataKey="anxiety"
                label="焦虑"
                color="var(--color-danger)"
              />
              <MiniBarChart
                data={psychData}
                dataKey="sleep"
                label="睡眠 (h)"
                color="var(--color-info)"
              />
              <MiniBarChart
                data={psychData}
                dataKey="study"
                label="学习 (h)"
                color="var(--color-accent)"
              />
            </Box>
          </ComparisonChart>

          {/* 决策对比 */}
          <ComparisonChart
            title="决策对比"
            subtitle="最近一天的决策"
            icon={<BookOpen size={18} />}
          >
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
              {decisionData.map((student, i) => (
                <Box
                  key={student.id}
                  sx={{
                    display: 'flex',
                    alignItems: 'flex-start',
                    gap: 1.5,
                    p: 1.5,
                    borderRadius: 'var(--radius-md)',
                    bgcolor: 'var(--color-surface-muted)',
                    border: '1px solid var(--color-border-light)',
                  }}
                >
                  <Box sx={{
                    width: 32, height: 32, borderRadius: '50%',
                    bgcolor: COLORS[i % COLORS.length] + '20',
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    fontWeight: 700, fontSize: 14,
                    color: COLORS[i % COLORS.length],
                    flexShrink: 0,
                  }}>
                    {student.name.charAt(0)}
                  </Box>
                  <Box sx={{ flex: 1, minWidth: 0 }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 0.5 }}>
                      <Typography variant="caption" sx={{ fontWeight: 600, color: 'var(--color-text)' }}>
                        {student.name}
                      </Typography>
                      <Typography variant="caption" sx={{ color: 'var(--color-text-muted)' }}>
                        {formatScore(student.score)} · {student.mood.toFixed(2)}
                      </Typography>
                    </Box>
                    <Typography variant="body2" sx={{
                      color: 'var(--color-text-secondary)',
                      lineHeight: 1.5,
                      display: '-webkit-box',
                      WebkitLineClamp: 2,
                      WebkitBoxOrient: 'vertical',
                      overflow: 'hidden',
                    }}>
                      {student.decision}
                    </Typography>
                  </Box>
                </Box>
              ))}
            </Box>
          </ComparisonChart>
        </>
      )}
    </Box>
  )
}


/**
 * 对比图表容器
 */
function ComparisonChart({ title, subtitle, icon, children }) {
  return (
    <Box sx={{
      bgcolor: 'var(--color-surface)',
      border: '1px solid var(--color-border)',
      borderRadius: 'var(--radius-xl)',
      boxShadow: 'var(--shadow-card)',
      overflow: 'hidden',
    }}>
      <Box sx={{ px: 2, pt: 2, pb: 1, display: 'flex', alignItems: 'center', gap: 1 }}>
        <Box sx={{ color: 'var(--color-accent)' }}>{icon}</Box>
        <Box>
          <Typography variant="subtitle2" sx={{ fontWeight: 700, color: 'var(--color-text)' }}>
            {title}
          </Typography>
          <Typography variant="caption" sx={{ color: 'var(--color-text-muted)' }}>
            {subtitle}
          </Typography>
        </Box>
      </Box>
      <Box sx={{ px: 2, pb: 2 }}>
        {children}
      </Box>
    </Box>
  )
}


/**
 * 迷你柱状图
 */
function MiniBarChart({ data, dataKey, label, color }) {
  return (
    <Box>
      <Typography variant="caption" sx={{ fontWeight: 600, color: 'var(--color-text-muted)', mb: 0.5, display: 'block' }}>
        {label}
      </Typography>
      <ResponsiveContainer width="100%" height={120}>
        <BarChart data={data} layout="vertical">
          <XAxis type="number" domain={[0, 1]} tick={{ fontSize: 10 }} hide />
          <YAxis type="category" dataKey="name" width={50} tick={{ fontSize: 10 }} />
          <Tooltip />
          <Bar dataKey={dataKey} fill={color} radius={[0, 4, 4, 0]} barSize={12} />
        </BarChart>
      </ResponsiveContainer>
    </Box>
  )
}
