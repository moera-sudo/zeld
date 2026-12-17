// SPDX-License-Identifier: AGPL-3.0-or-later
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The page and the API share one address, so the sign-in cookie works and CORS is not needed
const proxy = { '/api': { target: process.env.API_URL ?? 'http://127.0.0.1:8000' } }

export default defineConfig({
  devtools: {
    // Remove this `apply` property to enable devtools for build as well
    apply: 'serve',
  },
  plugins: [react()],
  server: { proxy },
  preview: { proxy },
})
