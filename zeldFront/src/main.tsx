import React from 'react'
import { createRoot } from 'react-dom/client'
import RatesPage from './pages/RatesPage'
import './styles.css'

createRoot(document.getElementById('root')!).render(<React.StrictMode><RatesPage /></React.StrictMode>)
