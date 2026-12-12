/// <reference types="vitest/config" />
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // The one .env lives in the repository root. Vite exposes only the VITE_ variables from it to the browser.
  envDir: '..',
  test: {
    environment: 'jsdom',
    setupFiles: './src/__tests__/setup.ts',
  },
})
