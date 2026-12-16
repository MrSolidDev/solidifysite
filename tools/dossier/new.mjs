#!/usr/bin/env node
// Crea un dossier nuevo a partir de dossiers/_template.
//
//   npm run dossier:new -- <slug> [--name "Nombre visible"]
import { cpSync, existsSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..')
const args = process.argv.slice(2)
const nameAt = args.indexOf('--name')
const name = nameAt === -1 ? null : args.splice(nameAt, 2)[1]
const slug = args[0]

if (!slug || !/^[a-z0-9]+(-[a-z0-9]+)*$/.test(slug)) {
  console.error('Uso: npm run dossier:new -- <slug> [--name "Nombre visible"]\nEl slug solo admite minúsculas, números y guiones (ej. ollin-pulse).')
  process.exit(2)
}
const target = join(ROOT, 'dossiers', slug)
if (existsSync(target)) {
  console.error(`Ya existe ${relative(process.cwd(), target)}.`)
  process.exit(1)
}

const visible = name ?? slug.split('-').map((w) => w[0].toUpperCase() + w.slice(1)).join(' ')
cpSync(join(ROOT, 'dossiers', '_template'), target, { recursive: true })
const index = join(target, 'index.html')
writeFileSync(index, readFileSync(index, 'utf8').replaceAll('{{SLUG}}', slug).replaceAll('{{NAME}}', visible))

console.log(`✓ Dossier creado en ${relative(process.cwd(), target)}`)
console.log('  1. Edita index.html (metadatos, colores y láminas) y agrega tus capturas en img/.')
console.log('  2. Ábrelo en el navegador para revisarlo; achica la ventana para ver la versión de celular.')
console.log(`  3. npm run dossier:pack -- dossiers/${slug}`)
