import enum
import uuid
from datetime import datetime

from sqlalchemy import JSON, BigInteger, Boolean, Column, DateTime, Enum, ForeignKey, Integer, String, Table, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

JsonType = JSON().with_variant(JSONB(), "postgresql")


class PublicationStatus(str, enum.Enum):
    draft = "draft"
    published = "published"
    archived = "archived"


project_technologies = Table(
    "project_technologies",
    Base.metadata,
    Column("project_id", ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True),
    Column("technology_id", ForeignKey("technologies.id", ondelete="CASCADE"), primary_key=True),
)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Project(TimestampMixin, Base):
    __tablename__ = "projects"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    tagline: Mapped[str | None] = mapped_column(String(300))
    short_description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str | None] = mapped_column(String(100))
    project_url: Mapped[str | None] = mapped_column(String(500))
    repository_url: Mapped[str | None] = mapped_column(String(500))
    featured: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    publication_status: Mapped[PublicationStatus] = mapped_column(Enum(PublicationStatus, name="publication_status"), default=PublicationStatus.draft)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    technologies: Mapped[list["Technology"]] = relationship(secondary=project_technologies, back_populates="projects")
    dossiers: Mapped[list["Dossier"]] = relationship(back_populates="project")

    @property
    def dossier(self) -> "Dossier | None":
        """Dossier publicado ligado al producto (su presentación)."""
        return next((d for d in self.dossiers if d.published_version is not None), None)


class Technology(Base):
    __tablename__ = "technologies"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    icon: Mapped[str | None] = mapped_column(String(500))

    projects: Mapped[list[Project]] = relationship(secondary=project_technologies, back_populates="technologies")


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(500))
    active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")

    sessions: Mapped[list["AdminSession"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class AdminSession(Base):
    __tablename__ = "admin_sessions"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    csrf_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped[User] = relationship(back_populates="sessions")


class Dossier(TimestampMixin, Base):
    """Presentación HTML de un producto o caso (formato Solidify Dossier). Su contenido vive en versiones."""

    __tablename__ = "dossiers"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    kind: Mapped[str] = mapped_column(String(20), index=True)
    project_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("projects.id", ondelete="SET NULL"), index=True)
    published_version_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("dossier_versions.id", ondelete="SET NULL", use_alter=True, name="fk_dossiers_published_version")
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    featured: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    project: Mapped[Project | None] = relationship(back_populates="dossiers")
    versions: Mapped[list["DossierVersion"]] = relationship(
        back_populates="dossier", cascade="all, delete-orphan", order_by="DossierVersion.number.desc()",
        foreign_keys="DossierVersion.dossier_id",
    )
    published_version: Mapped["DossierVersion | None"] = relationship(foreign_keys=[published_version_id], post_update=True)

    @property
    def cover_url(self) -> str | None:
        return self.published_version.url("cover.webp") if self.published_version else None

    @property
    def entry_url(self) -> str | None:
        return self.published_version.url("index.html") if self.published_version else None

    @property
    def pdf_url(self) -> str | None:
        return self.published_version.url("dossier.pdf") if self.published_version else None

    @property
    def slide_count(self) -> int | None:
        return self.published_version.slide_count if self.published_version else None


class DossierVersion(Base):
    __tablename__ = "dossier_versions"
    __table_args__ = (UniqueConstraint("dossier_id", "number", name="uq_dossier_version_number"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    dossier_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("dossiers.id", ondelete="CASCADE"), index=True)
    number: Mapped[int] = mapped_column(Integer)
    storage_key: Mapped[str] = mapped_column(String(80))
    manifest: Mapped[dict] = mapped_column(JsonType)
    source_hash: Mapped[str] = mapped_column(String(64), index=True)
    slide_count: Mapped[int] = mapped_column(Integer)
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    warnings: Mapped[list] = mapped_column(JsonType, default=list)
    note: Mapped[str | None] = mapped_column(String(500))
    uploaded_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    dossier: Mapped[Dossier] = relationship(back_populates="versions", foreign_keys=[dossier_id])
    uploaded_by: Mapped[User | None] = relationship()

    @property
    def base_url(self) -> str:
        return f"/uploads/dossiers/{self.dossier_id}/{self.storage_key}/"

    def url(self, path: str) -> str:
        return self.base_url + path
