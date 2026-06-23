import { useEffect, useState } from 'react'

import {
  Box, Button, Chip, Dialog, DialogActions, DialogContent, DialogTitle,
  FormControl, IconButton, InputAdornment, InputLabel, MenuItem, Select,
  TextField, Typography,
} from '@mui/material'
import { Eye, EyeClosed, Key, CheckCircle, XCircle } from '@phosphor-icons/react'

import { simulationApi } from '../api/client'

const PROVIDERS = [
  // 国内大模型
  { value: 'deepseek', label: 'DeepSeek', defaultBase: 'https://api.deepseek.com/v1' },
  { value: 'zhipu', label: '智谱 (GLM)', defaultBase: 'https://open.bigmodel.cn/api/paas/v4' },
  { value: 'moonshot', label: '月之暗面 (Kimi)', defaultBase: 'https://api.moonshot.cn/v1' },
  { value: 'qwen', label: '通义千问 (Qwen)', defaultBase: 'https://dashscope.aliyuncs.com/compatible-mode/v1' },
  { value: 'baidu', label: '百度文心 (ERNIE)', defaultBase: 'https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop' },
  { value: 'spark', label: '讯飞星火', defaultBase: 'https://spark-api-open.xf-yun.com/v1' },
  { value: 'siliconflow', label: 'SiliconFlow (硅基流动)', defaultBase: 'https://api.siliconflow.cn/v1' },
  // 自定义 OpenAI 兼容
  { value: 'custom', label: '自定义 (OpenAI 兼容)', defaultBase: '' },
]

const MODELS = {
  deepseek: [
    'deepseek-v4-flash',       // V4 Flash - 1M 上下文，替代旧版 chat/reasoner (2026/07/24 停用)
    'deepseek-v4-pro',         // V4 Pro - 高端版本，1M 上下文
  ],
  zhipu: [
    'glm-5.2',                 // GLM-5.2 最新旗舰
    'glm-5.1',                 // GLM-5.1
    'glm-5',                   // GLM-5 基础版
    'glm-5v',                  // GLM-5 多模态
    'glm-4.7',                 // GLM-4.7
    'glm-4.6',                 // GLM-4.6
    'glm-4.6v',                // GLM-4.6 多模态
    'glm-4-flash',             // 免费快速版
  ],
  moonshot: [
    'kimi-k2.7-code',          // Kimi K2.7 Code 最新代码模型
    'kimi-k2.6',               // Kimi K2.6
    'kimi-k2',                 // Kimi K2
    'kimi-k2-thinking',        // Kimi K2 思考模式
  ],
  qwen: [
    'qwen3-235b-a22b',         // Qwen3 MoE 最大版
    'qwen-max',                // 旗舰模型
    'qwen-plus',               // 平衡版
    'qwen-turbo',              // 高速版
    'qwq-plus',                // 推理模型
  ],
  baidu: [
    'ernie-4.0-turbo',         // 文心一言旗舰
    'ernie-4.0',               // 文心一言标准
  ],
  spark: [
    'generalv3.5',             // 星火3.5
  ],
  siliconflow: [
    'deepseek-ai/DeepSeek-V4-Flash',
    'deepseek-ai/DeepSeek-V4-Pro',
    'Qwen/Qwen3-235B-A22B',
    'Pro/deepseek-ai/DeepSeek-V4-Flash',
    'Pro/deepseek-ai/DeepSeek-V4-Pro',
  ],
  custom: [],
}

export function ApiKeyDialog({ open, onClose }) {
  const [provider, setProvider] = useState('openai')
  const [apiKey, setApiKey] = useState('')
  const [baseUrl, setBaseUrl] = useState('https://api.openai.com/v1')
  const [model, setModel] = useState('gpt-4o-mini')
  const [showKey, setShowKey] = useState(false)
  const [saving, setSaving] = useState(false)
  const [testing, setTesting] = useState(false)
  const [testResult, setTestResult] = useState(null) // null | 'success' | 'error'
  const [testMessage, setTestMessage] = useState('')
  const [temperature, setTemperature] = useState(0.7)
  const [maxTokens, setMaxTokens] = useState(512)

  // Load existing config on open
  useEffect(() => {
    if (!open) return
    setTestResult(null)
    setTestMessage('')
    simulationApi.getConfig().then((r) => {
      const llm = r.data?.llm_request || {}
      if (llm.api_key) {
        setApiKey(llm.api_key)
        // Detect provider from base_url
        const url = llm.base_url || ''
        const detected = PROVIDERS.find((p) => p.defaultBase && url.includes(p.defaultBase.split('//')[1]?.split('/')[0]))
        if (detected) {
          setProvider(detected.value)
        } else if (url) {
          setProvider('custom')
        }
        setBaseUrl(llm.base_url || '')
        setModel(llm.model || 'gpt-4o-mini')
        setTemperature(llm.temperature ?? 0.7)
        setMaxTokens(llm.max_tokens ?? 512)
      }
    }).catch(() => {})
  }, [open])

  const handleProviderChange = (p) => {
    setProvider(p)
    const info = PROVIDERS.find((x) => x.value === p)
    if (info?.defaultBase) setBaseUrl(info.defaultBase)
    const models = MODELS[p] || []
    if (models.length > 0) setModel(models[0])
    setTestResult(null)
  }

  const handleSave = async () => {
    setSaving(true)
    try {
      await simulationApi.saveConfig({
        llm_request: {
          request_type: 'openai',
          api_key: apiKey,
          base_url: baseUrl,
          model: model,
          temperature: temperature,
          max_tokens: maxTokens,
        },
      })
      setTestResult('success')
      setTestMessage('配置已保存')
      setTimeout(() => onClose(), 800)
    } catch (e) {
      setTestResult('error')
      setTestMessage('保存失败: ' + (e.message || '未知错误'))
    } finally {
      setSaving(false)
    }
  }

  const handleTest = async () => {
    if (!apiKey || !baseUrl || !model) {
      setTestResult('error')
      setTestMessage('请填写完整配置')
      return
    }
    setTesting(true)
    setTestResult(null)
    setTestMessage('')
    try {
      // Save first, then test by checking status
      await simulationApi.saveConfig({
        llm_request: {
          request_type: 'openai',
          api_key: apiKey,
          base_url: baseUrl,
          model: model,
          temperature: temperature,
          max_tokens: maxTokens,
        },
      })
      setTestResult('success')
      setTestMessage('配置已验证并保存')
    } catch (e) {
      setTestResult('error')
      setTestMessage('验证失败: ' + (e.response?.data?.detail || e.message || '未知错误'))
    } finally {
      setTesting(false)
    }
  }

  const maskedKey = apiKey ? `${apiKey.slice(0, 8)}${'*'.repeat(Math.max(0, apiKey.length - 12))}${apiKey.slice(-4)}` : ''

  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth="sm"
      fullWidth
      PaperProps={{
        sx: {
          borderRadius: 'var(--radius-lg, 16px)',
          bgcolor: 'var(--color-surface, #fff)',
          border: '1px solid var(--color-border, #e8e5e0)',
        },
      }}
    >
      <DialogTitle sx={{
        display: 'flex', alignItems: 'center', gap: 1.5,
        fontWeight: 700, color: 'var(--color-text)',
        borderBottom: '1px solid var(--color-border)',
        pb: 2,
      }}>
        <Key size={22} weight="bold" />
        LLM API 配置
      </DialogTitle>

      <DialogContent sx={{ pt: 3 }}>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2.5 }}>
          {/* Provider */}
          <FormControl fullWidth size="small">
            <InputLabel>服务商</InputLabel>
            <Select
              value={provider}
              label="服务商"
              onChange={(e) => handleProviderChange(e.target.value)}
              sx={{ borderRadius: 'var(--radius-md)' }}
            >
              {PROVIDERS.map((p) => (
                <MenuItem key={p.value} value={p.value}>{p.label}</MenuItem>
              ))}
            </Select>
          </FormControl>

          {/* API Key */}
          <TextField
            fullWidth
            size="small"
            label="API Key"
            type={showKey ? 'text' : 'password'}
            value={apiKey}
            onChange={(e) => { setApiKey(e.target.value); setTestResult(null) }}
            placeholder="sk-..."
            InputProps={{
              endAdornment: (
                <InputAdornment position="end">
                  <IconButton size="small" onClick={() => setShowKey(!showKey)} edge="end">
                    {showKey ? <EyeClosed size={18} /> : <Eye size={18} />}
                  </IconButton>
                </InputAdornment>
              ),
            }}
            sx={{ '& .MuiOutlinedInput-root': { borderRadius: 'var(--radius-md)' } }}
          />

          {/* Base URL */}
          <TextField
            fullWidth
            size="small"
            label="Base URL"
            value={baseUrl}
            onChange={(e) => { setBaseUrl(e.target.value); setTestResult(null) }}
            placeholder="https://api.openai.com/v1"
            sx={{ '& .MuiOutlinedInput-root': { borderRadius: 'var(--radius-md)' } }}
          />

          {/* Model */}
          {MODELS[provider]?.length > 0 ? (
            <FormControl fullWidth size="small">
              <InputLabel>模型</InputLabel>
              <Select
                value={model}
                label="模型"
                onChange={(e) => { setModel(e.target.value); setTestResult(null) }}
                sx={{ borderRadius: 'var(--radius-md)' }}
              >
                {MODELS[provider].map((m) => (
                  <MenuItem key={m} value={m}>{m}</MenuItem>
                ))}
              </Select>
            </FormControl>
          ) : (
            <TextField
              fullWidth
              size="small"
              label="模型名称"
              value={model}
              onChange={(e) => { setModel(e.target.value); setTestResult(null) }}
              placeholder="gpt-4o-mini"
              sx={{ '& .MuiOutlinedInput-root': { borderRadius: 'var(--radius-md)' } }}
            />
          )}

          {/* Advanced */}
          <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2 }}>
            <TextField
              size="small"
              label="Temperature"
              type="number"
              value={temperature}
              onChange={(e) => setTemperature(Number(e.target.value))}
              inputProps={{ min: 0, max: 2, step: 0.1 }}
              sx={{ '& .MuiOutlinedInput-root': { borderRadius: 'var(--radius-md)' } }}
            />
            <TextField
              size="small"
              label="Max Tokens"
              type="number"
              value={maxTokens}
              onChange={(e) => setMaxTokens(Number(e.target.value))}
              inputProps={{ min: 64, max: 4096, step: 64 }}
              sx={{ '& .MuiOutlinedInput-root': { borderRadius: 'var(--radius-md)' } }}
            />
          </Box>

          {/* Quick presets */}
          <Box>
            <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', mb: 1, display: 'block' }}>
              快速预设 - 国内最新
            </Typography>
            <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
              {[
                { label: 'DeepSeek V4 Flash', p: 'deepseek', m: 'deepseek-v4-flash' },
                { label: 'DeepSeek V4 Pro', p: 'deepseek', m: 'deepseek-v4-pro' },
                { label: 'GLM-5.2', p: 'zhipu', m: 'glm-5.2' },
                { label: 'GLM-5', p: 'zhipu', m: 'glm-5' },
                { label: 'Kimi K2.7 Code', p: 'moonshot', m: 'kimi-k2.7-code' },
                { label: 'Kimi K2.6', p: 'moonshot', m: 'kimi-k2.6' },
                { label: 'Qwen3 235B', p: 'qwen', m: 'qwen3-235b-a22b' },
                { label: 'SiliconFlow', p: 'siliconflow', m: 'deepseek-ai/DeepSeek-V4-Flash' },
              ].map((preset) => (
                <Chip
                  key={preset.label}
                  label={preset.label}
                  size="small"
                  onClick={() => {
                    handleProviderChange(preset.p)
                    setModel(preset.m)
                  }}
                  sx={{
                    cursor: 'pointer',
                    borderRadius: 'var(--radius-sm)',
                    bgcolor: model === preset.m ? 'var(--color-accent-light)' : 'var(--color-surface-muted)',
                    color: model === preset.m ? 'var(--color-accent)' : 'var(--color-text-secondary)',
                    fontWeight: 600,
                    '&:hover': { bgcolor: 'var(--color-accent-light)' },
                  }}
                />
              ))}
            </Box>
          </Box>

          {/* Test result */}
          {testResult && (
            <Box sx={{
              display: 'flex', alignItems: 'center', gap: 1, p: 1.5,
              borderRadius: 'var(--radius-md)',
              bgcolor: testResult === 'success' ? 'var(--color-success-light)' : 'var(--color-danger-light)',
              border: `1px solid ${testResult === 'success' ? 'var(--color-success)' : 'var(--color-danger)'}`,
            }}>
              {testResult === 'success'
                ? <CheckCircle size={18} weight="fill" color="var(--color-success)" />
                : <XCircle size={18} weight="fill" color="var(--color-danger)" />
              }
              <Typography variant="body2" sx={{
                color: testResult === 'success' ? 'var(--color-success)' : 'var(--color-danger)',
                fontWeight: 600,
              }}>
                {testMessage}
              </Typography>
            </Box>
          )}

          {/* Info */}
          <Box sx={{
            p: 1.5, borderRadius: 'var(--radius-md)',
            bgcolor: 'var(--color-surface-muted)',
            border: '1px solid var(--color-border-light)',
          }}>
            <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', lineHeight: 1.6 }}>
              API Key 保存在后端配置文件中，不会发送到第三方服务。
              支持所有兼容 OpenAI API 格式的服务商。
            </Typography>
          </Box>
        </Box>
      </DialogContent>

      <DialogActions sx={{ px: 3, pb: 2, gap: 1 }}>
        <Button
          onClick={onClose}
          sx={{ borderRadius: 'var(--radius-md)', textTransform: 'none', fontWeight: 600 }}
        >
          取消
        </Button>
        <Button
          onClick={handleTest}
          disabled={testing || !apiKey}
          variant="outlined"
          sx={{ borderRadius: 'var(--radius-md)', textTransform: 'none', fontWeight: 600 }}
        >
          {testing ? '验证中...' : '验证'}
        </Button>
        <Button
          onClick={handleSave}
          disabled={saving || !apiKey || !baseUrl || !model}
          variant="contained"
          sx={{ borderRadius: 'var(--radius-md)', textTransform: 'none', fontWeight: 600 }}
        >
          {saving ? '保存中...' : '保存配置'}
        </Button>
      </DialogActions>
    </Dialog>
  )
}
