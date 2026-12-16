import uuid

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.dependencies import AdminAccess, DbSession
from app.models import Project, Technology
from app.queries import project_query
from app.schemas import ProjectCreate, ProjectRead, ProjectUpdate, TechnologyCreate, TechnologyRead

router = APIRouter()


def project_or_404(project_id: uuid.UUID, db: DbSession) -> Project:
    project = db.scalar(project_query().where(Project.id == project_id))
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def commit(db: DbSession) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Ya existe un registro con ese slug o nombre") from exc


def technologies_or_422(ids: list[uuid.UUID], db: DbSession) -> list[Technology]:
    technologies = list(db.scalars(select(Technology).where(Technology.id.in_(ids))).all())
    if len(technologies) != len(set(ids)):
        raise HTTPException(status_code=422, detail="One or more technologies do not exist")
    return technologies


@router.get("/projects", response_model=list[ProjectRead])
def list_all_projects(_: AdminAccess, db: DbSession) -> list[Project]:
    return list(db.scalars(project_query().order_by(Project.updated_at.desc())).all())


@router.post("/projects", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project(payload: ProjectCreate, _: AdminAccess, db: DbSession) -> Project:
    project = Project(**payload.model_dump(exclude={"technology_ids"}, mode="json"))
    if payload.technology_ids:
        project.technologies = technologies_or_422(payload.technology_ids, db)
    db.add(project)
    commit(db)
    return project_or_404(project.id, db)


@router.patch("/projects/{project_id}", response_model=ProjectRead)
def update_project(project_id: uuid.UUID, payload: ProjectUpdate, _: AdminAccess, db: DbSession) -> Project:
    project = project_or_404(project_id, db)
    for key, value in payload.model_dump(exclude_unset=True, exclude={"technology_ids"}, mode="json").items():
        setattr(project, key, value)
    if payload.technology_ids is not None:
        project.technologies = technologies_or_422(payload.technology_ids, db)
    commit(db)
    db.expire_all()
    return project_or_404(project.id, db)


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: uuid.UUID, _: AdminAccess, db: DbSession) -> Response:
    # Su dossier, si tiene, se conserva sin producto ligado (project_id pasa a NULL).
    db.delete(project_or_404(project_id, db))
    commit(db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/technologies", response_model=TechnologyRead, status_code=status.HTTP_201_CREATED)
def create_technology(payload: TechnologyCreate, _: AdminAccess, db: DbSession) -> Technology:
    technology = Technology(**payload.model_dump())
    db.add(technology)
    commit(db)
    db.refresh(technology)
    return technology
