/**
 * HadWeKnown Design System - AppShell Component
 *
 * 应用外壳组件，提供整体布局结构
 * - 侧边栏导航
 * - 主内容区
 * - 响应式设计
 */

import { useState, useEffect } from 'react'

import { Box, IconButton, Tooltip } from '@mui/material'
import { List, X } from '@phosphor-icons/react'

export function AppShell({
  children,
  sidebar,
  header,
  footer,
  sidebarWidth = 280,
  breakpoint = 1024,
}) {
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [isMobile, setIsMobile] = useState(false)

  // 检测屏幕尺寸
  useEffect(() => {
    const checkMobile = () => {
      setIsMobile(window.innerWidth < breakpoint)
      if (window.innerWidth < breakpoint) {
        setSidebarOpen(false)
      }
    }

    checkMobile()
    window.addEventListener('resize', checkMobile)
    return () => window.removeEventListener('resize', checkMobile)
  }, [breakpoint])

  return (
    <Box
      sx={{
        display: 'flex',
        minHeight: '100vh',
        bgcolor: 'var(--color-background)',
      }}
    >
      {/* 侧边栏 */}
      {sidebar && (
        <Box
          component="aside"
          sx={{
            width: sidebarOpen ? sidebarWidth : 0,
            flexShrink: 0,
            transition: 'width 200ms ease',
            overflow: 'hidden',
            borderRight: sidebarOpen ? '1px solid var(--color-border)' : 'none',
            bgcolor: 'var(--color-surface)',
            position: isMobile ? 'fixed' : 'relative',
            top: 0,
            left: 0,
            height: '100vh',
            zIndex: isMobile ? 1200 : 'auto',
            boxShadow: isMobile && sidebarOpen ? 'var(--shadow-xl)' : 'none',
          }}
        >
          <Box
            sx={{
              width: sidebarWidth,
              height: '100%',
              overflow: 'auto',
            }}
          >
            {sidebar}
          </Box>
        </Box>
      )}

      {/* 主内容区 */}
      <Box
        sx={{
          flex: 1,
          display: 'flex',
          flexDirection: 'column',
          minWidth: 0,
          overflow: 'hidden',
        }}
      >
        {/* 头部 */}
        {header && (
          <Box
            component="header"
            sx={{
              position: 'sticky',
              top: 0,
              zIndex: 1100,
              bgcolor: 'var(--color-surface)',
              borderBottom: '1px solid var(--color-border)',
              px: 3,
              py: 1.5,
              display: 'flex',
              alignItems: 'center',
              gap: 2,
            }}
          >
            {/* 移动端菜单按钮 */}
            {isMobile && sidebar && (
              <IconButton
                onClick={() => setSidebarOpen(!sidebarOpen)}
                sx={{ color: 'var(--color-text)' }}
              >
                {sidebarOpen ? <X size={20} /> : <List size={20} />}
              </IconButton>
            )}
            {header}
          </Box>
        )}

        {/* 内容区 */}
        <Box
          component="main"
          sx={{
            flex: 1,
            overflow: 'auto',
            p: 3,
          }}
        >
          {children}
        </Box>

        {/* 底部 */}
        {footer && (
          <Box
            component="footer"
            sx={{
              borderTop: '1px solid var(--color-border)',
              px: 3,
              py: 1.5,
              bgcolor: 'var(--color-surface)',
            }}
          >
            {footer}
          </Box>
        )}
      </Box>

      {/* 移动端遮罩 */}
      {isMobile && sidebarOpen && (
        <Box
          sx={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            bgcolor: 'rgba(0, 0, 0, 0.5)',
            zIndex: 1150,
          }}
          onClick={() => setSidebarOpen(false)}
        />
      )}
    </Box>
  )
}
