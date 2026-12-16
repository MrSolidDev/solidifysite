from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.dependencies import DbSession
from app.models import Dossier, Project, PublicationStatus, Technology
from app.queries import project_query
from app.schemas import ProjectRead, TechnologyRead

router = APIRouter()


@router.get("/projects", response_model=list[ProjectRead])
def list_projects(db: DbSession, featured: bool | None = None) -> list[Project]:
    """Catálogo: solo productos publicados que ya tienen su presentación (dossier) publicada."""
    query = (
        project_query()
        .where(
            Project.publication_status == PublicationStatus.published,
            Project.dossiers.any(Dossier.published_version_id.is_not(None)),
        )
        .order_by(Project.featured.desc(), Project.published_at.desc())
    )
    if featured is not None:
        query = query.where(Project.featured == featured)
    return list(db.scalars(query).all())


@router.get("/projects/{slug}", response_model=ProjectRead)
def get_project(slug: str, db: DbSession) -> Project:
    project = db.scalar(project_query().where(Project.slug == slug, Project.publication_status == PublicationStatus.published))
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("/technologies", response_model=list[TechnologyRead])
def list_technologies(db: DbSession) -> list[Technology]:
    return list(db.scalars(select(Technology).order_by(Technology.name)).all())
