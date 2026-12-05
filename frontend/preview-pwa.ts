import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync, copyFileSync } from 'node:fs'
import path from 'node:path'
import type { Plugin } from 'vite'

/** Build-only plugin, no runtime dependency. Never include backend or user data. */
export function previewPwa(): Plugin {
  return {
    name: 'phonenas-static-demo-pwa',
    writeBundle(options, bundle) {
      const out = path.resolve(options.dir ?? 'dist-preview')
      const html = readFileSync(path.join(out, 'preview.html'))
      writeFileSync(path.join(out, 'index.html'), html)
      const names = Object.keys(bundle)
        .filter((name) => /\.(?:js|css)$/.test(name))
        .sort()
      const version = createHash('sha256').update(html)
      for (const name of names) version.update(readFileSync(path.join(out, name)))
      for (const size of [192, 512])
        copyFileSync(
          path.resolve(`demo-assets/icon-${size}.png`),
          path.join(out, `icon-${size}.png`),
        )
      const icon =
        '<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512"><rect width="512" height="512" rx="96" fill="#090e19"/><rect x="150" y="80" width="212" height="352" rx="36" fill="none" stroke="#2dd4bf" stroke-width="24"/><circle cx="256" cy="375" r="15" fill="#2dd4bf"/></svg>'
      writeFileSync(path.join(out, 'demo-icon.svg'), icon)
      writeFileSync(
        path.join(out, 'manifest.webmanifest'),
        JSON.stringify({
          id: '/',
          name: 'PhoneNAS Demo',
          short_name: 'PhoneNAS',
          description: 'Synthetic data only — aucune donnée réelle',
          start_url: '/',
          scope: '/',
          display: 'standalone',
          background_color: '#090e19',
          theme_color: '#090e19',
          icons: [192, 512].map((size) => ({
            src: `/icon-${size}.png`,
            sizes: `${size}x${size}`,
            type: 'image/png',
            purpose: 'any',
          })),
        }),
      )
      const urls = [
        '/',
        '/index.html',
        '/preview.html',
        '/manifest.webmanifest',
        '/demo-icon.svg',
        '/icon-192.png',
        '/icon-512.png',
        ...names.map((name) => '/' + name),
      ]
      for (const name of ['icon-192.png', 'icon-512.png', 'manifest.webmanifest'])
        version.update(readFileSync(path.join(out, name)))
      version.update(workerSource.toString())
      const worker = workerSource(version.digest('hex').slice(0, 20), urls)
      writeFileSync(path.join(out, 'demo-sw.js'), worker)
    },
  }
}

export function workerSource(version: string, urls: string[]): string {
  return `
const PREFIX = 'phonenas-demo-';
const CACHE = PREFIX + ${JSON.stringify(version)};
const URLS = ${JSON.stringify(urls)};
self.addEventListener('install', event => event.waitUntil((async () => {
  const cache = await caches.open(CACHE);
  for (const url of URLS) {
    const response = await fetch(new Request(url, {cache:'reload', credentials:'omit', redirect:'error'}));
    if (!response.ok || response.redirected) throw new Error('Static precache failed');
    if ((url === '/' || url.endsWith('.html')) && !(await response.clone().text()).includes('<title>PhoneNAS')) throw new Error('Not a demo page');
    await cache.put(url,response);
  }
})()));
self.addEventListener('message', event => {if(event.data === 'ACTIVATE_DEMO_UPDATE') self.skipWaiting()});
self.addEventListener('activate', event => event.waitUntil((async () => {
  for (const key of await caches.keys()) if(key.startsWith(PREFIX) && key !== CACHE) await caches.delete(key);
  await self.clients.claim();
})()));
self.addEventListener('fetch', event => {
  const url = new URL(event.request.url);
  if(event.request.method !== 'GET' || url.origin !== self.location.origin || url.search || !URLS.includes(url.pathname)) return;
  event.respondWith((async () => {
    const cached = await (await caches.open(CACHE)).match(url.pathname);
    if(cached) return cached;
    return fetch(event.request);
  })());
});
`
}
