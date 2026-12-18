import { fileURLToPath } from 'node:url'
import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  const projectDirectory = fileURLToPath(new URL('.', import.meta.url))
  const { VITE_API_BASE_URL } = loadEnv(mode, projectDirectory, 'VITE_')
  const apiTarget = VITE_API_BASE_URL?.replace(/\/+$/, '')

  return {
    plugins: [react()],
    server: apiTarget
      ? {
          proxy: {
            '/api': {
              target: apiTarget,
              changeOrigin: true,
            },
          },
        }
      : undefined,
  }
})
