import react from '@vitejs/plugin-react'
import path from 'node:path'
import { defineConfig, type Plugin } from 'vite'

/** Fail the release instead of accidentally shipping a demo/test dependency. */
function connectedOnly(): Plugin {
  return {
    name: 'phonenas-connected-only',
    generateBundle() {
      for (const id of this.getModuleIds()) {
        const normalized = id.replaceAll('\\', '/')
        if (/\/src\/(preview|test)\//.test(normalized) || /\.test\.[cm]?[jt]sx?$/.test(normalized))
          this.error('Phone build imports demo or test code')
      }
    },
  }
}
export default defineConfig({
  plugins: [react(), connectedOnly()],
  resolve: { alias: { '@': path.resolve(__dirname, 'src') } },
  build: {
    outDir: 'dist-phone',
    emptyOutDir: true,
    manifest: true,
  },
})
