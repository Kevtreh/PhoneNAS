/* global process */
import { spawnSync } from 'node:child_process'
for (const args of [
  ['exec', 'tsc', '--', '--noEmit'],
  ['exec', 'vite', '--', 'build', '--config', 'vite.phone.config.ts'],
]) {
  const result = spawnSync('npm', args, {
    stdio: 'inherit',
    env: { ...process.env, PHONENAS_PHONE_BUILD: '1' },
    shell: process.platform === 'win32',
  })
  if (result.status !== 0) process.exit(result.status ?? 1)
}

// Bind generated assets to all frontend source/config inputs, not just an ignored dist directory.
const { createHash } = await import('node:crypto')
const { readdirSync, readFileSync, writeFileSync } = await import('node:fs')
const { join, relative } = await import('node:path')
const files = []
function walk(directory) {
  for (const entry of readdirSync(directory, { withFileTypes: true })) {
    const name = join(directory, entry.name)
    if (entry.isDirectory()) walk(name)
    else if (entry.isFile()) files.push(relative('.', name).replaceAll('\\', '/'))
  }
}
walk('src')
for (const entry of readdirSync('.', { withFileTypes: true })) {
  if (entry.isFile() && /^(index\.html|package(-lock)?\.json|.*config\..*)$/.test(entry.name))
    files.push(entry.name)
}
walk('scripts')
const hash = createHash('sha256')
for (const name of files.sort()) {
  hash.update(name)
  hash.update('\0')
  hash.update(readFileSync(name))
  hash.update('\0')
}
writeFileSync('dist-phone/.vite/source.sha256', hash.digest('hex') + '\n')
