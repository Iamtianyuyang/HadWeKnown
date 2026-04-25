import { useState } from 'react'

import { Box, Chip } from '@mui/material'
import { PolarAngleAxis, PolarGrid, Radar, RadarChart, ResponsiveContainer, Tooltip } from 'recharts'

import { ChartErrorBoundary } from './ChartErrorBoundary'

import { roundToHalf } from '../utils/format'

const SUBJECT_LABELS = {
  chinese: '语文',
  math: '数学',
  english: '英语',
  physics: '物理',
  chemistry: '化学',
  biology: '生物',
}

function getScore(source, key) {
  const row = source?.[key]
  const score = typeof row === 'object' ? row?.score : row
  return roundToHalf(Number(score || 0))
}

export function SubjectRadarChart({ baseScores = {}, liveScores = {}, examScores = {} }) {
  const [showBaseline, setShowBaseline] = useState(true)
  const [showCurrent, setShowCurrent] = useState(true)
  const [showExam, setShowExam] = useState(false)

  const layersActive = [showBaseline, showCurrent, showExam].filter(Boolean).length

  const hasExam = Object.keys(examScores).length > 0

  const subjectKeys = Object.keys(SUBJECT_LABELS)
  const data = subjectKeys.map((key) => ({
    subject: SUBJECT_LABELS[key],
    baseline: getScore(baseScores, key),
    current: getScore(liveScores, key),
    exam: getScore(examScores, key),
  }))

  return (
    <div style={{ width: '100%', height: 300 }}>
      <Box sx={{ display: 'flex', gap: 1, mb: 1, flexWrap: 'wrap' }}>
        <Chip
          label="原始成绩"
          size="small"
          onClick={() => {
            if (layersActive <= 1 && showBaseline) return
            setShowBaseline((v) => !v)
          }}
          sx={{
            bgcolor: showBaseline ? '#d7d0c8' : 'transparent',
            color: showBaseline ? '#1a1a1a' : '#9e9e9e',
            border: '1px solid #d7d0c8',
            cursor: 'pointer',
          }}
        />
        <Chip
          label="当前成绩"
          size="small"
          onClick={() => {
            if (layersActive <= 1 && showCurrent) return
            setShowCurrent((v) => !v)
          }}
          sx={{
            bgcolor: showCurrent ? '#d97757' + '22' : 'transparent',
            color: showCurrent ? '#d97757' : '#9e9e9e',
            border: '1px solid #d97757',
            cursor: 'pointer',
          }}
        />
        {hasExam && (
          <Chip
            label="高考成绩"
            size="small"
            onClick={() => {
              if (layersActive <= 1 && showExam) return
              setShowExam((v) => !v)
            }}
            sx={{
              bgcolor: showExam ? '#6b7fd3' + '22' : 'transparent',
              color: showExam ? '#6b7fd3' : '#9e9e9e',
              border: '1px solid #6b7fd3',
              cursor: 'pointer',
            }}
          />
        )}
      </Box>
      <ChartErrorBoundary>
        <ResponsiveContainer>
          {data.length > 0 ? (
            <RadarChart data={data} outerRadius="72%">
          <PolarGrid stroke="#e8e5e0" />
          <PolarAngleAxis dataKey="subject" tick={{ fill: '#6b645c', fontSize: 12 }} />
          <Tooltip />
          {showBaseline && (
            <Radar
              name="原始成绩"
              dataKey="baseline"
              stroke="#b9b1a8"
              fill="#d7d0c8"
              fillOpacity={0.28}
            />
          )}
          {showCurrent && (
            <Radar
              name="当前成绩"
              dataKey="current"
              stroke="#d97757"
              fill="#d97757"
              fillOpacity={0.22}
            />
          )}
          {hasExam && showExam && (
            <Radar
              name="高考成绩"
              dataKey="exam"
              stroke="#6b7fd3"
              fill="#6b7fd3"
              fillOpacity={0.22}
            />
          )}
          </RadarChart>
          ) : (
          <Box sx={{ textAlign: 'center', py: 4, color: '#6b645c' }}>暂无数据</Box>
          )}
        </ResponsiveContainer>
      </ChartErrorBoundary>
    </div>
  )
}
