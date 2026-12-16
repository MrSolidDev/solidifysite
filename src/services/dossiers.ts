import { apiGet } from './api'
import type { PublicDossier } from '@/types/content'

let cached: Promise<PublicDossier[]> | null = null

/** Se pide una vez por visita: así, abrir una presentación desde el inicio o la galería es inmediato. */
export function listDossiers() {
  cached ??= apiGet<PublicDossier[]>('/dossiers').catch((reason) => {
    cached = null
    throw reason
  })
  return cached
}
