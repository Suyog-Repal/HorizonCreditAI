import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
if (process.env.VERCEL && !process.env.VITE_API_BASE_URL) {
  throw new Error('Set VITE_API_BASE_URL to the public Render backend origin in Vercel')
}

export default defineConfig({ plugins: [react()], server: { proxy: { '/api': 'http://127.0.0.1:8000' } } })
