import { apiRequest } from './api'
import type { Dossier, DossierUploadResult, Project, PublicationStatus, Technology } from '@/types/content'

export type AdminUser = { id: string; email: string }
export type ProjectPayload = {
  slug: string
  name: string
  tagline: string | null
  short_description: string | null
  status: string | null
  project_url: string | null
  repository_url: string | null
  featured: boolean
  publication_status: PublicationStatus
  technology_ids: string[]
}
export type DossierSettings = {
  project_id?: string | null
  featured?: boolean
  sort_order?: number
}

export const authApi = {
  me: () => apiRequest<AdminUser>('/auth/me'),
  login: (email: string, password: string) => apiRequest<AdminUser>('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  logout: () => apiRequest<void>('/auth/logout', { method: 'POST' }),
}

export const adminApi = {
  projects: () => apiRequest<Project[]>('/admin/projects'),
  createProject: (payload: ProjectPayload) => apiRequest<Project>('/admin/projects', { method: 'POST', body: JSON.stringify(payload) }),
  updateProject: (id: string, payload: Partial<ProjectPayload>) => apiRequest<Project>(`/admin/projects/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  deleteProject: (id: string) => apiRequest<void>(`/admin/projects/${id}`, { method: 'DELETE' }),
  technologies: () => apiRequest<Technology[]>('/technologies'),
  createTechnology: (name: string, slug: string) => apiRequest<Technology>('/admin/technologies', { method: 'POST', body: JSON.stringify({ name, slug, icon: null }) }),
}

export const dossierApi = {
  list: () => apiRequest<Dossier[]>('/admin/dossiers'),
  upload: (file: File, note: string, publish: boolean) => {
    const body = new FormData()
    body.append('file', file)
    body.append('note', note)
    body.append('publish', String(publish))
    return apiRequest<DossierUploadResult>('/admin/dossiers/upload', { method: 'POST', body })
  },
  update: (id: string, payload: DossierSettings) => apiRequest<Dossier>(`/admin/dossiers/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  publish: (id: string, versionId: string) => apiRequest<Dossier>(`/admin/dossiers/${id}/publish`, { method: 'POST', body: JSON.stringify({ version_id: versionId }) }),
  unpublish: (id: string) => apiRequest<Dossier>(`/admin/dossiers/${id}/unpublish`, { method: 'POST' }),
  deleteVersion: (id: string, versionId: string) => apiRequest<void>(`/admin/dossiers/${id}/versions/${versionId}`, { method: 'DELETE' }),
  delete: (id: string) => apiRequest<void>(`/admin/dossiers/${id}`, { method: 'DELETE' }),
}
