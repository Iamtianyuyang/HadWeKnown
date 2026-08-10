import axios from 'axios'

const getBaseURL = () => {
  const host = import.meta.env.VITE_API_HOST || `${window.location.hostname}:8000`
  // https 页面必须用 https 调 API，否则被浏览器混合内容拦截
  const proto = window.location.protocol === 'https:' ? 'https' : 'http'
  return `${proto}://${host}`
}

export const api = axios.create({
  baseURL: getBaseURL(),
  timeout: 60000,
})

// F7: 统一错误处理 — 派发全局事件供 UI 提示（App 监听显示 Snackbar）
api.interceptors.response.use(
  (res) => res,
  (error) => {
    const detail = error.response?.data?.detail || error.response?.data?.message
    const msg = detail || error.message || '请求失败'
    if (error.code !== 'ECONNABORTED' || msg) {
      window.dispatchEvent(new CustomEvent('api-error', { detail: msg }))
    }
    return Promise.reject(error)
  }
)

export const simulationApi = {
  getStatus: () => api.get('/simulation/status'),
  getConfig: () => api.get('/simulation/config'),
  getLogs: (params) => api.get('/simulation/logs', { params }),
  getLlmStats: () => api.get('/simulation/llm-stats'),
  getDaySummary: () => api.get('/simulation/day-summary'),
  getHeatmapData: (params) => api.get('/simulation/heatmap-data', { params }),
  getEvents: () => api.get('/simulation/events'),
  start: (payload) => api.post('/simulation/start', payload),
  pause: () => api.post('/simulation/pause'),
  resume: () => api.post('/simulation/resume'),
  stop: () => api.post('/simulation/stop'),
  rollback: () => api.post('/simulation/rollback'),
  snapshot: (tag) => api.post('/simulation/snapshot', null, { params: { tag } }),
  saveConfig: (payload) => api.post('/simulation/config', payload),
  setSpeed: (speed) => api.post('/simulation/speed', { speed }),
  reset: () => api.post('/simulation/reset'),
  stepOnce: () => api.post('/simulation/step-once'),
  getSessions: () => api.get('/simulation/sessions'),
  getSession: (sessionId) => api.get(`/simulation/sessions/${sessionId}`),
  loadSession: (sessionId) => api.post(`/simulation/sessions/${sessionId}/load`),
  deleteSession: (sessionId) => api.delete(`/simulation/sessions/${sessionId}`),
  saveCurrentSession: (name) => api.post('/simulation/sessions/save-current', { name }),
  createSession: (name, description) => api.post('/simulation/sessions', { name, description }),
  getSessionReplayDays: (sessionId, timeline) => api.get(`/simulation/sessions/${sessionId}/replay/${timeline}/days`),
  getSessionReplayDay: (sessionId, timeline, day) => api.get(`/simulation/sessions/${sessionId}/replay/${timeline}/day/${day}`),
  getTeacherInteractions: (params) => api.get('/simulation/teacher-interactions', { params }),
  createTeacherInteraction: (payload) => api.post('/simulation/teacher-interactions', payload),
}

export const resultsApi = {
  getCompare: () => api.get('/results/compare'),
  getSankey: () => api.get('/results/compare/sankey'),
  getCausalChains: (topN = 3) => api.get('/results/causal-chains', { params: { top_n: topN } }),
  exportMarkdown: () => api.get('/results/export/markdown', { responseType: 'blob', timeout: 120000 }),
  exportJson: () => api.get('/results/export/json'),
  getGroupStats: () => api.get('/results/group-stats'),
  getKeyEvents: (topN = 20) => api.get('/results/key-events', { params: { top_n: topN } }),
  getReplayDays: (timeline) => api.get(`/results/replay/${timeline}/days`),
  getReplayDay: (timeline, day) => api.get(`/results/replay/${timeline}/day/${day}`),
  getAgentTimeline: (agentId) => api.get(`/results/agents/${agentId}/timeline`),
}

export const agentsApi = {
  list: (params) => api.get('/agents', { params }),
  roster: (params) => api.get('/agents/roster', { params }),
  get: (agentId) => api.get(`/agents/${agentId}`),
  history: (agentId, params) => api.get(`/agents/${agentId}/history`, { params }),
  getRelationships: () => api.get('/agents/relationships'),
}

export const scenariosApi = {
  getTemplates: () => api.get('/scenarios/templates'),
  getTemplate: (id) => api.get(`/scenarios/templates/${id}`),
  generateScenario: (data) => api.post('/scenarios/generate', data),
  generateAgents: (data) => api.post('/scenarios/generate/agents', data),
  generateEvents: (data) => api.post('/scenarios/generate/events', data),
}
