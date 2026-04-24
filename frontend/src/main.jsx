import React from 'react'
import { createRoot } from 'react-dom/client'
import { App } from './pages/App'
import { ModeProvider } from './contexts/ModeContext'
import { applyThemeVariables } from './theme'
import './styles.css'

applyThemeVariables()

createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <ModeProvider>
      <App />
    </ModeProvider>
  </React.StrictMode>
)
