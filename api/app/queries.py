from sqlalchemy import Select, select
from sqlalchemy.orm import selectinload

from app.models import Dossier, Project


def project_query() -> Select[tuple[Project]]:
    """Producto con sus tecnologías y su dossier publicado, sin consultas perezosas."""
    return select(Project).options(
        selectinload(Project.technologies),
        selectinload(Project.dossiers).selectinload(Dossier.published_version),
    )
