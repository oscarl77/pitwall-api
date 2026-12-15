/// <reference types="vitest/config" />
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import tailwindcss from "@tailwindcss/vite"

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      // Forward the replay WebSocket to the FastAPI backend (uvicorn default port).
      '/replay': { target: 'ws://localhost:8000', ws: true },
      // REST calls go to /api/* so they never collide with frontend page routes;
      // the prefix is stripped before reaching FastAPI (/api/meetings -> /meetings).
      '/api': {
        target: 'http://localhost:8000',
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    globals: false,
  },
})
