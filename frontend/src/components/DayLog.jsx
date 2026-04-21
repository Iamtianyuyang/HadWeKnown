export function DayLog({ dayData }) {
  if (!dayData) return <div className="log">等待实时数据...</div>
  return (
    <div className="log">
      <div>{`Day ${dayData.day} | Timeline ${dayData.timeline}`}</div>
      <div>{`Event: ${dayData.event || '无'}`}</div>
      <hr />
      {(dayData.agents || []).slice(0, 8).map((a) => (
        <div key={a.id}>{`${a.name} | ${Number(a.score).toFixed(0)} | mood ${Number(a.mood).toFixed(2)} | ${a.last_decision || ''}`}</div>
      ))}
    </div>
  )
}
