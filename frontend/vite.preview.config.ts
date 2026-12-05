import { previewPwa } from './preview-pwa'
import react from '@vitejs/plugin-react'
import path from 'node:path'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), previewPwa()],
  build: {
    modulePreload: false,
    outDir: 'dist-preview',
    emptyOutDir: true,
    rollupOptions: { input: path.resolve(__dirname, 'preview.html') },
  },
})
