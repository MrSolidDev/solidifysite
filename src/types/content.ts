export type PublicationStatus = 'draft' | 'published' | 'archived'

export type Technology = {
  id: string
  name: string
  slug: string
  icon: string | null
}

/** Presentación publicada (dossier) ligada a un producto. */
export type ProjectDossier = {
  slug: string
  kind: DossierKind
  cover_url: string
  entry_url: string
  pdf_url: string
  slide_count: number
}

export type Project = {
  id: string
  slug: string
  name: string
  tagline: string | null
  short_description: string | null
  status: string | null
  project_url: string | null
  repository_url: string | null
  featured: boolean
  publication_status: PublicationStatus
  published_at: string | null
  created_at: string
  updated_at: string
  technologies: Technology[]
  dossier: ProjectDossier | null
}

export type DossierKind = 'producto' | 'caso'

export type DossierSlide = {
  index: number
  title: string
  thumb_url: string
}

export type DossierVersion = {
  id: string
  number: number
  name: string
  tagline: string
  note: string | null
  slide_count: number
  size_bytes: number
  source_hash: string
  warnings: string[]
  uploaded_by: string | null
  created_at: string
  is_published: boolean
  entry_url: string
  pdf_url: string
  cover_url: string
  slides: DossierSlide[]
}

export type Dossier = {
  id: string
  slug: string
  kind: DossierKind
  name: string
  tagline: string
  accent: string | null
  cover_url: string | null
  project_id: string | null
  project_slug: string | null
  featured: boolean
  sort_order: number
  published_version_id: string | null
  published_version_number: number | null
  published_at: string | null
  created_at: string
  updated_at: string
  versions: DossierVersion[]
}

export type DossierUploadResult = {
  created: boolean
  published: boolean
  version: DossierVersion
  dossier: Dossier
}

/** Dossier publicado, tal como lo entrega la galería pública. */
export type PublicDossier = {
  slug: string
  kind: DossierKind
  name: string
  tagline: string
  description: string | null
  accent: string | null
  status: string | null
  audience: string | null
  stack: string[]
  tags: string[]
  slide_count: number
  entry_url: string
  pdf_url: string
  cover_url: string
  slides: DossierSlide[]
}

/** Rechazo del servidor al validar un paquete (HTTP 422). */
export type DossierValidationError = {
  message: string
  errors: string[]
  warnings: string[]
}
