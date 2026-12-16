// Navegador sin ventana (Edge o Chrome) controlado por el protocolo de DevTools.
// Sin dependencias: Node 22 trae fetch y WebSocket.
import { spawn } from 'node:child_process'
import { existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const CANDIDATES = {
  win32: [
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
  ],
  darwin: [
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
  ],
  linux: ['/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/usr/bin/microsoft-edge'],
}

export function findBrowser() {
  const fromEnv = process.env.DOSSIER_BROWSER
  if (fromEnv) {
    if (!existsSync(fromEnv)) throw new Error(`DOSSIER_BROWSER apunta a un archivo que no existe: ${fromEnv}`)
    return fromEnv
  }
  const found = (CANDIDATES[process.platform] ?? []).find((p) => existsSync(p))
  if (!found) throw new Error('No encontré Edge ni Chrome. Indica la ruta con la variable DOSSIER_BROWSER.')
  return found
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

export async function launchBrowser() {
  const executable = findBrowser()
  const profile = mkdtempSync(join(tmpdir(), 'solidify-dossier-'))
  const proc = spawn(executable, [
    '--headless=new',
    '--remote-debugging-port=0',
    `--user-data-dir=${profile}`,
    '--no-first-run',
    '--no-default-browser-check',
    '--disable-extensions',
    '--hide-scrollbars',
    '--allow-file-access-from-files',
    'about:blank',
  ], { stdio: 'ignore' })

  // Con puerto 0 el navegador elige uno libre y lo escribe en DevToolsActivePort.
  const portFile = join(profile, 'DevToolsActivePort')
  let port
  for (let i = 0; i < 80 && !port; i++) {
    await sleep(150)
    if (existsSync(portFile)) port = Number(readFileSync(portFile, 'utf8').split('\n')[0]) || undefined
  }
  if (!port) { proc.kill(); throw new Error('El navegador no abrió el puerto de depuración.') }

  let wsUrl
  for (let i = 0; i < 40 && !wsUrl; i++) {
    try {
      const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()
      wsUrl = targets.find((t) => t.type === 'page')?.webSocketDebuggerUrl
    } catch { /* aún arrancando */ }
    if (!wsUrl) await sleep(150)
  }
  if (!wsUrl) { proc.kill(); throw new Error('No encontré la pestaña del navegador.') }

  const ws = new WebSocket(wsUrl)
  await new Promise((resolve, reject) => { ws.addEventListener('open', resolve); ws.addEventListener('error', reject) })

  let seq = 0
  const pending = new Map()
  const listeners = new Map()
  ws.addEventListener('message', ({ data }) => {
    const msg = JSON.parse(data)
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id)
      pending.delete(msg.id)
      msg.error ? reject(new Error(`${msg.error.message} (${msg.error.code})`)) : resolve(msg.result)
    } else if (msg.method) {
      for (const fn of listeners.get(msg.method) ?? []) fn(msg.params)
    }
  })

  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++seq
    pending.set(id, { resolve, reject })
    ws.send(JSON.stringify({ id, method, params }))
  })
  const on = (method, fn) => { if (!listeners.has(method)) listeners.set(method, []); listeners.get(method).push(fn) }
  const once = (method, timeout = 15000) => new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error(`Tiempo agotado esperando ${method}`)), timeout)
    const fn = (params) => { clearTimeout(timer); listeners.set(method, listeners.get(method).filter((f) => f !== fn)); resolve(params) }
    on(method, fn)
  })
  const evaluate = async (expression) => {
    const res = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })
    if (res.exceptionDetails) throw new Error(res.exceptionDetails.exception?.description ?? res.exceptionDetails.text)
    return res.result.value
  }
  const close = async () => {
    try { ws.close() } catch { /* ya cerrado */ }
    proc.kill()
    await sleep(300)
    try { rmSync(profile, { recursive: true, force: true }) } catch { /* el navegador puede tardar en soltar archivos */ }
  }

  return { executable, send, on, once, evaluate, close }
}
