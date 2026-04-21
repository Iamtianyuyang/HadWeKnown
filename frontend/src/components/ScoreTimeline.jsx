import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

export function ScoreTimeline({ data }) {
  return (
    <div style={{ width: '100%', height: 260 }}>
      <ResponsiveContainer>
        <LineChart data={data}>
          <Line dataKey="score_a" stroke="#7F77DD" dot={false} name="A" />
          <Line dataKey="score_b" stroke="#1D9E75" dot={false} name="B" strokeDasharray="5 5" />
          <XAxis dataKey="day" />
          <YAxis domain={[200, 750]} />
          <Tooltip />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
