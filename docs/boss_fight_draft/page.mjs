// Открыть сцену (index.html) в браузере без окна: общая часть clip.mjs и comic_tex.mjs. Возвращает { page, close }.
import fs from 'fs'
import http from 'http'
import path from 'path'
import { createRequire } from 'module'
const { chromium } = createRequire(import.meta.url)('playwright')
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg' }
export async function openScene(width) {
  const root = path.resolve('.'),
    srv = http
      .createServer((q, w) => {
        const p = path.join(root, decodeURIComponent(q.url.split('?')[0]))
        fs.readFile(p, (e, d) => {
          if (e) return w.writeHead(404).end()
          w.writeHead(200, { 'content-type': MIME[path.extname(p)] || 'application/octet-stream' }).end(d)
        })
      })
      .listen(0),
    br = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }),
    page = await br.newPage()
  page.on('pageerror', (e) => console.log('ОШИБКА', e.message))
  await page.goto(`http://127.0.0.1:${srv.address().port}/index.html?w=${width}`)
  await page.waitForFunction('window.ready', { timeout: 50000 })
  return { page, close: async () => (await br.close(), srv.close()) }
}
