import { fileURLToPath } from 'node:url'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    fs: {
      allow: [
        fileURLToPath(new URL('.', import.meta.url)),
        fileURLToPath(new URL('../contracts', import.meta.url)),
      ],
    },
    proxy: {
      '/api': { target: process.env.FOODA_API_TARGET ?? 'http://127.0.0.1:8000', ws: true },
    },
  },
})
