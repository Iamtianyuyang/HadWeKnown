import { PolarAngleAxis, PolarGrid, Radar, RadarChart, ResponsiveContainer } from 'recharts'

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
  return Number(score || 0)
}

export function SubjectRadarChart({ baseScores = {}, liveScores = {} }) {
  const subjectKeys = Object.keys(SUBJECT_LABELS)
  const data = subjectKeys.map((key) => ({
    subject: SUBJECT_LABELS[key],
    baseline: getScore(baseScores, key),
    current: getScore(liveScores, key),
  }))

  return (
    <div style={{ width: '100%', height: 260 }}>
      <ResponsiveContainer>
        <RadarChart data={data} outerRadius="72%">
          <PolarGrid stroke="#e8e5e0" />
          <PolarAngleAxis dataKey="subject" tick={{ fill: '#6b645c', fontSize: 12 }} />
          <Radar
            name="基线"
            dataKey="baseline"
            stroke="#b9b1a8"
            fill="#d7d0c8"
            fillOpacity={0.28}
          />
          <Radar
            name="当前"
            dataKey="current"
            stroke="#d97757"
            fill="#d97757"
            fillOpacity={0.22}
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  )
}
