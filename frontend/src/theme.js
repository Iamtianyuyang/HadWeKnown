export const theme = {
  color: {
    canvas: '#fafaf8',
    surface: '#ffffff',
    surfaceMuted: '#f4f1eb',
    border: '#e8e5e0',
    text: '#1a1a1a',
    textMuted: '#6b645c',
    accent: '#d97757',
    success: '#5b8a72',
    warning: '#b98538',
    danger: '#c9554d',
    info: '#6b7fd3',
  },
  shadow: {
    soft: '0 12px 32px rgba(28, 26, 23, 0.08)',
    card: '0 6px 18px rgba(28, 26, 23, 0.06)',
  },
  radius: {
    sm: '10px',
    md: '16px',
    lg: '24px',
    pill: '999px',
  },
}

export function applyThemeVariables() {
  if (typeof document === 'undefined') return
  const root = document.documentElement
  root.style.setProperty('--hk-canvas', theme.color.canvas)
  root.style.setProperty('--hk-surface', theme.color.surface)
  root.style.setProperty('--hk-surface-muted', theme.color.surfaceMuted)
  root.style.setProperty('--hk-border', theme.color.border)
  root.style.setProperty('--hk-text', theme.color.text)
  root.style.setProperty('--hk-text-muted', theme.color.textMuted)
  root.style.setProperty('--hk-accent', theme.color.accent)
  root.style.setProperty('--hk-success', theme.color.success)
  root.style.setProperty('--hk-warning', theme.color.warning)
  root.style.setProperty('--hk-danger', theme.color.danger)
  root.style.setProperty('--hk-info', theme.color.info)
  root.style.setProperty('--hk-shadow-soft', theme.shadow.soft)
  root.style.setProperty('--hk-shadow-card', theme.shadow.card)
}
