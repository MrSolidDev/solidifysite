// Genera brand/linkedin/solidify-portada-linkedin.png (3168 × 792, el doble de la medida de LinkedIn para que se vea nítida).
import { writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { launchBrowser } from '../../tools/dossier/lib/browser.mjs'

const here = dirname(fileURLToPath(import.meta.url))
const output = join(here, 'solidify-portada-linkedin.png')
const browser = await launchBrowser()
try {
  await browser.send('Page.enable')
  await browser.send('Emulation.setDeviceMetricsOverride', { width: 1584, height: 396, deviceScaleFactor: 2, mobile: false })
  const loaded = browser.once('Page.loadEventFired')
  await browser.send('Page.navigate', { url: pathToFileURL(join(here, 'portada.html')).href })
  await loaded
  await browser.evaluate('document.fonts.ready.then(() => true)')
  const { data } = await browser.send('Page.captureScreenshot', { format: 'png' })
  writeFileSync(output, Buffer.from(data, 'base64'))
  console.log('Imagen generada:', output)
} finally {
  await browser.close()
}
