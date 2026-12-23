import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [vue()],
  server: { proxy: { '/data': 'http://localhost:8091' } },
  test: { environment: 'jsdom' },
})
