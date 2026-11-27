import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
      // WebSocket /ws/* is NOT proxied here — RecorderPage connects directly
      // to ws://localhost:8000 to avoid conflicts with Vite's own HMR WebSocket.
    },
  },
})
