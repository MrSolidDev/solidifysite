// Reglas del formato Solidify Dossier v1 que se revisan sin navegador.
// El servidor (API) aplicará las mismas reglas al recibir el ZIP: mantener ambas en sincronía.
import { createHash } from 'node:crypto'
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, posix, relative, sep } from 'node:path'

export const FORMAT = '1'
export const ALLOWED_EXT = new Set(['.html', '.css', '.woff2', '.woff', '.png', '.jpg', '.jpeg', '.webp', '.svg', '.gif', '.avif'])
export const MAX_FILE = 8 * 1024 * 1024
export const MAX_TOTAL = 40 * 1024 * 1024
export const KINDS = new Set(['producto', 'caso'])
/** Nombres que genera el empaquetado: no pueden venir en la carpeta fuente. */
export const RESERVED = ['manifest.json', 'dossier.pdf', 'cover.webp', 'thumbs/']
const IGNORED = new Set(['.ds_store', 'thumbs.db', 'desktop.ini'])

export const sha256 = (buf) => createHash('sha256').update(buf).digest('hex')

/** Lista de archivos de la carpeta, con ruta relativa en formato URL (a/b.jpg). */
export function listFiles(root) {
  const out = []
  const walk = (dir) => {
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
      if (entry.name.startsWith('.') || IGNORED.has(entry.name.toLowerCase())) continue
      const full = join(dir, entry.name)
      if (entry.isDirectory()) walk(full)
      else if (entry.isFile()) out.push({ path: relative(root, full).split(sep).join('/'), full, size: statSync(full).size })
    }
  }
  walk(root)
  return out.sort((a, b) => a.path.localeCompare(b.path))
}

export function readMetas(html) {
  const metas = {}
  for (const tag of html.match(/<meta\b[^>]*>/gi) ?? []) {
    const name = /\bname\s*=\s*["']solidify:([a-z-]+)["']/i.exec(tag)?.[1]
    const content = /\bcontent\s*=\s*"([^"]*)"|\bcontent\s*=\s*'([^']*)'/i.exec(tag)
    if (name && content) metas[name.toLowerCase()] = (content[1] ?? content[2]).trim()
  }
  return metas
}

const list = (value) => (value ? value.split(',').map((s) => s.trim()).filter(Boolean) : [])

export function checkMetas(html, report) {
  const m = readMetas(html)
  if (m.format !== FORMAT) report.error(`Falta <meta name="solidify:format" content="${FORMAT}"> (encontrado: ${m.format ?? 'nada'}).`)
  if (!m.slug) report.error('Falta solidify:slug.')
  else if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(m.slug)) report.error(`solidify:slug "${m.slug}" solo admite minúsculas, números y guiones.`)
  if (!m.name) report.error('Falta solidify:name.')
  if (!m.tagline) report.error('Falta solidify:tagline.')
  if (!m.kind) report.error('Falta solidify:kind.')
  else if (!KINDS.has(m.kind)) report.error(`solidify:kind "${m.kind}" no es válido (usa: ${[...KINDS].join(', ')}).`)
  if (m.accent && !/^#[0-9a-f]{6}$/i.test(m.accent)) report.error(`solidify:accent "${m.accent}" debe ser un color #rrggbb.`)
  if (!m.accent) report.warn('Sin solidify:accent: la galería usará el color de Solidify.')
  if (!m.status) report.warn('Sin solidify:status (por ejemplo "Producto disponible").')
  if (!/<title>[^<]+<\/title>/i.test(html)) report.error('Falta <title>.')
  if (!/<meta\s+name=["']description["']/i.test(html)) report.warn('Falta <meta name="description">: se usa como resumen al compartir el enlace.')
  if (!/<html[^>]*\blang=/i.test(html)) report.warn('Falta el atributo lang en <html>.')
  return {
    slug: m.slug, kind: m.kind, name: m.name, tagline: m.tagline, accent: m.accent ?? null,
    status: m.status ?? null, audience: m.audience ?? null, stack: list(m.stack), tags: list(m.tags),
    title: /<title>([^<]*)<\/title>/i.exec(html)?.[1].trim() ?? null,
    description: /<meta\s+name=["']description["']\s+content=["']([^"']*)["']/i.exec(html)?.[1] ?? null,
  }
}

/** Contenido activo o recursos externos: prohibidos en HTML y SVG. */
export function checkMarkup(path, text, report) {
  const where = `${path}:`
  if (/<script\b/i.test(text)) report.error(`${where} contiene <script>. El formato no admite código.`)
  const handler = /<[a-z][^>]*\s(on[a-z]+)\s*=/i.exec(text)
  if (handler) report.error(`${where} contiene el atributo ${handler[1]}=. El formato no admite código.`)
  const embed = /<(iframe|frame|object|embed|form|base|applet)\b/i.exec(text)
  if (embed) report.error(`${where} contiene <${embed[1]}>, no permitido.`)
  if (/<meta[^>]+http-equiv/i.test(text)) report.error(`${where} contiene <meta http-equiv>, no permitido.`)
  if (/javascript:/i.test(text)) report.error(`${where} contiene un enlace javascript:.`)
  const glued = /(\S{1,20})<br\s*\/?>(\S{1,20})/i.exec(text)
  if (glued && path.endsWith('.html')) report.warn(`${where} "${glued[1]}<br>${glued[2]}": deja un espacio antes de <br>; en celular el salto se oculta y las palabras quedarían pegadas.`)
  const placeholder = /\{\{[A-Z_]+\}\}/.exec(text)
  if (placeholder) report.error(`${where} quedó el marcador ${placeholder[0]} de la plantilla.`)

  for (const [, tag, attrs] of text.matchAll(/<([a-z][a-z0-9:-]*)\b([^>]*)>/gi)) {
    if (tag.toLowerCase() === 'a') continue // los enlaces a otros sitios sí se permiten
    for (const [, attr, value] of attrs.matchAll(/\s((?:xlink:)?href|src|srcset|poster|data)\s*=\s*["']([^"']*)["']/gi)) {
      if (/^\s*(https?:)?\/\//i.test(value)) report.error(`${where} <${tag} ${attr}="${value}"> carga un recurso externo. Copia el archivo dentro de la carpeta.`)
    }
  }
  checkCssText(path, text, report)
}

export function checkCssText(path, text, report) {
  for (const [, url] of text.matchAll(/url\(\s*["']?([^"')]+)["']?\s*\)/gi)) {
    if (/^(https?:)?\/\//i.test(url.trim())) report.error(`${path}: url(${url}) carga un recurso externo.`)
  }
  if (/@import\b/i.test(text)) report.error(`${path}: @import no está permitido; usa <link> a archivos locales.`)
  if (/expression\s*\(|behavior\s*:|-moz-binding/i.test(text)) report.error(`${path}: contiene CSS ejecutable, no permitido.`)
}

/** Rutas locales que el archivo referencia, ya resueltas respecto a la raíz. */
export function localReferences(path, text) {
  const base = posix.dirname(path)
  const refs = new Set()
  const add = (raw) => {
    const value = raw.trim().split('#')[0].split('?')[0]
    if (!value || /^([a-z][a-z0-9+.-]*:|\/\/|#)/i.test(raw.trim())) return
    if (value.startsWith('/')) { refs.add({ raw, resolved: null }); return }
    refs.add({ raw, resolved: posix.normalize(posix.join(base, decodeURI(value))) })
  }
  for (const [, tag, attrs] of text.matchAll(/<([a-z][a-z0-9:-]*)\b([^>]*)>/gi)) {
    if (tag.toLowerCase() === 'a') continue
    for (const [, attr, value] of attrs.matchAll(/\s((?:xlink:)?href|src|srcset|poster)\s*=\s*["']([^"']*)["']/gi)) {
      if (attr.toLowerCase() === 'srcset') value.split(',').forEach((part) => add(part.trim().split(/\s+/)[0]))
      else add(value)
    }
  }
  for (const [, url] of text.matchAll(/url\(\s*["']?([^"')]+)["']?\s*\)/gi)) add(url)
  return [...refs]
}

export function checkFiles(files, report) {
  let total = 0
  for (const f of files) {
    total += f.size
    const ext = f.path.slice(f.path.lastIndexOf('.')).toLowerCase()
    if (!ALLOWED_EXT.has(ext)) report.error(`${f.path}: tipo de archivo no permitido (${ext}).`)
    if (f.size > MAX_FILE) report.error(`${f.path}: pesa ${(f.size / 1048576).toFixed(1)} MB; el máximo por archivo es ${MAX_FILE / 1048576} MB.`)
    if (/\s/.test(f.path)) report.error(`${f.path}: el nombre tiene espacios; usa guiones.`)
    else if (/[A-Z]/.test(f.path)) report.warn(`${f.path}: usa minúsculas en los nombres de archivo; el servidor distingue mayúsculas.`)
    if (ext === '.html' && f.path !== 'index.html') report.error(`${f.path}: solo se admite un HTML, index.html.`)
    if (RESERVED.some((r) => (r.endsWith('/') ? f.path.startsWith(r) : f.path === r))) report.error(`${f.path}: nombre reservado para lo que genera el empaquetado.`)
  }
  if (total > MAX_TOTAL) report.error(`La carpeta pesa ${(total / 1048576).toFixed(1)} MB; el máximo es ${MAX_TOTAL / 1048576} MB.`)
  if (!files.some((f) => f.path === 'index.html')) report.error('Falta index.html en la raíz de la carpeta.')
  return total
}

export function checkReferences(files, report) {
  const existing = new Set(files.map((f) => f.path))
  const used = new Set(['index.html'])
  for (const f of files) {
    if (!/\.(html|css|svg)$/i.test(f.path)) continue
    const text = readFileSync(f.full, 'utf8')
    for (const { raw, resolved } of localReferences(f.path, text)) {
      if (!resolved) { report.error(`${f.path}: "${raw}" es una ruta absoluta; usa rutas relativas.`); continue }
      if (resolved.startsWith('..')) { report.error(`${f.path}: "${raw}" sale de la carpeta del dossier.`); continue }
      if (!existing.has(resolved)) {
        const near = [...existing].find((p) => p.toLowerCase() === resolved.toLowerCase())
        report.error(near
          ? `${f.path}: "${raw}" no coincide en mayúsculas con ${near}; en el servidor no cargaría.`
          : `${f.path}: "${raw}" no existe en la carpeta.`)
      }
      used.add(resolved)
    }
  }
  return files.filter((f) => !used.has(f.path)).map((f) => f.path)
}
