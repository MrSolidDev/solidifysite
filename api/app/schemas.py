import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from app.models import PublicationStatus


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=200)


class UserRead(ORMModel):
    id: uuid.UUID
    email: str


class TechnologyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=100)
    icon: str | None = Field(default=None, max_length=500)


class TechnologyRead(TechnologyCreate, ORMModel):
    id: uuid.UUID


class ProjectDossier(ORMModel):
    """Presentación publicada de un producto."""

    slug: str
    kind: str
    cover_url: str
    entry_url: str
    pdf_url: str
    slide_count: int


class ProjectBase(BaseModel):
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=160)
    name: str = Field(min_length=1, max_length=200)
    tagline: str | None = Field(default=None, max_length=300)
    short_description: str | None = None
    status: str | None = Field(default=None, max_length=100)
    project_url: HttpUrl | None = None
    repository_url: HttpUrl | None = None
    featured: bool = False
    publication_status: PublicationStatus = PublicationStatus.draft
    published_at: datetime | None = None


class ProjectCreate(ProjectBase):
    technology_ids: list[uuid.UUID] = Field(default_factory=list)


class ProjectUpdate(BaseModel):
    slug: str | None = Field(default=None, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=160)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    tagline: str | None = Field(default=None, max_length=300)
    short_description: str | None = None
    status: str | None = Field(default=None, max_length=100)
    project_url: HttpUrl | None = None
    repository_url: HttpUrl | None = None
    featured: bool | None = None
    publication_status: PublicationStatus | None = None
    published_at: datetime | None = None
    technology_ids: list[uuid.UUID] | None = None


class ProjectRead(ProjectBase, ORMModel):
    id: uuid.UUID
    project_url: str | None
    repository_url: str | None
    created_at: datetime
    updated_at: datetime
    technologies: list[TechnologyRead]
    dossier: ProjectDossier | None


class DossierSlide(BaseModel):
    index: int
    title: str
    thumb_url: str


class DossierVersionRead(BaseModel):
    id: uuid.UUID
    number: int
    name: str
    tagline: str
    note: str | None
    slide_count: int
    size_bytes: int
    source_hash: str
    warnings: list[str]
    uploaded_by: str | None
    created_at: datetime
    is_published: bool
    entry_url: str
    pdf_url: str
    cover_url: str
    slides: list[DossierSlide]


class DossierAdminRead(BaseModel):
    id: uuid.UUID
    slug: str
    kind: str
    name: str
    tagline: str
    accent: str | None
    cover_url: str | None
    project_id: uuid.UUID | None
    project_slug: str | None
    featured: bool
    sort_order: int
    published_version_id: uuid.UUID | None
    published_version_number: int | None
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime
    versions: list[DossierVersionRead]


class DossierUploadResult(BaseModel):
    created: bool
    published: bool
    version: DossierVersionRead
    dossier: DossierAdminRead


class DossierUpdate(BaseModel):
    project_id: uuid.UUID | None = None
    featured: bool | None = None
    sort_order: int | None = Field(default=None, ge=0, le=10_000)


class DossierPublish(BaseModel):
    version_id: uuid.UUID


class DossierPublic(BaseModel):
    slug: str
    kind: str
    name: str
    tagline: str
    description: str | None
    accent: str | None
    status: str | None
    audience: str | None
    stack: list[str]
    tags: list[str]
    featured: bool
    version: int
    published_at: datetime | None
    project_slug: str | None
    slide_count: int
    entry_url: str
    pdf_url: str
    cover_url: str
    slides: list[DossierSlide]
