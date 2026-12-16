"""Dossiers: carga de paquetes ZIP, versiones, publicación y galería pública.

Archivos: {upload_directory}/dossiers/{dossier_id}/{storage_key}/ servidos por nginx en /uploads/dossiers/...
Cada versión tiene su propia carpeta con una clave aleatoria, así que una versión sin publicar
solo es visible para quien conoce su URL (el administrador) y lo publicado se puede cachear para siempre.
"""
import secrets
import shutil
import uuid
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.dependencies import AdminAccess, DbSession
from app.dossier_package import PackageError, read_package, write_package
from app.models import Dossier, DossierVersion, Project
from app.schemas import (
    DossierAdminRead, DossierPublic, DossierPublish, DossierSlide, DossierUpdate, DossierUploadResult, DossierVersionRead,
)

admin_router = APIRouter()
public_router = APIRouter()


# ---------- almacenamiento ----------

def dossiers_root() -> Path:
    return Path(get_settings().upload_directory).resolve() / "dossiers"


def version_path(dossier_id: uuid.UUID, storage_key: str) -> Path:
    return dossiers_root() / str(dossier_id) / storage_key


def remove_tree(path: Path) -> None:
    root = dossiers_root()
    resolved = path.resolve()
    if root in resolved.parents:
        shutil.rmtree(resolved, ignore_errors=True)


# ---------- serialización ----------

def slides_of(version: DossierVersion) -> list[DossierSlide]:
    base = version.base_url
    return [DossierSlide(index=s["index"], title=s["title"], thumb_url=base + s["thumb"]) for s in version.manifest["slides"]]


def version_read(dossier: Dossier, version: DossierVersion) -> DossierVersionRead:
    base = version.base_url
    return DossierVersionRead(
        id=version.id,
        number=version.number,
        name=version.manifest["name"],
        tagline=version.manifest["tagline"],
        note=version.note,
        slide_count=version.slide_count,
        size_bytes=version.size_bytes,
        source_hash=version.source_hash,
        warnings=version.warnings or [],
        uploaded_by=version.uploaded_by.email if version.uploaded_by else None,
        created_at=version.created_at,
        is_published=dossier.published_version_id == version.id,
        entry_url=base + "index.html",
        pdf_url=base + "dossier.pdf",
        cover_url=base + "cover.webp",
        slides=slides_of(version),
    )


def admin_read(dossier: Dossier) -> DossierAdminRead:
    shown = dossier.published_version or (dossier.versions[0] if dossier.versions else None)
    manifest = shown.manifest if shown else {}
    return DossierAdminRead(
        id=dossier.id,
        slug=dossier.slug,
        kind=dossier.kind,
        name=manifest.get("name", dossier.slug),
        tagline=manifest.get("tagline", ""),
        accent=manifest.get("accent"),
        cover_url=shown.base_url + "cover.webp" if shown else None,
        project_id=dossier.project_id,
        project_slug=dossier.project.slug if dossier.project else None,
        featured=dossier.featured,
        sort_order=dossier.sort_order,
        published_version_id=dossier.published_version_id,
        published_version_number=dossier.published_version.number if dossier.published_version else None,
        published_at=dossier.published_at,
        created_at=dossier.created_at,
        updated_at=dossier.updated_at,
        versions=[version_read(dossier, version) for version in dossier.versions],
    )


def public_read(dossier: Dossier) -> DossierPublic:
    version = dossier.published_version
    assert version is not None
    manifest = version.manifest
    base = version.base_url
    return DossierPublic(
        slug=dossier.slug,
        kind=dossier.kind,
        name=manifest["name"],
        tagline=manifest["tagline"],
        description=manifest.get("description"),
        accent=manifest.get("accent"),
        status=manifest.get("status"),
        audience=manifest.get("audience"),
        stack=manifest.get("stack", []),
        tags=manifest.get("tags", []),
        featured=dossier.featured,
        version=version.number,
        published_at=dossier.published_at,
        project_slug=dossier.project.slug if dossier.project else None,
        slide_count=version.slide_count,
        entry_url=base + "index.html",
        pdf_url=base + "dossier.pdf",
        cover_url=base + "cover.webp",
        slides=slides_of(version),
    )


# ---------- consultas ----------

def dossier_query():
    return select(Dossier).options(
        selectinload(Dossier.versions).selectinload(DossierVersion.uploaded_by),
        selectinload(Dossier.published_version),
        selectinload(Dossier.project),
    )


def dossier_or_404(dossier_id: uuid.UUID, db: DbSession) -> Dossier:
    dossier = db.scalar(dossier_query().where(Dossier.id == dossier_id))
    if not dossier:
        raise HTTPException(status_code=404, detail="Dossier not found")
    return dossier


def reload(dossier_id: uuid.UUID, db: DbSession) -> Dossier:
    db.expire_all()
    return dossier_or_404(dossier_id, db)


def publish(dossier: Dossier, version: DossierVersion) -> None:
    dossier.published_version = version
    dossier.published_at = datetime.now(UTC)
    dossier.kind = version.manifest["kind"]


# ---------- administración ----------

@admin_router.get("/dossiers", response_model=list[DossierAdminRead])
def list_dossiers(_: AdminAccess, db: DbSession) -> list[DossierAdminRead]:
    dossiers = db.scalars(dossier_query().order_by(Dossier.updated_at.desc())).all()
    return [admin_read(dossier) for dossier in dossiers]


@admin_router.get("/dossiers/{dossier_id}", response_model=DossierAdminRead)
def get_dossier(dossier_id: uuid.UUID, _: AdminAccess, db: DbSession) -> DossierAdminRead:
    return admin_read(dossier_or_404(dossier_id, db))


@admin_router.post("/dossiers/upload", response_model=DossierUploadResult, status_code=status.HTTP_201_CREATED)
def upload_dossier(
    user: AdminAccess,
    db: DbSession,
    file: UploadFile = File(),
    note: str = Form(default="", max_length=500),
    publish_now: bool = Form(default=False, alias="publish"),
) -> DossierUploadResult:
    """Recibe el ZIP de `npm run dossier:pack`, lo valida y lo guarda como versión nueva."""
    limit = get_settings().dossier_max_zip_bytes
    try:
        file.file.seek(0, 2)
        size = file.file.tell()
        file.file.seek(0)
        if size > limit:
            raise HTTPException(status_code=413, detail=f"El ZIP pesa más de {limit // 1048576} MB")
        try:
            package = read_package(file.file)
        except PackageError as exc:
            raise HTTPException(
                status_code=422,
                detail={"message": "El paquete no cumple el formato", "errors": exc.errors, "warnings": exc.warnings},
            ) from exc
    finally:
        file.file.close()

    manifest = package.manifest
    dossier = db.scalar(dossier_query().where(Dossier.slug == manifest["slug"]))
    created = dossier is None
    if dossier is None:
        project = db.scalar(select(Project).where(Project.slug == manifest["slug"]))
        dossier = Dossier(id=uuid.uuid4(), slug=manifest["slug"], kind=manifest["kind"], project_id=project.id if project else None)
        db.add(dossier)
    else:
        duplicate = next((v for v in dossier.versions if v.source_hash == package.source_hash), None)
        if duplicate:
            raise HTTPException(status_code=409, detail=f"Este contenido ya está cargado como versión {duplicate.number}")

    number = max((v.number for v in dossier.versions), default=0) + 1
    version = DossierVersion(
        id=uuid.uuid4(),
        dossier_id=dossier.id,
        number=number,
        storage_key=f"v{number}-{secrets.token_hex(8)}",
        manifest=manifest,
        source_hash=package.source_hash,
        slide_count=package.slide_count,
        size_bytes=package.size_bytes,
        warnings=package.warnings,
        note=note.strip() or None,
        uploaded_by_id=user.id,
    )
    target = version_path(dossier.id, version.storage_key)
    write_package(package, target)
    try:
        db.add(version)
        dossier.versions.append(version)
        if publish_now:
            db.flush()
            publish(dossier, version)
        dossier.updated_at = datetime.now(UTC)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        remove_tree(target)
        raise HTTPException(status_code=409, detail="Otra carga del mismo dossier terminó antes; vuelve a intentarlo") from exc
    except Exception:
        db.rollback()
        remove_tree(target)
        raise

    dossier = reload(dossier.id, db)
    saved = next(v for v in dossier.versions if v.id == version.id)
    return DossierUploadResult(created=created, published=publish_now, version=version_read(dossier, saved), dossier=admin_read(dossier))


@admin_router.patch("/dossiers/{dossier_id}", response_model=DossierAdminRead)
def update_dossier(dossier_id: uuid.UUID, payload: DossierUpdate, _: AdminAccess, db: DbSession) -> DossierAdminRead:
    dossier = dossier_or_404(dossier_id, db)
    changes = payload.model_dump(exclude_unset=True)
    if "project_id" in changes and changes["project_id"] is not None and not db.get(Project, changes["project_id"]):
        raise HTTPException(status_code=422, detail="Project does not exist")
    for key, value in changes.items():
        if key in {"featured", "sort_order"} and value is None:
            continue
        setattr(dossier, key, value)
    db.commit()
    return admin_read(reload(dossier.id, db))


@admin_router.post("/dossiers/{dossier_id}/publish", response_model=DossierAdminRead)
def publish_dossier(dossier_id: uuid.UUID, payload: DossierPublish, _: AdminAccess, db: DbSession) -> DossierAdminRead:
    """Publica una versión; con una versión anterior sirve para restaurarla."""
    dossier = dossier_or_404(dossier_id, db)
    version = next((v for v in dossier.versions if v.id == payload.version_id), None)
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    publish(dossier, version)
    db.commit()
    return admin_read(reload(dossier.id, db))


@admin_router.post("/dossiers/{dossier_id}/unpublish", response_model=DossierAdminRead)
def unpublish_dossier(dossier_id: uuid.UUID, _: AdminAccess, db: DbSession) -> DossierAdminRead:
    dossier = dossier_or_404(dossier_id, db)
    dossier.published_version = None
    dossier.published_at = None
    db.commit()
    return admin_read(reload(dossier.id, db))


@admin_router.delete("/dossiers/{dossier_id}/versions/{version_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_version(dossier_id: uuid.UUID, version_id: uuid.UUID, _: AdminAccess, db: DbSession) -> Response:
    dossier = dossier_or_404(dossier_id, db)
    version = next((v for v in dossier.versions if v.id == version_id), None)
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    if dossier.published_version_id == version.id:
        raise HTTPException(status_code=409, detail="Es la versión publicada: publica otra o despublica el dossier antes de borrarla")
    path = version_path(dossier.id, version.storage_key)
    dossier.versions.remove(version)
    db.commit()
    remove_tree(path)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@admin_router.delete("/dossiers/{dossier_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dossier(dossier_id: uuid.UUID, _: AdminAccess, db: DbSession) -> Response:
    dossier = dossier_or_404(dossier_id, db)
    path = dossiers_root() / str(dossier.id)
    dossier.published_version = None
    db.flush()
    db.delete(dossier)
    db.commit()
    remove_tree(path)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- público ----------

@public_router.get("/dossiers", response_model=list[DossierPublic])
def list_public_dossiers(db: DbSession, kind: str | None = None) -> list[DossierPublic]:
    query = (
        dossier_query()
        .where(Dossier.published_version_id.is_not(None))
        .order_by(Dossier.featured.desc(), Dossier.sort_order, Dossier.published_at.desc())
    )
    if kind:
        query = query.where(Dossier.kind == kind)
    return [public_read(dossier) for dossier in db.scalars(query).all()]


@public_router.get("/dossiers/{slug}", response_model=DossierPublic)
def get_public_dossier(slug: str, db: DbSession) -> DossierPublic:
    dossier = db.scalar(dossier_query().where(Dossier.slug == slug, Dossier.published_version_id.is_not(None)))
    if not dossier:
        raise HTTPException(status_code=404, detail="Dossier not found")
    return public_read(dossier)
