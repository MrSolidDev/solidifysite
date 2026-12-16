#!/usr/bin/env node
// Valida y empaqueta un dossier Solidify (formato v1).
//
//   npm run dossier:pack -- <carpeta> [--out dist-dossiers] [--sync-css] [--check]
//
// Revisa el formato, abre el dossier en Edge/Chrome sin ventana (sin JavaScript, igual que en el sitio),
// detecta contenido que se sale de la lámina y desbordes en celular, y genera en <out>/<slug>/:
//   la copia del dossier + dossier.pdf + cover.webp + thumbs/slide-NN.webp + manifest.json
// además de <out>/<slug>.zip (lo que se sube en /admin) y <out>/<slug>-movil.jpg para revisar la vista en celular.
import { copyFileSync, existsSync, mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs'
import { dirname, join, resolve, relative } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { launchBrowser } from './lib/browser.mjs'
import { createZip } from './lib/zip.mjs'
import { FORMAT, checkFiles, checkMarkup, checkCssText, checkMetas, checkReferences, listFiles, sha256 } from './lib/rules.mjs'

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..')
const TEMPLATE_CSS = join(ROOT, 'dossiers', '_template', 'dossier.css')
const SLIDE_W = 1280
const SLIDE_H = 720
const THUMB_SCALE = 0.375 // 480 × 270
const MOBILE = { width: 390, height: 844 }

// ---------- argumentos ----------
const args = process.argv.slice(2)
const flag = (name) => { const i = args.indexOf(name); if (i === -1) return false; args.splice(i, 1); return true }
const option = (name, fallback) => { const i = args.indexOf(name); if (i === -1) return fallback; const v = args[i + 1]; args.splice(i, 2); return v }
const syncCss = flag('--sync-css')
const checkOnly = flag('--check')
const outRoot = resolve(option('--out', join(ROOT, 'dist-dossiers')))
const source = args[0] ? resolve(args[0]) : null
if (!source || !existsSync(join(source))) {
  console.error('Uso: npm run dossier:pack -- <carpeta-del-dossier> [--out dist-dossiers] [--sync-css] [--check]')
  process.exit(2)
}

// ---------- reporte ----------
const errors = []
const warnings = []
const report = { error: (m) => { if (!errors.includes(m)) errors.push(m) }, warn: (m) => { if (!warnings.includes(m)) warnings.push(m) } }
const step = (m) => console.log(`· ${m}`)

// ---------- 1. Revisión estática ----------
step(`Revisando ${relative(process.cwd(), source) || source}`)
const cssPath = join(source, 'dossier.css')
if (existsSync(cssPath) && existsSync(TEMPLATE_CSS) && sha256(readFileSync(cssPath)) !== sha256(readFileSync(TEMPLATE_CSS))) {
  if (syncCss) { copyFileSync(TEMPLATE_CSS, cssPath); step('dossier.css actualizado desde la plantilla') }
  else report.warn('dossier.css es distinto al de dossiers/_template. Si no lo editaste a propósito, vuelve a correr con --sync-css.')
}

let files = listFiles(source)
const totalBytes = checkFiles(files, report)
const indexFile = files.find((f) => f.path === 'index.html')
let meta = {}
if (indexFile) {
  const html = readFileSync(indexFile.full, 'utf8')
  meta = checkMetas(html, report)
  if (!/<link[^>]+href=["']dossier\.css["']/i.test(html)) report.error('index.html no enlaza dossier.css.')
  if (!existsSync(cssPath)) report.error('Falta dossier.css (cópialo de dossiers/_template).')
}
for (const f of files) {
  if (/\.(html|svg)$/i.test(f.path)) checkMarkup(f.path, readFileSync(f.full, 'utf8'), report)
  else if (/\.css$/i.test(f.path)) checkCssText(f.path, readFileSync(f.full, 'utf8'), report)
}
const unused = checkReferences(files, report)
if (unused.length) report.warn(`Archivos que nada usa (se incluyen igual; bórralos si sobran): ${unused.join(', ')}`)

// ---------- 2. Revisión en el navegador ----------
let slides = []
let browser
const pageUrl = pathToFileURL(join(source, 'index.html')).href

async function load(viewport) {
  await browser.send('Emulation.setDeviceMetricsOverride', { width: viewport.width, height: viewport.height, deviceScaleFactor: 1, mobile: !!viewport.mobile })
  const loaded = browser.once('Page.loadEventFired', 30000)
  await browser.send('Page.navigate', { url: pageUrl })
  await loaded
  await browser.evaluate(`document.fonts.ready.then(() => Promise.all([...document.images].map((i) => i.decode().catch(() => null)))).then(() => true)`)
}

// Elementos que se salen del rectángulo indicado (sin contar los recortados a propósito por un contenedor).
const OUTSIDE = `(root, box, tol) => {
  const clipped = (el) => { for (let p = el.parentElement; p && p !== root; p = p.parentElement) { const s = getComputedStyle(p); if (s.overflowX !== 'visible' || s.overflowY !== 'visible') return true } return false }
  const label = (el) => { const cls = [...el.classList].slice(0, 2).map((c) => '.' + c).join(''); const text = (el.textContent || el.getAttribute('alt') || '').trim().replace(/\\s+/g, ' ').slice(0, 48); return el.tagName.toLowerCase() + cls + (text ? ' «' + text + '»' : '') }
  const out = []
  for (const el of root.querySelectorAll('*')) {
    if (el.closest('svg') && el.tagName.toLowerCase() !== 'svg') continue
    const r = el.getBoundingClientRect()
    if (!r.width && !r.height) continue
    if (clipped(el)) continue
    const dx = Math.max(box.left - r.left, r.right - box.right, 0), dy = Math.max(box.top - r.top, r.bottom - box.bottom, 0)
    if (dx > tol || dy > tol) out.push({ el: label(el), dx: Math.round(dx), dy: Math.round(dy), depth: (() => { let d = 0; for (let p = el; p && p !== root; p = p.parentElement) d++; return d })() })
  }
  // Reporta solo el elemento más externo de cada cadena para no repetir hijos.
  out.sort((a, b) => a.depth - b.depth)
  return out.slice(0, 3).map(({ el, dx, dy }) => el + (dx > tol ? ' +' + dx + 'px a lo ancho' : '') + (dy > tol ? ' +' + dy + 'px a lo alto' : ''))
}`

async function printPdf() {
  const printer = await launchBrowser()
  try {
    await printer.send('Page.enable')
    await printer.send('Emulation.setScriptExecutionDisabled', { value: true })
    const loaded = printer.once('Page.loadEventFired', 30000)
    await printer.send('Page.navigate', { url: pageUrl })
    await loaded
    await printer.evaluate(`document.fonts.ready.then(() => Promise.all([...document.images].map((i) => i.decode().catch(() => null)))).then(() => true)`)
    for (let attempt = 1; ; attempt++) {
      try { return Buffer.from((await printer.send('Page.printToPDF', { printBackground: true, preferCSSPageSize: true })).data, 'base64') }
      catch (err) { if (attempt >= 3) throw err; await new Promise((r) => setTimeout(r, 500 * attempt)) }
    }
  } finally {
    await printer.close()
  }
}

let cleanup = null
try {
  step('Abriendo el navegador')
  browser = await launchBrowser()
  await browser.send('Page.enable')
  await browser.send('Network.enable')
  await browser.send('Emulation.setScriptExecutionDisabled', { value: true }) // igual que el iframe del sitio
  const requested = new Map()
  const failed = new Set()
  browser.on('Network.requestWillBeSent', ({ requestId, request }) => {
    requested.set(requestId, request.url)
    if (!/^(file|data|about|blob):/i.test(request.url)) report.error(`Se intentó cargar un recurso externo: ${request.url}`)
  })
  browser.on('Network.loadingFailed', ({ requestId, errorText }) => {
    const url = requested.get(requestId)
    if (url && !failed.has(url)) { failed.add(url); report.error(`No cargó ${decodeURI(url.replace(pathToFileURL(source).href + '/', ''))} (${errorText}).`) }
  })

  // 2a. Escritorio: láminas de 1280 × 720.
  step('Revisando láminas en escritorio')
  await load({ width: SLIDE_W, height: SLIDE_H })
  const desktop = await browser.evaluate(`(() => {
    const outside = ${OUTSIDE}
    const slides = [...document.querySelectorAll('body > section.slide')].map((s, i) => {
      const r = s.getBoundingClientRect()
      return { index: i + 1, title: (s.dataset.title || '').trim(), x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height,
        overflow: outside(s, r, 2), scroll: s.scrollHeight > s.clientHeight + 1 || s.scrollWidth > s.clientWidth + 1 }
    })
    const stray = [...document.body.children].filter((el) => !el.matches('section.slide, svg[width="0"], svg[aria-hidden="true"]')).map((el) => el.tagName.toLowerCase() + (el.className ? '.' + String(el.className).split(' ')[0] : ''))
    const images = [...document.images].filter((i) => !i.complete || !i.naturalWidth).map((i) => i.getAttribute('src'))
    const missingAlt = [...document.images].filter((i) => !i.hasAttribute('alt')).map((i) => i.getAttribute('src'))
    const fonts = [...document.fonts].filter((f) => f.status === 'error').map((f) => f.family)
    return { slides, stray, images, missingAlt, fonts }
  })()`)

  slides = desktop.slides
  if (!slides.length) report.error('No hay láminas: cada lámina es un <section class="slide"> hijo directo de <body>.')
  if (slides.length > 40) report.warn(`El dossier tiene ${slides.length} láminas; considera resumirlo (más de 40 es pesado de recorrer).`)
  if (desktop.stray.length) report.warn(`Hay elementos sueltos fuera de las láminas: ${desktop.stray.join(', ')}.`)
  for (const s of slides) {
    const name = `Lámina ${s.index}${s.title ? ` (${s.title})` : ''}`
    if (!s.title) report.error(`Lámina ${s.index}: falta data-title; es el nombre que aparece en el índice del visor.`)
    if (Math.round(s.w) !== SLIDE_W || Math.round(s.h) !== SLIDE_H) report.error(`${name}: mide ${Math.round(s.w)} × ${Math.round(s.h)} en lugar de ${SLIDE_W} × ${SLIDE_H}.`)
    if (s.overflow.length) report.error(`${name}: hay contenido fuera de la lámina → ${s.overflow.join('; ')}`)
    else if (s.scroll) report.warn(`${name}: el contenido llena más que la lámina y queda recortado.`)
  }
  for (const src of desktop.images) report.error(`La imagen ${src} no se pudo mostrar.`)
  if (desktop.missingAlt.length) report.warn(`Imágenes sin texto alternativo (alt): ${desktop.missingAlt.join(', ')}`)
  for (const family of new Set(desktop.fonts)) report.error(`La fuente "${family}" no cargó.`)

  // 2b. Celular: las láminas fluyen a una columna.
  step('Revisando vista en celular')
  await load({ ...MOBILE, mobile: true })
  const mobile = await browser.evaluate(`(() => {
    const outside = ${OUTSIDE}
    const box = { left: 0, top: -1e6, right: document.documentElement.clientWidth, bottom: 1e9 }
    const perSlide = [...document.querySelectorAll('body > section.slide')].map((s, i) => ({ index: i + 1, title: s.dataset.title || '', overflow: outside(s, box, 1) })).filter((s) => s.overflow.length)
    return { scrollWidth: document.documentElement.scrollWidth, clientWidth: document.documentElement.clientWidth, height: document.documentElement.scrollHeight, perSlide }
  })()`)
  if (mobile.clientWidth > MOBILE.width + 1) report.warn(`El navegador no pudo simular ${MOBILE.width}px (usó ${mobile.clientWidth}px); revisa la vista de celular a mano.`)
  if (mobile.scrollWidth > mobile.clientWidth + 1) report.error(`En celular la página se desplaza a lo ancho (${mobile.scrollWidth}px en una pantalla de ${mobile.clientWidth}px).`)
  for (const s of mobile.perSlide) report.error(`Celular, lámina ${s.index}${s.title ? ` (${s.title})` : ''}: se sale de la pantalla → ${s.overflow.join('; ')}`)

  if (!checkOnly && !errors.length) {
    mkdirSync(outRoot, { recursive: true })
    const shot = await browser.send('Page.captureScreenshot', {
      format: 'jpeg', quality: 72, captureBeyondViewport: true,
      clip: { x: 0, y: 0, width: mobile.clientWidth, height: Math.min(mobile.height, 60000), scale: 1 },
    })
    writeFileSync(join(outRoot, `${meta.slug}-movil.jpg`), Buffer.from(shot.data, 'base64'))

    // 3. Productos: miniaturas, portada y PDF.
    step('Generando miniaturas, portada y PDF')
    await load({ width: SLIDE_W, height: SLIDE_H })
    // Se arma en una carpeta temporal y solo reemplaza a la anterior si todo salió bien.
    const finalPkg = join(outRoot, meta.slug)
    if (relative(outRoot, finalPkg).startsWith('..') || finalPkg === outRoot) throw new Error('Ruta de salida inválida.')
    const pkg = `${finalPkg}.tmp`
    rmSync(pkg, { recursive: true, force: true })
    mkdirSync(join(pkg, 'thumbs'), { recursive: true })
    cleanup = () => rmSync(pkg, { recursive: true, force: true })
    for (const f of files) { mkdirSync(dirname(join(pkg, f.path)), { recursive: true }); copyFileSync(f.full, join(pkg, f.path)) }

    const capture = async (s, scale, quality) => Buffer.from((await browser.send('Page.captureScreenshot', {
      format: 'webp', quality, captureBeyondViewport: true, clip: { x: s.x, y: s.y, width: SLIDE_W, height: SLIDE_H, scale },
    })).data, 'base64')
    const thumbs = []
    for (const s of slides) {
      const name = `thumbs/slide-${String(s.index).padStart(2, '0')}.webp`
      writeFileSync(join(pkg, name), await capture(s, THUMB_SCALE, 78))
      thumbs.push({ index: s.index, title: s.title, thumb: name })
    }
    writeFileSync(join(pkg, 'cover.webp'), await capture(slides[0], 1, 85))

    // El PDF se imprime en un navegador limpio: tras simular el celular y capturar, Chromium a veces
    // responde "Printing is not available" en la misma pestaña.
    const pdf = await printPdf()
    const pages = (pdf.toString('latin1').match(/\/Type\s*\/Page(?![s\w])/g) ?? []).length
    if (pages && pages !== slides.length) report.warn(`El PDF salió con ${pages} páginas y hay ${slides.length} láminas; revísalo.`)
    writeFileSync(join(pkg, 'dossier.pdf'), pdf)

    // 4. Manifiesto y ZIP.
    const sourceFiles = files.map((f) => ({ path: f.path, size: f.size, sha256: sha256(readFileSync(f.full)) }))
    const manifest = {
      format: Number(FORMAT),
      generator: 'solidify-dossier-pack/1',
      generated_at: new Date().toISOString(),
      ...meta,
      entry: 'index.html',
      pdf: 'dossier.pdf',
      cover: 'cover.webp',
      slides: thumbs,
      css_version: existsSync(cssPath) ? sha256(readFileSync(cssPath)).slice(0, 12) : null,
      source_hash: sha256(Buffer.from(sourceFiles.map((f) => `${f.path}:${f.sha256}`).join('\n'))),
      source_bytes: totalBytes,
      files: sourceFiles,
      warnings,
    }
    writeFileSync(join(pkg, 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n')

    const entries = listFiles(pkg).sort((a, b) => (a.path === 'manifest.json' ? -1 : b.path === 'manifest.json' ? 1 : a.path.localeCompare(b.path)))
    const zip = createZip(entries.map((f) => ({ name: f.path, data: readFileSync(f.full) })))
    writeFileSync(join(outRoot, `${meta.slug}.zip`), zip)
    rmSync(finalPkg, { recursive: true, force: true })
    renameSync(pkg, finalPkg)
    cleanup = null
    step(`Listo: ${slides.length} láminas, PDF de ${(pdf.length / 1048576).toFixed(1)} MB, ZIP de ${(zip.length / 1048576).toFixed(1)} MB`)
  }
} catch (err) {
  report.error(`Falló la revisión en el navegador: ${err.message}`)
  cleanup?.()
} finally {
  await browser?.close()
}

// ---------- resultado ----------
console.log('')
if (warnings.length) { console.log(`Avisos (${warnings.length}):`); for (const w of warnings) console.log(`  ! ${w}`) }
if (errors.length) {
  console.log(`Errores (${errors.length}):`)
  for (const e of errors) console.log(`  ✗ ${e}`)
  console.log('\nNo se generó el paquete. Corrige los errores y vuelve a correr el comando.')
  process.exit(1)
}
if (checkOnly) console.log(`✓ ${meta.name}: ${slides.length} láminas sin errores.`)
else {
  const rel = (p) => relative(process.cwd(), p)
  console.log(`✓ ${meta.name} empaquetado.`)
  console.log(`  Subir en /admin:     ${rel(join(outRoot, `${meta.slug}.zip`))}`)
  console.log(`  Revisar PDF:         ${rel(join(outRoot, meta.slug, 'dossier.pdf'))}`)
  console.log(`  Revisar en celular:  ${rel(join(outRoot, `${meta.slug}-movil.jpg`))}`)
}
