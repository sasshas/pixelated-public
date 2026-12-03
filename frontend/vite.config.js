import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig(({ mode }) => {
  // Where the dev server sends API calls and backend-served pictures. Defaults to a backend running on this machine
  // (uvicorn on port 8000); set PIXELATED_API_TARGET in frontend/.env.local (git-ignored) to use another one, such as
  // the Unraid container: PIXELATED_API_TARGET=http://tower:8050
  const env = loadEnv(mode, process.cwd(), '')
  const target = env.PIXELATED_API_TARGET || 'http://localhost:8000'

  return {
    plugins: [vue()],
    build: {
      outDir: 'dist',
      assetsDir: 'assets',
    },
    server: {
      port: 3000,
      proxy: {
        '/api': { target, changeOrigin: true },
        // Pictures the backend serves (saved covers and artwork, the console gallery).
        '/uploads': { target, changeOrigin: true },
        '/console-fallbacks': { target, changeOrigin: true },
      }
    }
  }
})
