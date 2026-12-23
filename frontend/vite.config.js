import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// 开发环境：/api 代理到本地 FastAPI（8000 端口），与生产环境 Nginx 转发行为一致
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})