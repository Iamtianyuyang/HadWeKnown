import { useEffect, useRef, useState } from 'react'

import {
  Box, Chip, IconButton, Typography, TextField, Switch, FormControlLabel,
} from '@mui/material'
import { Trash, ArrowDown, Bug, Info, Warning, X } from '@phosphor-icons/react'

import { simulationApi } from '../api/client'

/**
 * 实时日志面板
 *
 * 功能：
 * - 实时显示模拟日志
 * - 按级别过滤
 * - 自动滚动
 * - 搜索
 */
export function LogPanel({ open, onClose }) {
  const [logs, setLogs] = useState([])
  const [latestSeq, setLatestSeq] = useState(0)
  const [filter, setFilter] = useState(new Set(['info', 'warn', 'error']))
  const [search, setSearch] = useState('')
  const [autoScroll, setAutoScroll] = useState(true)
  const [includeDebug, setIncludeDebug] = useState(false)
  const containerRef = useRef(null)
  const intervalRef = useRef(null)

  // 定期拉取日志（latestSeq 用 ref 追踪，避免每次新日志都重建 interval）
  const latestSeqRef = useRef(latestSeq)
  latestSeqRef.current = latestSeq

  useEffect(() => {
    if (!open) return

    const fetchLogs = () => {
      simulationApi.getLogs({
        since: latestSeqRef.current,
        limit: 200,
        include_debug: includeDebug,
      }).then((res) => {
        const newLogs = res.data?.logs || []
        if (newLogs.length > 0) {
          setLogs((prev) => {
            const combined = [...prev, ...newLogs]
            // 保留最近 500 条
            return combined.slice(-500)
          })
          setLatestSeq(res.data?.latest_seq || latestSeqRef.current)
        }
      }).catch(() => {})
    }

    fetchLogs()
    intervalRef.current = setInterval(fetchLogs, 2000)
    return () => clearInterval(intervalRef.current)
  }, [open, includeDebug])

  // 自动滚动
  useEffect(() => {
    if (autoScroll && containerRef.current) {
      containerRef.current.scrollTop = containerRef.current.scrollHeight
    }
  }, [logs, autoScroll])

  // 清空日志
  const handleClear = () => {
    setLogs([])
    setLatestSeq(0)
  }

  // 过滤日志
  const filteredLogs = logs.filter((log) => {
    if (!filter.has(log.level)) return false
    if (search && !log.message?.toLowerCase().includes(search.toLowerCase())) return false
    return true
  })

  // 级别颜色
  const levelColors = {
    debug: { bg: 'var(--color-surface-muted)', color: 'var(--color-text-muted)', icon: <Bug size={12} /> },
    info: { bg: 'var(--color-info-light)', color: 'var(--color-info)', icon: <Info size={12} /> },
    warn: { bg: 'var(--color-warning-light)', color: 'var(--color-warning)', icon: <Warning size={12} /> },
    error: { bg: 'var(--color-danger-light)', color: 'var(--color-danger)', icon: <X size={12} /> },
  }

  if (!open) return null

  return (
    <Box sx={{
      position: 'fixed',
      bottom: 0,
      left: 0,
      right: 0,
      height: 320,
      bgcolor: 'var(--color-surface)',
      borderTop: '1px solid var(--color-border)',
      zIndex: 1300,
      display: 'flex',
      flexDirection: 'column',
    }}>
      {/* 标题栏 */}
      <Box sx={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        px: 2,
        py: 1,
        borderBottom: '1px solid var(--color-border)',
        bgcolor: 'var(--color-surface-muted)',
      }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>
            日志
          </Typography>
          <Chip
            label={`${filteredLogs.length} 条`}
            size="small"
            sx={{ height: 20, fontSize: 11 }}
          />
        </Box>

        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          {/* 级别过滤 */}
          {Object.entries(levelColors).map(([level, style]) => (
            <Chip
              key={level}
              icon={style.icon}
              label={level.toUpperCase()}
              size="small"
              onClick={() => {
                setFilter((prev) => {
                  const next = new Set(prev)
                  if (next.has(level)) next.delete(level)
                  else next.add(level)
                  return next
                })
              }}
              sx={{
                height: 22,
                fontSize: 10,
                cursor: 'pointer',
                bgcolor: filter.has(level) ? style.bg : 'transparent',
                color: filter.has(level) ? style.color : 'var(--color-text-muted)',
                border: `1px solid ${filter.has(level) ? style.color : 'var(--color-border)'}`,
              }}
            />
          ))}

          {/* 搜索 */}
          <TextField
            size="small"
            placeholder="搜索..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            sx={{
              width: 150,
              '& .MuiInputBase-root': {
                height: 28,
                fontSize: 12,
              },
            }}
          />

          {/* Debug 开关 */}
          <FormControlLabel
            control={
              <Switch
                size="small"
                checked={includeDebug}
                onChange={(e) => setIncludeDebug(e.target.checked)}
              />
            }
            label={<Typography variant="caption">Debug</Typography>}
          />

          {/* 自动滚动 */}
          <IconButton
            size="small"
            onClick={() => setAutoScroll(!autoScroll)}
            sx={{
              color: autoScroll ? 'var(--color-accent)' : 'var(--color-text-muted)',
            }}
          >
            <ArrowDown size={16} />
          </IconButton>

          {/* 清空 */}
          <IconButton size="small" onClick={handleClear}>
            <Trash size={16} />
          </IconButton>

          {/* 关闭 */}
          <IconButton size="small" onClick={onClose}>
            <X size={16} />
          </IconButton>
        </Box>
      </Box>

      {/* 日志内容 */}
      <Box
        ref={containerRef}
        sx={{
          flex: 1,
          overflow: 'auto',
          fontFamily: 'monospace',
          fontSize: 12,
          lineHeight: 1.6,
          px: 2,
          py: 1,
        }}
      >
        {filteredLogs.length === 0 ? (
          <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', display: 'block', textAlign: 'center', py: 4 }}>
            暂无日志
          </Typography>
        ) : (
          filteredLogs.map((log, i) => {
            const style = levelColors[log.level] || levelColors.info
            return (
              <Box
                key={log.seq || i}
                sx={{
                  display: 'flex',
                  gap: 1,
                  py: 0.25,
                  borderBottom: '1px solid var(--color-border-light)',
                  '&:hover': { bgcolor: 'var(--color-surface-muted)' },
                }}
              >
                <Typography
                  variant="caption"
                  sx={{
                    color: 'var(--color-text-muted)',
                    minWidth: 60,
                    flexShrink: 0,
                  }}
                >
                  {log.day !== undefined ? `D${log.day}` : ''}
                  {log.timeline ? `/${log.timeline}` : ''}
                </Typography>
                <Chip
                  label={log.level?.toUpperCase()}
                  size="small"
                  sx={{
                    height: 18,
                    fontSize: 9,
                    minWidth: 45,
                    bgcolor: style.bg,
                    color: style.color,
                    flexShrink: 0,
                  }}
                />
                <Typography
                  variant="caption"
                  sx={{
                    color: 'var(--color-text)',
                    wordBreak: 'break-all',
                    flex: 1,
                  }}
                >
                  {log.message}
                </Typography>
                {log.llm_calls_delta > 0 && (
                  <Chip
                    label={`LLM +${log.llm_calls_delta}`}
                    size="small"
                    sx={{
                      height: 18,
                      fontSize: 9,
                      bgcolor: 'var(--color-accent-light)',
                      color: 'var(--color-accent)',
                      flexShrink: 0,
                    }}
                  />
                )}
              </Box>
            )
          })
        )}
      </Box>
    </Box>
  )
}
