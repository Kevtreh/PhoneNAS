import console from 'node:console'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
const root = path.resolve('dist-preview')
const manifest = JSON.parse(fs.readFileSync(path.join(root, 'manifest.webmanifest'), 'utf8'))
assert.equal(manifest.display, 'standalone')
assert.equal(manifest.start_url, '/')
assert.equal(manifest.scope, '/')
for (const size of [192, 512]) {
  const icon = fs.readFileSync(path.join(root, `icon-${size}.png`))
  assert.equal(icon.readUInt32BE(16), size)
  assert.equal(icon.readUInt32BE(20), size)
}
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8')
assert.equal(html, fs.readFileSync(path.join(root, 'preview.html'), 'utf8'))
assert.ok(html.includes('worker-src'))
assert.ok(html.includes('manifest.webmanifest'))
const worker = fs.readFileSync(path.join(root, 'demo-sw.js'), 'utf8')
const urls = JSON.parse(worker.match(/const URLS = (\[[^;]+\]);/)[1])
assert.ok(urls.includes('/'))
assert.ok(urls.some((url) => /^\/assets\/.*\.js$/.test(url)))
assert.ok(urls.some((url) => /^\/assets\/.*\.css$/.test(url)))
for (const url of urls) {
  assert.ok(
    /^\/(?:index\.html|preview\.html|manifest\.webmanifest|demo-icon\.svg|icon-(?:192|512)\.png|assets\/[a-zA-Z0-9_.-]+\.(?:js|css))?$/.test(
      url,
    ),
    'Unexpected cache entry',
  )
  assert.ok(fs.existsSync(path.join(root, url === '/' ? 'index.html' : url.slice(1))))
}
assert.ok(!worker.includes('skipWaiting();\nself.addEventListener'))
console.log(
  `Demo build OK: ${urls.length} static cache entries, manifest/icons/CSP present. No API/user data in precache.`,
)
