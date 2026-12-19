import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

/**
 * Vite config. The dev server runs on port 3000 and proxies /api to the
 * FastAPI backend on port 8000, so the UI and API share an origin.
 */
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      '/api': 'http://127.0.0.1:8000'
    }
  }
})
