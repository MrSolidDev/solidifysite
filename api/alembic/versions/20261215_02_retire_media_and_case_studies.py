"""Retira la galería de imágenes, la descripción larga y los casos de éxito en texto.

La presentación de cada producto o caso ahora es su dossier. Los archivos de imágenes en
uploads/projects los borra el despliegue (el contenedor de migraciones no monta uploads).
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261215_02"
down_revision: str | None = "20261215_01"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

# Proyectos que solo existían para alojar los casos de éxito en texto (los cargaba el seed).
CASE_HOST_PROJECTS = ("plataforma-financiera-sap", "experiencia-retail-interactiva", "preventa-tecnologica-b2b")

publication_status = postgresql.ENUM("draft", "published", "archived", name="publication_status", create_type=False)


def upgrade() -> None:
    op.drop_table("case_studies")
    op.drop_table("project_media")
    op.drop_column("projects", "full_description")
    projects = sa.table("projects", sa.column("slug", sa.String))
    op.execute(projects.delete().where(projects.c.slug.in_(CASE_HOST_PROJECTS)))


def downgrade() -> None:
    # Recrea la estructura vacía; el contenido borrado no se recupera.
    op.add_column("projects", sa.Column("full_description", sa.Text()))
    op.create_table(
        "project_media",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("type", sa.String(30), nullable=False),
        sa.Column("url", sa.String(500), nullable=False),
        sa.Column("alt", sa.String(300), nullable=False, server_default=""),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("project_id", "sort_order", name="uq_project_media_order"),
    )
    op.create_index("ix_project_media_project_id", "project_media", ["project_id"])
    op.create_table(
        "case_studies",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("slug", sa.String(160), nullable=False, unique=True),
        sa.Column("title", sa.String(250), nullable=False),
        sa.Column("challenge", sa.Text(), nullable=False),
        sa.Column("solution", sa.Text(), nullable=False),
        sa.Column("architecture", sa.Text()),
        sa.Column("results", sa.Text(), nullable=False),
        sa.Column("publication_status", publication_status, server_default="draft", nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_case_studies_slug", "case_studies", ["slug"])
    op.create_index("ix_case_studies_project_id", "case_studies", ["project_id"])
