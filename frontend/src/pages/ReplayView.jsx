import { ReplayPanel } from '../components/ReplayPanel'

export function ReplayView({ replayHint, dayCache }) {
  const cachedA = Object.keys(dayCache?.A || {}).length
  const cachedB = Object.keys(dayCache?.B || {}).length

  return (
    <div className="page">
      <div className="panel">
        <div className="row" style={{ marginBottom: 12 }}>
          <div className="panel-title">历史回放</div>
          <span className="badge">工作台已展开</span>
        </div>
        <div className="stat-sub">
          {replayHint || '可加载会话、切换 A/B 时间线、按天回放并查看学生记忆轨迹。'}
        </div>
        <div className="stat-sub" style={{ marginTop: 8 }}>
          当前内存缓存：A {cachedA} 天 / B {cachedB} 天
        </div>
      </div>
      <ReplayPanel />
    </div>
  )
}
