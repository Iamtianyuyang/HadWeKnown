/**
 * HadWeKnown Design System - Theme
 *
 * 主题系统，支持亮色/暗色模式
 * 使用 CSS 变量实现动态切换
 */

import { colors, typography, spacing, borderRadius, shadows, animation, zIndex } from './tokens'

// 亮色主题
const lightTheme = {
  mode: 'light',

  // 颜色
  color: {
    primary: colors.primary[800],
    primaryLight: colors.primary[100],
    secondary: colors.primary[500],
    accent: colors.accent[500],
    accentLight: colors.accent[100],

    background: colors.neutral[50],
    surface: '#ffffff',
    surfaceMuted: colors.neutral[100],
    surfaceElevated: '#ffffff',

    text: colors.neutral[900],
    textSecondary: colors.neutral[600],
    textMuted: colors.neutral[400],
    textInverse: '#ffffff',

    border: colors.neutral[200],
    borderLight: colors.neutral[100],
    borderHover: colors.neutral[300],

    success: colors.semantic.success,
    successLight: colors.semantic.successLight,
    warning: colors.semantic.warning,
    warningLight: colors.semantic.warningLight,
    danger: colors.semantic.danger,
    dangerLight: colors.semantic.dangerLight,
    info: colors.semantic.info,
    infoLight: colors.semantic.infoLight,

    timelineA: colors.timeline.a,
    timelineALight: colors.timeline.aLight,
    timelineB: colors.timeline.b,
    timelineBLight: colors.timeline.bLight,
  },

  // 阴影
  shadow: shadows,

  // 字体
  typography,

  // 间距
  spacing,

  // 圆角
  borderRadius,

  // 动画
  animation,

  // Z-index
  zIndex,
}

// 暗色主题
const darkTheme = {
  mode: 'dark',

  // 颜色
  color: {
    primary: colors.primary[400],
    primaryLight: colors.primary[900],
    secondary: colors.primary[400],
    accent: colors.accent[400],
    accentLight: colors.accent[900],

    background: colors.neutral[900],
    surface: colors.neutral[800],
    surfaceMuted: colors.neutral[700],
    surfaceElevated: colors.neutral[800],

    text: colors.neutral[50],
    textSecondary: colors.neutral[300],
    textMuted: colors.neutral[500],
    textInverse: colors.neutral[900],

    border: colors.neutral[700],
    borderLight: colors.neutral[800],
    borderHover: colors.neutral[600],

    success: '#34D399',
    successLight: '#065F46',
    warning: '#FBBF24',
    warningLight: '#78350F',
    danger: '#F87171',
    dangerLight: '#7F1D1D',
    info: '#60A5FA',
    infoLight: '#1E3A8A',

    timelineA: '#60A5FA',
    timelineALight: '#1E3A8A',
    timelineB: '#FBBF24',
    timelineBLight: '#78350F',
  },

  // 阴影
  shadow: {
    sm: '0 1px 2px 0 rgba(0, 0, 0, 0.3)',
    md: '0 4px 6px -1px rgba(0, 0, 0, 0.4), 0 2px 4px -2px rgba(0, 0, 0, 0.3)',
    lg: '0 10px 15px -3px rgba(0, 0, 0, 0.4), 0 4px 6px -4px rgba(0, 0, 0, 0.3)',
    xl: '0 20px 25px -5px rgba(0, 0, 0, 0.4), 0 8px 10px -6px rgba(0, 0, 0, 0.3)',
    card: '0 1px 3px rgba(0, 0, 0, 0.3), 0 1px 2px rgba(0, 0, 0, 0.2)',
    elevated: '0 4px 12px rgba(0, 0, 0, 0.4)',
  },

  // 字体
  typography,

  // 间距
  spacing,

  // 圆角
  borderRadius,

  // 动画
  animation,

  // Z-index
  zIndex,
}

// 获取主题
export function getTheme(mode = 'light') {
  return mode === 'dark' ? darkTheme : lightTheme
}

// 应用主题变量到 CSS
export function applyThemeVariables(mode = 'light') {
  if (typeof document === 'undefined') return

  const theme = getTheme(mode)
  const root = document.documentElement
  const c = theme.color

  // 颜色变量
  root.style.setProperty('--color-primary', c.primary)
  root.style.setProperty('--color-primary-light', c.primaryLight)
  root.style.setProperty('--color-secondary', c.secondary)
  root.style.setProperty('--color-accent', c.accent)
  root.style.setProperty('--color-accent-light', c.accentLight)

  root.style.setProperty('--color-background', c.background)
  root.style.setProperty('--color-surface', c.surface)
  root.style.setProperty('--color-surface-muted', c.surfaceMuted)
  root.style.setProperty('--color-surface-elevated', c.surfaceElevated)

  root.style.setProperty('--color-text', c.text)
  root.style.setProperty('--color-text-secondary', c.textSecondary)
  root.style.setProperty('--color-text-muted', c.textMuted)
  root.style.setProperty('--color-text-inverse', c.textInverse)

  root.style.setProperty('--color-border', c.border)
  root.style.setProperty('--color-border-light', c.borderLight)
  root.style.setProperty('--color-border-hover', c.borderHover)

  root.style.setProperty('--color-success', c.success)
  root.style.setProperty('--color-success-light', c.successLight)
  root.style.setProperty('--color-warning', c.warning)
  root.style.setProperty('--color-warning-light', c.warningLight)
  root.style.setProperty('--color-danger', c.danger)
  root.style.setProperty('--color-danger-light', c.dangerLight)
  root.style.setProperty('--color-info', c.info)
  root.style.setProperty('--color-info-light', c.infoLight)

  root.style.setProperty('--color-timeline-a', c.timelineA)
  root.style.setProperty('--color-timeline-a-light', c.timelineALight)
  root.style.setProperty('--color-timeline-b', c.timelineB)
  root.style.setProperty('--color-timeline-b-light', c.timelineBLight)

  // 阴影变量
  root.style.setProperty('--shadow-sm', theme.shadow.sm)
  root.style.setProperty('--shadow-md', theme.shadow.md)
  root.style.setProperty('--shadow-lg', theme.shadow.lg)
  root.style.setProperty('--shadow-xl', theme.shadow.xl)
  root.style.setProperty('--shadow-card', theme.shadow.card)
  root.style.setProperty('--shadow-elevated', theme.shadow.elevated)

  // 设置 data-theme 属性
  document.documentElement.setAttribute('data-theme', mode)
}

export { lightTheme, darkTheme }
