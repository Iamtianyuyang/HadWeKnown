import { useState } from 'react'

import { AppBar, Box, Chip, IconButton, Toolbar, Tooltip, Typography } from '@mui/material'
import { Gear, Key, Moon, Sun, BookOpen, ChartLine, Terminal } from '@phosphor-icons/react'

import { ApiKeyDialog } from './ApiKeyDialog'

/**
 * 响应式导航栏
 *
 * 使用 MUI AppBar + Toolbar，自动处理不同分辨率的布局。
 */
export function TopNavBar({ page, onChangePage, mode, onToggleMode, status, connected, onOpenDrawer, themeMode, onToggleTheme, onToggleLogs, logPanelOpen }) {
  const [apiKeyOpen, setApiKeyOpen] = useState(false)

  const isRunning = status?.status === 'running'
  const isDoneA = status?.status === 'done_a'
  const isDoneAll = status?.status === 'done'

  const statusLabel = isRunning
    ? `TL ${status?.timeline || '-'}`
    : isDoneAll
      ? 'A/B ✓'
      : isDoneA
        ? 'A ✓'
        : '就绪'

  return (
    <>
      <AppBar
        position="sticky"
        elevation={0}
        sx={{
          bgcolor: themeMode === 'dark' ? 'rgba(18, 18, 24, 0.95)' : 'rgba(255, 255, 255, 0.95)',
          backdropFilter: 'blur(12px)',
          borderBottom: '1px solid var(--color-border)',
          color: 'var(--color-text)',
        }}
      >
        <Toolbar
          sx={{
            gap: 1.5,
            minHeight: { xs: 52, md: 56 },
            px: { xs: 1.5, md: 2.5 },
            maxWidth: 1400,
            width: '100%',
            mx: 'auto',
          }}
        >
          {/* Logo */}
          <Box
            sx={{
              display: 'flex',
              alignItems: 'center',
              gap: 1,
              flexShrink: 0,
              cursor: 'pointer',
            }}
          >
            <Box
              sx={{
                width: 32,
                height: 32,
                borderRadius: 'var(--radius-md)',
                background: 'linear-gradient(135deg, var(--color-accent, #e85d3a), var(--color-timeline-a, #5c7cfa))',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <Typography sx={{ fontSize: 16, fontWeight: 800, color: '#fff', lineHeight: 1 }}>
                H
              </Typography>
            </Box>
            <Typography
              sx={{
                fontWeight: 700,
                fontSize: 15,
                color: 'var(--color-text)',
                display: { xs: 'none', sm: 'block' },
                whiteSpace: 'nowrap',
              }}
            >
              Had We Known
            </Typography>
          </Box>

          {/* 页面切换 */}
          <Box sx={{ display: 'flex', gap: 0.5 }}>
            {[
              { key: 'story', label: '故事', icon: <BookOpen size={14} /> },
              { key: 'analytics', label: '分析', icon: <ChartLine size={14} /> },
            ].map((p) => (
              <Chip
                key={p.key}
                icon={p.icon}
                label={p.label}
                size="small"
                onClick={() => onChangePage?.(p.key)}
                sx={{
                  cursor: 'pointer',
                  bgcolor: page === p.key ? 'var(--color-accent-light)' : 'var(--color-surface-muted)',
                  color: page === p.key ? 'var(--color-accent)' : 'var(--color-text-muted)',
                  fontWeight: 600,
                  '& .MuiChip-icon': {
                    color: page === p.key ? 'var(--color-accent)' : 'var(--color-text-muted)',
                  },
                  '&:hover': {
                    bgcolor: page === p.key ? 'var(--color-accent-light)' : 'var(--color-border)',
                  },
                }}
              />
            ))}
          </Box>

          {/* 弹性空间 */}
          <Box sx={{ flex: 1 }} />

          {/* 状态 */}
          <Chip
            label={statusLabel}
            size="small"
            sx={{
              fontWeight: 600,
              bgcolor: isRunning
                ? 'var(--color-success-light)'
                : isDoneAll || isDoneA
                  ? 'var(--color-info-light)'
                  : 'var(--color-surface-muted)',
              color: isRunning
                ? 'var(--color-success)'
                : isDoneAll || isDoneA
                  ? 'var(--color-info)'
                  : 'var(--color-text-muted)',
            }}
          />

          {/* 连接状态 */}
          <Tooltip title={connected ? 'WebSocket 已连接' : 'WebSocket 断开'}>
            <Box
              sx={{
                width: 8,
                height: 8,
                borderRadius: '50%',
                bgcolor: connected ? 'var(--color-success)' : 'var(--color-danger)',
                flexShrink: 0,
              }}
            />
          </Tooltip>

          {/* 主题切换 */}
          <Tooltip title={themeMode === 'dark' ? '亮色模式' : '暗色模式'}>
            <IconButton size="small" onClick={onToggleTheme} sx={{ color: 'var(--color-text-muted)' }}>
              {themeMode === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
            </IconButton>
          </Tooltip>

          {/* 日志面板 */}
          <Tooltip title={logPanelOpen ? '关闭日志' : '打开日志'}>
            <IconButton
              size="small"
              onClick={onToggleLogs}
              sx={{
                color: logPanelOpen ? 'var(--color-accent)' : 'var(--color-text-muted)',
              }}
            >
              <Terminal size={18} />
            </IconButton>
          </Tooltip>

          {/* API 配置 */}
          <Tooltip title="API 配置">
            <IconButton size="small" onClick={() => setApiKeyOpen(true)} sx={{ color: 'var(--color-text-muted)' }}>
              <Key size={18} />
            </IconButton>
          </Tooltip>

          {/* 控制台 */}
          <Box
            onClick={onOpenDrawer}
            sx={{
              display: 'flex',
              alignItems: 'center',
              gap: 0.75,
              px: 1.5,
              py: 0.5,
              borderRadius: 'var(--radius-pill)',
              bgcolor: 'var(--color-accent)',
              color: 'var(--color-text-inverse)',
              cursor: 'pointer',
              fontWeight: 600,
              fontSize: 13,
              flexShrink: 0,
              transition: 'all 150ms ease',
              '&:hover': { bgcolor: 'var(--color-accent-hover)' },
            }}
          >
            <Box component="span" sx={{ display: { xs: 'none', sm: 'inline' } }}>
              控制台
            </Box>
            <Gear size={16} />
          </Box>
        </Toolbar>
      </AppBar>

      <ApiKeyDialog open={apiKeyOpen} onClose={() => setApiKeyOpen(false)} />
    </>
  )
}
