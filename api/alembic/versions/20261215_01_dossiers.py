"""Dossiers: presentaciones HTML versionadas de productos y casos."""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261215_01"
down_revision: str | None = "20260826_03"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "dossiers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(160), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("project_id", sa.Uuid(), sa.ForeignKey("projects.id", ondelete="SET NULL")),
        sa.Column("published_version_id", sa.Uuid()),
        sa.Column("published_at", sa.DateTime(timezone=True)),
        sa.Column("featured", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("sort_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_dossiers_slug", "dossiers", ["slug"])
    op.create_index("ix_dossiers_kind", "dossiers", ["kind"])
    op.create_index("ix_dossiers_project_id", "dossiers", ["project_id"])
    op.create_table(
        "dossier_versions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dossier_id", sa.Uuid(), sa.ForeignKey("dossiers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("storage_key", sa.String(80), nullable=False),
        sa.Column("manifest", postgresql.JSONB().with_variant(sa.JSON(), "sqlite"), nullable=False),
        sa.Column("source_hash", sa.String(64), nullable=False),
        sa.Column("slide_count", sa.Integer(), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("warnings", postgresql.JSONB().with_variant(sa.JSON(), "sqlite"), nullable=False),
        sa.Column("note", sa.String(500)),
        sa.Column("uploaded_by_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dossier_id", "number", name="uq_dossier_version_number"),
    )
    op.create_index("ix_dossier_versions_dossier_id", "dossier_versions", ["dossier_id"])
    op.create_index("ix_dossier_versions_source_hash", "dossier_versions", ["source_hash"])
    op.create_foreign_key(
        "fk_dossiers_published_version", "dossiers", "dossier_versions",
        ["published_version_id"], ["id"], ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("fk_dossiers_published_version", "dossiers", type_="foreignkey")
    op.drop_index("ix_dossier_versions_source_hash", table_name="dossier_versions")
    op.drop_index("ix_dossier_versions_dossier_id", table_name="dossier_versions")
    op.drop_table("dossier_versions")
    op.drop_index("ix_dossiers_project_id", table_name="dossiers")
    op.drop_index("ix_dossiers_kind", table_name="dossiers")
    op.drop_index("ix_dossiers_slug", table_name="dossiers")
    op.drop_table("dossiers")
