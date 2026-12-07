import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
// Later: the proxy forwards /api calls to your FastAPI backend.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { '/api': 'http://localhost:8000' } }
})
