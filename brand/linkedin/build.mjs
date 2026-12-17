// Genera las imágenes de LinkedIn:
//   solidify-portada-linkedin.png (3168 × 792) y solidify-foto-perfil.png (2160 × 2160), al doble de su medida para que se vean nítidas;
//   solidify-foto-perfil.jpg (1080 × 1080, menos de 1 MB) para sitios que limitan el peso.
import { writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { launchBrowser } from '../../tools/dossier/lib/browser.mjs'

const here = dirname(fileURLToPath(import.meta.url))
const images = [
  { page: 'portada.html', output: 'solidify-portada-linkedin.png', width: 1584, height: 396 },
  { page: 'perfil.html', output: 'solidify-foto-perfil.png', width: 1080, height: 1080 },
  { page: 'perfil.html', output: 'solidify-foto-perfil.jpg', width: 1080, height: 1080, scale: 1, quality: 92 },
]

const browser = await launchBrowser()
try {
  await browser.send('Page.enable')
  for (const image of images) {
    await browser.send('Emulation.setDeviceMetricsOverride', { width: image.width, height: image.height, deviceScaleFactor: image.scale ?? 2, mobile: false })
    const loaded = browser.once('Page.loadEventFired')
    await browser.send('Page.navigate', { url: pathToFileURL(join(here, image.page)).href })
    await loaded
    await browser.evaluate('document.fonts.ready.then(() => true)')
    const { data } = await browser.send('Page.captureScreenshot', image.quality ? { format: 'jpeg', quality: image.quality } : { format: 'png' })
    writeFileSync(join(here, image.output), Buffer.from(data, 'base64'))
    console.log('Imagen generada:', join(here, image.output))
  }
} finally {
  await browser.close()
}
