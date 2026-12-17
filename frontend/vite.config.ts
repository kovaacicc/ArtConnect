import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

const backend = { target: 'http://localhost:8000', changeOrigin: false }

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': backend,
      '/oauth': backend,
      // samo /admin i /admin/..., ne /administrator (React rute admin sučelja), kao u nginxu
      '^/admin(/|$)': backend,
      '/static': backend,
    },
  },

  build: { outDir: 'build' },
})
