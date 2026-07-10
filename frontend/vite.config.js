import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      // Proxy API calls to FastAPI backend during development
      '/predict': 'http://localhost:8000',
      '/model': 'http://localhost:8000',
      '/feedback': 'http://localhost:8000',
    }
  }
})
