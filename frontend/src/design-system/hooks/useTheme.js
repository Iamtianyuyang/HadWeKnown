/**
 * HadWeKnown Design System - useTheme Hook
 *
 * 主题 hook，支持亮色/暗色模式切换
 */

import { useState, useEffect, useCallback } from 'react'

import { getTheme, applyThemeVariables } from '../theme'

export function useTheme() {
  const [mode, setMode] = useState(() => {
    if (typeof window !== 'undefined') {
      const saved = localStorage.getItem('theme-mode')
      if (saved) return saved
      return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
    }
    return 'light'
  })

  const theme = getTheme(mode)

  // 应用主题变量
  useEffect(() => {
    applyThemeVariables(mode)
    localStorage.setItem('theme-mode', mode)
  }, [mode])

  // 监听系统主题变化
  useEffect(() => {
    const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)')
    const handler = (e) => {
      const saved = localStorage.getItem('theme-mode')
      if (!saved) {
        setMode(e.matches ? 'dark' : 'light')
      }
    }
    mediaQuery.addEventListener('change', handler)
    return () => mediaQuery.removeEventListener('change', handler)
  }, [])

  // 切换主题
  const toggleMode = useCallback(() => {
    setMode((prev) => (prev === 'light' ? 'dark' : 'light'))
  }, [])

  // 设置主题
  const setThemeMode = useCallback((newMode) => {
    setMode(newMode)
  }, [])

  return {
    mode,
    theme,
    toggleMode,
    setThemeMode,
    isDark: mode === 'dark',
    isLight: mode === 'light',
  }
}
