import { useEffect, useState } from 'react'

import {
  Box, Button, Chip, Dialog, DialogContent, DialogTitle,
  FormControl, IconButton, InputLabel, MenuItem, Select,
  Tab, Tabs, TextField, Typography,
} from '@mui/material'
import { X, Play, Pause, Stop, ArrowCounterClockwise, Camera, Gear, BookOpen, Users, FolderOpen, Download, Chats, CaretRight } from '@phosphor-icons/react'

import { simulationApi, scenariosApi, resultsApi } from '../api/client'
import { ScenarioDetailDialog } from './ScenarioDetailDialog'
import { SessionManager } from './SessionManager'
import { TeacherInteractionPanel } from './TeacherInteractionPanel'

/**
 * 控制台弹窗
 *
 * 功能：
 * - 场景选择（预设 + 自定义）
 * - 仿真参数配置（天数、学生数量等）
 * - 仿真控制（启动/暂停/停止/回溯）
 * - LLM 状态监控
 */
export function RunControlDialog({
  open, onClose, status, settings, onSettingsChange, onSaveSettings,
  onStart, onPause, onResume, onStepOnce, onStop, onRollback, onSnapshot, onReset,
  speed, onSpeedChange, onSave, llmStatus,
  autoRunB, onToggleAutoRunB, onLoadSession,
}) {
  const [tab, setTab] = useState(0)
  const [templates, setTemplates] = useState([])
  const [selectedTemplate, setSelectedTemplate] = useState('gaokao')
  const [agentCount, setAgentCount] = useState(20)
  const [customScenario, setCustomScenario] = useState('')
  const [generating, setGenerating] = useState(false)
  const [llmStats, setLlmStats] = useState(null)
  const [sessionManagerOpen, setSessionManagerOpen] = useState(false)
  const [teacherInteractionOpen, setTeacherInteractionOpen] = useState(false)
  const [scenarioDetailOpen, setScenarioDetailOpen] = useState(false)
  const [selectedTemplateId, setSelectedTemplateId] = useState(null)
  const [exporting, setExporting] = useState(false)

  const isRunning = status?.status === 'running'
  const isPaused = status?.status === 'paused'
  const isDoneA = status?.status === 'done_a'
  const isDoneAll = status?.status === 'done'

  // 加载场景模板
  useEffect(() => {
    if (!open) return
    scenariosApi.getTemplates().then((r) => {
      setTemplates(r.data || [])
    }).catch(() => {})
  }, [open])

  // 定期获取 LLM 统计
  useEffect(() => {
    if (!open) return
    const fetchStats = () => {
      simulationApi.getLlmStats().then((r) => {
        setLlmStats(r.data)
      }).catch(() => {})
    }
    fetchStats()
    const interval = setInterval(fetchStats, 3000)
    return () => clearInterval(interval)
  }, [open, isRunning])

  // 选择模板
  const handleSelectTemplate = (templateId) => {
    setSelectedTemplate(templateId)
    const template = templates.find((t) => t.id === templateId)
    if (template) {
      setAgentCount(template.agent_count)
      onSettingsChange('end_day', template.total_days)
    }
  }

  // 生成自定义场景
  const handleGenerateScenario = async () => {
    if (!customScenario.trim()) return
    setGenerating(true)
    try {
      const res = await scenariosApi.generateScenario({
        description: customScenario,
        agent_count: agentCount,
        total_days: settings.end_day || 365,
      })
      const data = res.data
      setSelectedTemplate(data.id || 'custom')
      setTemplates((prev) => [...prev, data])
    } catch (err) {
      console.error('Failed to generate scenario:', err)
    } finally {
      setGenerating(false)
    }
  }

  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth="md"
      fullWidth
      PaperProps={{
        sx: {
          borderRadius: 'var(--radius-xl)',
          bgcolor: 'var(--color-surface)',
          border: '1px solid var(--color-border)',
          maxHeight: '85vh',
        },
      }}
    >
      <DialogTitle sx={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        borderBottom: '1px solid var(--color-border)',
        pb: 2,
      }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <Gear size={22} weight="bold" style={{ color: 'var(--color-accent)' }} />
          <Typography variant="h6" sx={{ fontWeight: 700 }}>控制台</Typography>
        </Box>
        <IconButton onClick={onClose}><X size={20} /></IconButton>
      </DialogTitle>

      {/* 标签页 */}
      <Tabs
        value={tab}
        onChange={(_, v) => setTab(v)}
        sx={{
          borderBottom: '1px solid var(--color-border)',
          px: 2,
          '& .MuiTab-root': { minHeight: 44, textTransform: 'none', fontWeight: 600, fontSize: 13 },
        }}
      >
        <Tab label="场景选择" icon={<BookOpen size={16} />} iconPosition="start" />
        <Tab label="参数配置" icon={<Gear size={16} />} iconPosition="start" />
        <Tab label="运行控制" icon={<Play size={16} />} iconPosition="start" />
        <Tab label="会话管理" icon={<FolderOpen size={16} />} iconPosition="start" />
        <Tab label="数据导出" icon={<Download size={16} />} iconPosition="start" />
      </Tabs>

      <DialogContent sx={{ p: 3 }}>
        {/* 场景选择 */}
        {tab === 0 && (
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
            {/* 预设场景 */}
            <Box>
              <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1.5 }}>预设场景</Typography>
              <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 1.5 }}>
                {templates.map((t) => (
                  <Box
                    key={t.id}
                    onClick={() => handleSelectTemplate(t.id)}
                    sx={{
                      p: 2,
                      borderRadius: 'var(--radius-md)',
                      border: selectedTemplate === t.id
                        ? '2px solid var(--color-accent)'
                        : '1px solid var(--color-border)',
                      bgcolor: selectedTemplate === t.id
                        ? 'var(--color-accent-light)'
                        : 'var(--color-surface-muted)',
                      cursor: 'pointer',
                      transition: 'all 150ms ease',
                      '&:hover': { borderColor: 'var(--color-accent)' },
                    }}
                  >
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 0.5 }}>
                      <Typography sx={{ fontSize: 20 }}>{t.icon}</Typography>
                      <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>{t.name}</Typography>
                    </Box>
                    <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', display: 'block', mb: 1 }}>
                      {t.description?.slice(0, 60)}...
                    </Typography>
                    <Box sx={{ display: 'flex', gap: 0.5, alignItems: 'center' }}>
                      <Chip label={`${t.agent_count} 角色`} size="small" sx={{ fontSize: 10, height: 20 }} />
                      <Chip label={`${t.total_days} 天`} size="small" sx={{ fontSize: 10, height: 20 }} />
                      <Button
                        size="small"
                        onClick={(e) => {
                          e.stopPropagation()
                          setSelectedTemplateId(t.id)
                          setScenarioDetailOpen(true)
                        }}
                        sx={{
                          ml: 'auto',
                          fontSize: 10,
                          textTransform: 'none',
                          color: 'var(--color-accent)',
                          minWidth: 'auto',
                          p: 0,
                        }}
                      >
                        查看详情
                      </Button>
                    </Box>
                  </Box>
                ))}
              </Box>
            </Box>

            {/* 自定义场景 */}
            <Box>
              <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1.5 }}>AI 生成自定义场景</Typography>
              <Box sx={{ display: 'flex', gap: 1 }}>
                <TextField
                  fullWidth
                  size="small"
                  placeholder="描述你想要的场景，如：大学生的考研生活..."
                  value={customScenario}
                  onChange={(e) => setCustomScenario(e.target.value)}
                  sx={{ '& .MuiOutlinedInput-root': { borderRadius: 'var(--radius-md)' } }}
                />
                <Button
                  variant="contained"
                  disabled={!customScenario.trim() || generating}
                  onClick={handleGenerateScenario}
                  sx={{ borderRadius: 'var(--radius-md)', textTransform: 'none', fontWeight: 600, whiteSpace: 'nowrap' }}
                >
                  {generating ? '生成中...' : '生成'}
                </Button>
              </Box>
            </Box>

            {/* AI 增强功能 */}
            {selectedTemplate && (
              <Box>
                <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1.5 }}>AI 增强功能</Typography>
                <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                  <Button
                    variant="outlined"
                    disabled={generating}
                    onClick={async () => {
                      setGenerating(true)
                      try {
                        const res = await scenariosApi.generateAgents({
                          template_id: selectedTemplate,
                          count: 5,
                          description: '添加新的学生角色',
                        })
                        if (res.data) {
                          setTemplates((prev) => prev.map((t) =>
                            t.id === selectedTemplate
                              ? { ...t, agents: [...(t.agents || []), ...(res.data.agents || [])] }
                              : t
                          ))
                        }
                      } catch (err) {
                        console.error('Failed to generate agents:', err)
                      } finally {
                        setGenerating(false)
                      }
                    }}
                    sx={{ borderRadius: 'var(--radius-md)', textTransform: 'none', fontWeight: 600 }}
                  >
                    {generating ? '生成中...' : '添加角色'}
                  </Button>
                  <Button
                    variant="outlined"
                    disabled={generating}
                    onClick={async () => {
                      setGenerating(true)
                      try {
                        const res = await scenariosApi.generateEvents({
                          template_id: selectedTemplate,
                          count: 5,
                          description: '添加新的事件',
                        })
                        if (res.data) {
                          setTemplates((prev) => prev.map((t) =>
                            t.id === selectedTemplate
                              ? { ...t, events: [...(t.events || []), ...(res.data.events || [])] }
                              : t
                          ))
                        }
                      } catch (err) {
                        console.error('Failed to generate events:', err)
                      } finally {
                        setGenerating(false)
                      }
                    }}
                    sx={{ borderRadius: 'var(--radius-md)', textTransform: 'none', fontWeight: 600 }}
                  >
                    {generating ? '生成中...' : '添加事件'}
                  </Button>
                </Box>
              </Box>
            )}
          </Box>
        )}

        {/* 参数配置 */}
        {tab === 1 && (
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2.5 }}>
            {/* 学生数量 */}
            <Box>
              <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>学生数量</Typography>
              <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                {[5, 10, 15, 20, 30, 50].map((n) => (
                  <Chip
                    key={n}
                    label={`${n} 人`}
                    size="small"
                    onClick={() => setAgentCount(n)}
                    sx={{
                      cursor: 'pointer',
                      bgcolor: agentCount === n ? 'var(--color-accent)' : 'var(--color-surface-muted)',
                      color: agentCount === n ? 'var(--color-text-inverse)' : 'var(--color-text-muted)',
                      fontWeight: 600,
                    }}
                  />
                ))}
              </Box>
            </Box>

            {/* 仿真参数 */}
            <Box>
              <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>仿真参数</Typography>
              <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1.5 }}>
                <TextField
                  size="small"
                  label="起始天"
                  type="number"
                  value={settings.start_day ?? 0}
                  onChange={(e) => onSettingsChange('start_day', Number(e.target.value))}
                  sx={{ '& .MuiOutlinedInput-root': { borderRadius: 'var(--radius-md)' } }}
                />
                <TextField
                  size="small"
                  label="结束天"
                  type="number"
                  value={settings.end_day ?? 10}
                  onChange={(e) => onSettingsChange('end_day', Number(e.target.value))}
                  sx={{ '& .MuiOutlinedInput-root': { borderRadius: 'var(--radius-md)' } }}
                />
                <TextField
                  size="small"
                  label="回溯天"
                  type="number"
                  value={settings.rewind_day ?? 5}
                  onChange={(e) => onSettingsChange('rewind_day', Number(e.target.value))}
                  sx={{ '& .MuiOutlinedInput-root': { borderRadius: 'var(--radius-md)' } }}
                />
                <TextField
                  size="small"
                  label="请求间隔 (秒)"
                  type="number"
                  value={settings.request_interval_seconds ?? 0}
                  onChange={(e) => onSettingsChange('request_interval_seconds', Number(e.target.value))}
                  sx={{ '& .MuiOutlinedInput-root': { borderRadius: 'var(--radius-md)' } }}
                />
                <TextField
                  size="small"
                  label="随机种子"
                  value={settings.rng_seed ?? ''}
                  onChange={(e) => onSettingsChange('rng_seed', e.target.value === '' ? '' : Number(e.target.value))}
                  sx={{ '& .MuiOutlinedInput-root': { borderRadius: 'var(--radius-md)' } }}
                />
              </Box>
            </Box>

            {/* 自动运行 */}
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
              <Box
                onClick={onToggleAutoRunB}
                sx={{
                  width: 40, height: 22, borderRadius: 11, cursor: 'pointer', position: 'relative',
                  bgcolor: autoRunB ? 'var(--color-success)' : 'var(--color-border)',
                  transition: 'background 200ms ease',
                }}
              >
                <Box sx={{
                  width: 18, height: 18, borderRadius: '50%', bgcolor: '#fff', position: 'absolute', top: 2,
                  transition: 'left 200ms ease', left: autoRunB ? 20 : 2,
                  boxShadow: '0 1px 3px rgba(0,0,0,0.2)',
                }} />
              </Box>
              <Typography variant="body2" sx={{ color: 'var(--color-text-secondary)' }}>
                A 完成后自动运行 B
              </Typography>
            </Box>

            {/* 测试模式 */}
            <Box sx={{
              p: 2,
              borderRadius: 'var(--radius-md)',
              border: '1px solid var(--color-warning)',
              bgcolor: 'var(--color-warning-light)',
            }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'var(--color-warning)' }}>
                  测试模式
                </Typography>
                <Chip label="无需API" size="small" sx={{ height: 18, fontSize: 10, fontWeight: 600 }} />
              </Box>
              <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', display: 'block', mb: 1.5 }}>
                启用测试模式后，将使用本地模拟逻辑生成学生决策，不需要调用大模型 API。适合快速测试和调试。
              </Typography>
              <Button
                variant="outlined"
                size="small"
                onClick={async () => {
                  try {
                    // 直接发送切换请求
                    await simulationApi.saveConfig({
                      llm_request: {
                        request_type: 'mock'
                      }
                    })
                    
                    alert('已切换到测试模式')
                  } catch (err) {
                    console.error('Failed to toggle test mode:', err)
                    alert('切换失败: ' + (err.message || '未知错误'))
                  }
                }}
                sx={{ borderRadius: 'var(--radius-md)', textTransform: 'none', fontWeight: 600 }}
              >
                启用测试模式
              </Button>
            </Box>
          </Box>
        )}

        {/* 运行控制 */}
        {tab === 2 && (
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2.5 }}>
            {/* 状态 */}
            <Box sx={{
              p: 2, borderRadius: 'var(--radius-md)',
              border: '1px solid var(--color-border)',
              bgcolor: 'var(--color-surface-muted)',
            }}>
              <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>
                  Timeline {status?.timeline || 'A'}
                </Typography>
                <Chip
                  label={isRunning ? '运行中' : isPaused ? '已暂停' : isDoneAll ? '已完成' : isDoneA ? 'A 完成' : '空闲'}
                  size="small"
                  sx={{
                    bgcolor: isRunning ? 'var(--color-success-light)' : isDoneAll ? 'var(--color-info-light)' : 'var(--color-surface-muted)',
                    color: isRunning ? 'var(--color-success)' : isDoneAll ? 'var(--color-info)' : 'var(--color-text-muted)',
                    fontWeight: 600,
                  }}
                />
              </Box>
              <Typography variant="caption" sx={{ color: 'var(--color-text-muted)' }}>
                Day {status?.current_day || 0} / {status?.total_days || 365}
              </Typography>
            </Box>

            {/* 控制按钮 */}
            <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 1 }}>
              <ControlButton
                icon={<Play size={18} />}
                label="启动"
                disabled={isRunning || isPaused}
                onClick={onStart}
                variant="primary"
              />
              <ControlButton
                icon={<Pause size={18} />}
                label="暂停"
                disabled={!isRunning}
                onClick={onPause}
              />
              <ControlButton
                icon={<CaretRight size={18} />}
                label="单步"
                disabled={!isPaused}
                onClick={onStepOnce}
              />
              <ControlButton
                icon={<Stop size={18} />}
                label="停止"
                disabled={!isRunning && !isPaused}
                onClick={onStop}
                variant="danger"
              />
              <ControlButton
                icon={<ArrowCounterClockwise size={18} />}
                label="回溯"
                disabled={!isDoneA}
                onClick={onRollback}
              />
              <ControlButton
                icon={<Camera size={18} />}
                label="快照"
                disabled={!isRunning && !isPaused && !isDoneA}
                onClick={onSnapshot}
              />
              <ControlButton
                icon={<Chats size={18} />}
                label="教师互动"
                disabled={!isRunning && !isPaused}
                onClick={() => setTeacherInteractionOpen(true)}
              />
              <ControlButton
                icon={<ArrowCounterClockwise size={18} />}
                label="重置"
                disabled={isRunning || isPaused}
                onClick={onReset}
                variant="danger"
              />
            </Box>

            {/* 速度控制 */}
            <Box>
              <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', mb: 0.5, display: 'block' }}>
                仿真速度
              </Typography>
              <Box sx={{ display: 'flex', gap: 0.5 }}>
                {[
                  { value: 'normal', label: '正常' },
                  { value: 'fast', label: '加速' },
                  { value: 'max', label: '最快' },
                ].map((s) => (
                  <Chip
                    key={s.value}
                    label={s.label}
                    size="small"
                    onClick={() => onSpeedChange(s.value)}
                    disabled={!isRunning && !isPaused}
                    sx={{
                      cursor: 'pointer',
                      bgcolor: speed === s.value ? 'var(--color-accent)' : 'var(--color-surface-muted)',
                      color: speed === s.value ? 'var(--color-text-inverse)' : 'var(--color-text-muted)',
                      fontWeight: 600,
                    }}
                  />
                ))}
              </Box>
            </Box>

            {/* LLM 状态 */}
            <Box sx={{
              p: 2, borderRadius: 'var(--radius-md)',
              border: '1px solid var(--color-border)',
              bgcolor: 'var(--color-surface-muted)',
            }}>
              <Typography variant="caption" sx={{ fontWeight: 600, color: 'var(--color-text)', display: 'block', mb: 1 }}>
                LLM 状态
              </Typography>
              <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 1 }}>
                <StatMini label="请求次数" value={llmStats?.calls_total ?? llmStatus?.total_requests ?? 0} />
                <StatMini label="错误次数" value={llmStats?.errors_total ?? llmStatus?.errors ?? 0} />
                <StatMini label="缓存命中" value={llmStats?.cache_hits_total ?? llmStatus?.cache_used ?? 0} />
                <StatMini label="平均延迟" value={`${llmStats?.avg_latency ?? llmStatus?.avg_latency ?? '-'}s`} />
              </Box>
              {llmStats?.rate_limiter && (
                <Box sx={{ mt: 1.5, pt: 1.5, borderTop: '1px solid var(--color-border)' }}>
                  <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', display: 'block', mb: 0.5 }}>
                    限流器
                  </Typography>
                  <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 1 }}>
                    <StatMini label="令牌数" value={`${llmStats.rate_limiter.current_tokens}/${llmStats.rate_limiter.max_tokens}`} />
                    <StatMini label="补充速率" value={`${llmStats.rate_limiter.refill_rate}/s`} />
                    <StatMini label="Provider" value={llmStats?.provider ?? '-'} />
                  </Box>
                </Box>
              )}
              {llmStats?.circuit_breaker && (
                <Box sx={{ mt: 1.5, pt: 1.5, borderTop: '1px solid var(--color-border)' }}>
                  <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', display: 'block', mb: 0.5 }}>
                    熔断器
                  </Typography>
                  <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 1 }}>
                    <StatMini
                      label="状态"
                      value={llmStats.circuit_breaker.state === 'closed' ? '正常' : llmStats.circuit_breaker.state === 'open' ? '熔断' : '试探'}
                    />
                    <StatMini label="失败次数" value={`${llmStats.circuit_breaker.failure_count}/${llmStats.circuit_breaker.failure_threshold}`} />
                  </Box>
                </Box>
              )}
            </Box>
          </Box>
        )}

        {/* 会话管理 */}
        {tab === 3 && (
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2.5 }}>
            <Box sx={{ textAlign: 'center', py: 4 }}>
              <Typography variant="body2" sx={{ color: 'var(--color-text-muted)', mb: 2 }}>
                管理历史仿真会话，支持加载、删除和回放功能
              </Typography>
              <Button
                variant="contained"
                onClick={() => setSessionManagerOpen(true)}
                sx={{
                  borderRadius: 'var(--radius-md)',
                  textTransform: 'none',
                  fontWeight: 600,
                  bgcolor: 'var(--color-accent)',
                  '&:hover': { bgcolor: 'var(--color-accent-hover)' },
                }}
              >
                打开会话管理器
              </Button>
            </Box>
          </Box>
        )}

        {/* 数据导出 */}
        {tab === 4 && (
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2.5 }}>
            <Box sx={{ textAlign: 'center', py: 4 }}>
              <Typography variant="body2" sx={{ color: 'var(--color-text-muted)', mb: 2 }}>
                导出仿真数据为 Markdown 报告或 JSON 格式
              </Typography>
              <Box sx={{ display: 'flex', gap: 2, justifyContent: 'center' }}>
                <Button
                  variant="contained"
                  disabled={exporting}
                  onClick={async () => {
                    setExporting(true)
                    try {
                      const res = await resultsApi.exportMarkdown()
                      const url = window.URL.createObjectURL(new Blob([res.data]))
                      const link = document.createElement('a')
                      link.href = url
                      link.setAttribute('download', `report_${new Date().toISOString().slice(0, 10)}.md`)
                      document.body.appendChild(link)
                      link.click()
                      link.remove()
                      window.URL.revokeObjectURL(url)
                    } catch (err) {
                      console.error('Failed to export markdown:', err)
                    } finally {
                      setExporting(false)
                    }
                  }}
                  sx={{
                    borderRadius: 'var(--radius-md)',
                    textTransform: 'none',
                    fontWeight: 600,
                    bgcolor: 'var(--color-accent)',
                    '&:hover': { bgcolor: 'var(--color-accent-hover)' },
                  }}
                >
                  {exporting ? '导出中...' : '导出 Markdown'}
                </Button>
                <Button
                  variant="outlined"
                  disabled={exporting}
                  onClick={async () => {
                    setExporting(true)
                    try {
                      const res = await resultsApi.exportJson()
                      const url = window.URL.createObjectURL(new Blob([JSON.stringify(res.data, null, 2)]))
                      const link = document.createElement('a')
                      link.href = url
                      link.setAttribute('download', `data_${new Date().toISOString().slice(0, 10)}.json`)
                      document.body.appendChild(link)
                      link.click()
                      link.remove()
                      window.URL.revokeObjectURL(url)
                    } catch (err) {
                      console.error('Failed to export json:', err)
                    } finally {
                      setExporting(false)
                    }
                  }}
                  sx={{
                    borderRadius: 'var(--radius-md)',
                    textTransform: 'none',
                    fontWeight: 600,
                  }}
                >
                  {exporting ? '导出中...' : '导出 JSON'}
                </Button>
              </Box>
            </Box>
          </Box>
        )}
      </DialogContent>

      {/* 底部按钮 */}
      <Box sx={{
        display: 'flex', gap: 1.5, px: 3, pb: 2,
        borderTop: '1px solid var(--color-border)',
        pt: 2,
      }}>
        <Button
          variant="outlined"
          onClick={onSaveSettings}
          sx={{ flex: 1, borderRadius: 'var(--radius-md)', textTransform: 'none', fontWeight: 600 }}
        >
          保存参数
        </Button>
        <Button
          variant="contained"
          onClick={() => { onSaveSettings(); onStart(); }}
          sx={{
            flex: 1, borderRadius: 'var(--radius-md)', textTransform: 'none', fontWeight: 600,
            bgcolor: 'var(--color-accent)', '&:hover': { bgcolor: 'var(--color-accent-hover)' },
          }}
        >
          保存并启动
        </Button>
      </Box>
      <SessionManager
        open={sessionManagerOpen}
        onClose={() => setSessionManagerOpen(false)}
        onLoadSession={onLoadSession}
      />
      <TeacherInteractionPanel
        open={teacherInteractionOpen}
        onClose={() => setTeacherInteractionOpen(false)}
      />
      <ScenarioDetailDialog
        open={scenarioDetailOpen}
        onClose={() => setScenarioDetailOpen(false)}
        templateId={selectedTemplateId}
        onSelect={(template) => {
          handleSelectTemplate(template.id)
          setScenarioDetailOpen(false)
        }}
      />
    </Dialog>
  )
}


function ControlButton({ icon, label, disabled, onClick, variant = 'default' }) {
  const variants = {
    default: {
      bgcolor: 'var(--color-surface-muted)',
      color: 'var(--color-text)',
      border: '1px solid var(--color-border)',
    },
    primary: {
      bgcolor: 'var(--color-accent)',
      color: 'var(--color-text-inverse)',
      border: 'none',
    },
    danger: {
      bgcolor: 'var(--color-danger-light)',
      color: 'var(--color-danger)',
      border: '1px solid var(--color-danger)',
    },
  }

  const v = variants[variant] || variants.default

  return (
    <Box
      onClick={disabled ? undefined : onClick}
      sx={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        gap: 0.5,
        py: 1.5,
        borderRadius: 'var(--radius-md)',
        bgcolor: v.bgcolor,
        color: disabled ? 'var(--color-text-muted)' : v.color,
        border: v.border,
        cursor: disabled ? 'not-allowed' : 'pointer',
        opacity: disabled ? 0.5 : 1,
        transition: 'all 150ms ease',
        '&:hover': disabled ? {} : {
          transform: 'translateY(-1px)',
          boxShadow: 'var(--shadow-md)',
        },
        '&:active': disabled ? {} : {
          transform: 'translateY(0)',
        },
      }}
    >
      {icon}
      <Typography variant="caption" sx={{ fontWeight: 600, fontSize: 11 }}>{label}</Typography>
    </Box>
  )
}


function StatMini({ label, value }) {
  return (
    <Box sx={{
      p: 1, borderRadius: 'var(--radius-sm)',
      bgcolor: 'var(--color-surface)',
      textAlign: 'center',
    }}>
      <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', fontSize: 10 }}>{label}</Typography>
      <Typography variant="body2" sx={{ fontWeight: 700, color: 'var(--color-text)' }}>{value}</Typography>
    </Box>
  )
}
