import { createContext, useContext, useEffect, useMemo, useState } from 'react'

const STORAGE_KEY = 'had-we-known:view-mode'
const ModeContext = createContext(null)

export function ModeProvider({ children }) {
  const [mode, setMode] = useState(() => {
    if (typeof window === 'undefined') return 'simple'
    return window.localStorage.getItem(STORAGE_KEY) || 'simple'
  })

  useEffect(() => {
    if (typeof window === 'undefined') return
    window.localStorage.setItem(STORAGE_KEY, mode)
  }, [mode])

  const value = useMemo(() => ({
    mode,
    isProfessional: mode === 'professional',
    setMode,
    toggleMode: () => setMode((prev) => (prev === 'professional' ? 'simple' : 'professional')),
  }), [mode])

  return <ModeContext.Provider value={value}>{children}</ModeContext.Provider>
}

export function useMode() {
  const context = useContext(ModeContext)
  if (!context) {
    throw new Error('useMode must be used within ModeProvider')
  }
  return context
}
