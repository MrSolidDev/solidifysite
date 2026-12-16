import { apiGet } from './api'
import type { PublicDossier } from '@/types/content'

export function listDossiers(signal?: AbortSignal) {
  return apiGet<PublicDossier[]>('/dossiers', signal)
}
