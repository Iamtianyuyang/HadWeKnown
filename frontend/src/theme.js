// Premium Design System — Soft Structuralism
// Inspired by Linear, Vercel, and Apple's design language

const lightPalette = {
  // Base surfaces
  canvas: '#f8f9fc',
  surface: '#ffffff',
  surfaceMuted: '#f1f3f9',
  surfaceElevated: '#ffffff',
  surfaceHover: '#f5f7fc',

  // Borders — visible but not harsh
  border: '#e2e5ea',
  borderLight: '#eef0f4',
  borderHover: '#c8cdd5',

  // Text hierarchy
  text: '#0a0a0f',
  textSecondary: '#5c5e6a',
  textMuted: '#8e9099',
  textInverse: '#ffffff',

  // Accent — warm terracotta
  accent: '#e85d3a',
  accentHover: '#d14a28',
  accentLight: 'rgba(232, 93, 58, 0.08)',
  accentSubtle: 'rgba(232, 93, 58, 0.04)',

  // Semantic
  success: '#2a9d6e',
  successLight: 'rgba(42, 157, 110, 0.08)',
  warning: '#e5a032',
  warningLight: 'rgba(229, 160, 50, 0.08)',
  danger: '#dc3545',
  dangerLight: 'rgba(220, 53, 69, 0.08)',
  info: '#5c7cfa',
  infoLight: 'rgba(92, 124, 250, 0.08)',

  // Timeline specific
  timelineA: '#5c7cfa',
  timelineALight: 'rgba(92, 124, 250, 0.08)',
  timelineB: '#e85d3a',
  timelineBLight: 'rgba(232, 93, 58, 0.08)',
}

const darkPalette = {
  // Base surfaces — OLED-adjacent
  canvas: '#08080c',
  surface: '#121218',
  surfaceMuted: '#1a1a22',
  surfaceElevated: '#1e1e28',
  surfaceHover: '#22222e',

  // Borders — glass-like translucency
  border: 'rgba(255, 255, 255, 0.06)',
  borderLight: 'rgba(255, 255, 255, 0.03)',
  borderHover: 'rgba(255, 255, 255, 0.12)',

  // Text hierarchy
  text: '#f0f0f5',
  textSecondary: '#9496a1',
  textMuted: '#5c5e6a',
  textInverse: '#0a0a0f',

  // Accent — warm terracotta (slightly lighter for dark)
  accent: '#ff7a54',
  accentHover: '#ff9372',
  accentLight: 'rgba(255, 122, 84, 0.12)',
  accentSubtle: 'rgba(255, 122, 84, 0.06)',

  // Semantic
  success: '#4cd68a',
  successLight: 'rgba(76, 214, 138, 0.12)',
  warning: '#ffc55c',
  warningLight: 'rgba(255, 197, 92, 0.12)',
  danger: '#ff5c6a',
  dangerLight: 'rgba(255, 92, 106, 0.12)',
  info: '#7b9aff',
  infoLight: 'rgba(123, 154, 255, 0.12)',

  // Timeline specific
  timelineA: '#7b9aff',
  timelineALight: 'rgba(123, 154, 255, 0.12)',
  timelineB: '#ff7a54',
  timelineBLight: 'rgba(255, 122, 84, 0.12)',
}

// Skeuomorphic shadow system — physical, tactile depth
const lightShadows = {
  // Raised surface (button, card resting)
  ambient: 'inset 0 1px 0 rgba(255,255,255,0.6), 0 1px 3px rgba(0,0,0,0.12), 0 4px 12px rgba(0,0,0,0.08)',
  // Elevated surface (card lifted on hover)
  elevated: 'inset 0 1px 0 rgba(255,255,255,0.7), 0 2px 6px rgba(0,0,0,0.1), 0 8px 24px rgba(0,0,0,0.12)',
  // Floating surface (modal, popover)
  floating: 'inset 0 1px 0 rgba(255,255,255,0.8), 0 4px 12px rgba(0,0,0,0.15), 0 16px 48px rgba(0,0,0,0.15)',
  // Pressed state (button active)
  pressed: 'inset 0 2px 4px rgba(0,0,0,0.15), inset 0 1px 2px rgba(0,0,0,0.1)',
  // Card resting on surface
  card: 'inset 0 1px 0 rgba(255,255,255,0.5), 0 1px 2px rgba(0,0,0,0.06), 0 4px 8px rgba(0,0,0,0.06)',
  // Inset (input field, pressed area)
  inset: 'inset 0 2px 4px rgba(0,0,0,0.08), inset 0 0 0 1px rgba(0,0,0,0.06)',
  // Focus rings
  focus: '0 0 0 2px rgba(232, 93, 58, 0.2)',
  focusVisible: '0 0 0 3px rgba(232, 93, 58, 0.3)',
}

const darkShadows = {
  // Raised surface
  ambient: 'inset 0 1px 0 rgba(255,255,255,0.06), 0 1px 3px rgba(0,0,0,0.3), 0 4px 12px rgba(0,0,0,0.25)',
  // Elevated surface
  elevated: 'inset 0 1px 0 rgba(255,255,255,0.08), 0 2px 6px rgba(0,0,0,0.3), 0 8px 24px rgba(0,0,0,0.35)',
  // Floating surface
  floating: 'inset 0 1px 0 rgba(255,255,255,0.1), 0 4px 12px rgba(0,0,0,0.4), 0 16px 48px rgba(0,0,0,0.4)',
  // Pressed state
  pressed: 'inset 0 2px 4px rgba(0,0,0,0.3), inset 0 1px 2px rgba(0,0,0,0.2)',
  // Card
  card: 'inset 0 1px 0 rgba(255,255,255,0.05), 0 1px 2px rgba(0,0,0,0.2), 0 4px 8px rgba(0,0,0,0.2)',
  // Inset
  inset: 'inset 0 2px 4px rgba(0,0,0,0.2), inset 0 0 0 1px rgba(255,255,255,0.06)',
  // Focus rings
  focus: '0 0 0 2px rgba(255, 122, 84, 0.3)',
  focusVisible: '0 0 0 3px rgba(255, 122, 84, 0.4)',
}

// Premium radius system — squircle-inspired
const radius = {
  xs: '6px',
  sm: '10px',
  md: '14px',
  lg: '20px',
  xl: '28px',
  '2xl': '36px',
  pill: '9999px',
}

// Typography scale — Geist-inspired
const typography = {
  // Display sizes for hero sections
  display: {
    xl: { fontSize: '4.5rem', lineHeight: '1.05', letterSpacing: '-0.03em', fontWeight: 700 },
    lg: { fontSize: '3.5rem', lineHeight: '1.1', letterSpacing: '-0.025em', fontWeight: 700 },
    md: { fontSize: '2.5rem', lineHeight: '1.15', letterSpacing: '-0.02em', fontWeight: 700 },
    sm: { fontSize: '2rem', lineHeight: '1.2', letterSpacing: '-0.015em', fontWeight: 600 },
  },
  // Heading sizes
  heading: {
    h1: { fontSize: '1.75rem', lineHeight: '1.25', letterSpacing: '-0.015em', fontWeight: 600 },
    h2: { fontSize: '1.375rem', lineHeight: '1.3', letterSpacing: '-0.01em', fontWeight: 600 },
    h3: { fontSize: '1.125rem', lineHeight: '1.35', letterSpacing: '-0.005em', fontWeight: 600 },
    h4: { fontSize: '1rem', lineHeight: '1.4', letterSpacing: '0', fontWeight: 600 },
  },
  // Body sizes
  body: {
    lg: { fontSize: '1.0625rem', lineHeight: '1.6', letterSpacing: '0' },
    md: { fontSize: '0.9375rem', lineHeight: '1.6', letterSpacing: '0' },
    sm: { fontSize: '0.8125rem', lineHeight: '1.5', letterSpacing: '0.01em' },
    xs: { fontSize: '0.75rem', lineHeight: '1.4', letterSpacing: '0.02em' },
  },
  // Eyebrow / label
  label: {
    lg: { fontSize: '0.8125rem', lineHeight: '1', letterSpacing: '0.08em', fontWeight: 600, textTransform: 'uppercase' },
    md: { fontSize: '0.6875rem', lineHeight: '1', letterSpacing: '0.1em', fontWeight: 600, textTransform: 'uppercase' },
    sm: { fontSize: '0.625rem', lineHeight: '1', letterSpacing: '0.12em', fontWeight: 600, textTransform: 'uppercase' },
  },
}

// Transition curves — premium spring physics
const motion = {
  // Standard easing — feels like physical mass
  ease: 'cubic-bezier(0.22, 1, 0.36, 1)',
  // Snappy — for micro-interactions
  snap: 'cubic-bezier(0.32, 0.72, 0, 1)',
  // Gentle — for large transitions
  gentle: 'cubic-bezier(0.16, 1, 0.3, 1)',
  // Bounce — playful spring
  bounce: 'cubic-bezier(0.34, 1.56, 0.64, 1)',

  // Durations
  duration: {
    instant: '100ms',
    fast: '200ms',
    normal: '400ms',
    slow: '600ms',
    slower: '800ms',
  },
}

let currentMode = 'light'

// Initialize from system preference
if (typeof window !== 'undefined') {
  const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches
  currentMode = prefersDark ? 'dark' : 'light'
}

export const theme = {
  get color() {
    return currentMode === 'dark' ? darkPalette : lightPalette
  },
  get shadow() {
    return currentMode === 'dark' ? darkShadows : lightShadows
  },
  radius,
  typography,
  motion,
}

export function getMode() {
  return currentMode
}

export function setMode(mode) {
  currentMode = mode
  applyThemeVariables()
  document.documentElement.setAttribute('data-theme', mode)
}

export function toggleMode() {
  setMode(currentMode === 'light' ? 'dark' : 'light')
}

export function applyThemeVariables() {
  if (typeof document === 'undefined') return
  const root = document.documentElement
  const colors = theme.color
  const shadows = theme.shadow

  // Core surfaces
  root.style.setProperty('--color-canvas', colors.canvas)
  root.style.setProperty('--color-surface', colors.surface)
  root.style.setProperty('--color-surface-muted', colors.surfaceMuted)
  root.style.setProperty('--color-surface-elevated', colors.surfaceElevated)
  root.style.setProperty('--color-surface-hover', colors.surfaceHover)

  // Borders
  root.style.setProperty('--color-border', colors.border)
  root.style.setProperty('--color-border-light', colors.borderLight)
  root.style.setProperty('--color-border-hover', colors.borderHover)

  // Text
  root.style.setProperty('--color-text', colors.text)
  root.style.setProperty('--color-text-secondary', colors.textSecondary)
  root.style.setProperty('--color-text-muted', colors.textMuted)
  root.style.setProperty('--color-text-inverse', colors.textInverse)

  // Accent
  root.style.setProperty('--color-accent', colors.accent)
  root.style.setProperty('--color-accent-hover', colors.accentHover)
  root.style.setProperty('--color-accent-light', colors.accentLight)
  root.style.setProperty('--color-accent-subtle', colors.accentSubtle)

  // Semantic
  root.style.setProperty('--color-success', colors.success)
  root.style.setProperty('--color-success-light', colors.successLight)
  root.style.setProperty('--color-warning', colors.warning)
  root.style.setProperty('--color-warning-light', colors.warningLight)
  root.style.setProperty('--color-danger', colors.danger)
  root.style.setProperty('--color-danger-light', colors.dangerLight)
  root.style.setProperty('--color-info', colors.info)
  root.style.setProperty('--color-info-light', colors.infoLight)

  // Timeline
  root.style.setProperty('--color-timeline-a', colors.timelineA)
  root.style.setProperty('--color-timeline-a-light', colors.timelineALight)
  root.style.setProperty('--color-timeline-b', colors.timelineB)
  root.style.setProperty('--color-timeline-b-light', colors.timelineBLight)

  // Shadows
  root.style.setProperty('--shadow-ambient', shadows.ambient)
  root.style.setProperty('--shadow-elevated', shadows.elevated)
  root.style.setProperty('--shadow-floating', shadows.floating)
  root.style.setProperty('--shadow-inset-top', shadows.insetTop)
  root.style.setProperty('--shadow-inset-glow', shadows.insetGlow)
  root.style.setProperty('--shadow-focus', shadows.focus)
  root.style.setProperty('--shadow-focus-visible', shadows.focusVisible)
  // Skeuomorphic shadows
  root.style.setProperty('--shadow-sm', shadows.ambient)
  root.style.setProperty('--shadow-md', shadows.elevated)
  root.style.setProperty('--shadow-lg', shadows.floating)
  root.style.setProperty('--shadow-xl', shadows.floating)
  root.style.setProperty('--shadow-card', shadows.card)
  root.style.setProperty('--shadow-pressed', shadows.pressed)
  root.style.setProperty('--shadow-inset', shadows.inset)

  // Radius
  root.style.setProperty('--radius-xs', radius.xs)
  root.style.setProperty('--radius-sm', radius.sm)
  root.style.setProperty('--radius-md', radius.md)
  root.style.setProperty('--radius-lg', radius.lg)
  root.style.setProperty('--radius-xl', radius.xl)
  root.style.setProperty('--radius-2xl', radius['2xl'])
  root.style.setProperty('--radius-pill', radius.pill)

  // Motion
  root.style.setProperty('--ease', motion.ease)
  root.style.setProperty('--ease-snap', motion.snap)
  root.style.setProperty('--ease-gentle', motion.gentle)
  root.style.setProperty('--ease-bounce', motion.bounce)
  root.style.setProperty('--duration-instant', motion.duration.instant)
  root.style.setProperty('--duration-fast', motion.duration.fast)
  root.style.setProperty('--duration-normal', motion.duration.normal)
  root.style.setProperty('--duration-slow', motion.duration.slow)
  root.style.setProperty('--duration-slower', motion.duration.slower)
}
