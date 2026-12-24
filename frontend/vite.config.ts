import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  const apiBase = loadEnv(mode, process.cwd(), 'VITE_').VITE_API_BASE_URL?.trim()
  if (process.env.VERCEL) {
    let url: URL
    try {
      url = new URL(apiBase || '')
    } catch {
      throw new Error('Set VITE_API_BASE_URL to the public HTTPS Render origin in Vercel')
    }
    if (url.protocol !== 'https:' || url.hostname === 'localhost' || url.hostname === '127.0.0.1' || url.pathname !== '/' || url.search || url.hash) {
      throw new Error('VITE_API_BASE_URL must be the public HTTPS Render origin, without /api or another path')
    }
  }
  return { plugins: [react()], server: { proxy: { '/api': 'http://127.0.0.1:8000' } } }
})
