import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    strictPort: true, // fail loudly instead of silently moving to another port
    proxy: {
      // Browser calls /api/*; Vite forwards to the backend without the /api prefix.
      // In compose the backend is http://api:8000; running Vite on the host it is localhost.
      '/api': {
        target: process.env.API_PROXY_TARGET ?? 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
