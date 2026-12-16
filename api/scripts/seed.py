"""Carga el contenido inicial solo si la base no tiene productos.

Corre en cada despliegue (python -m scripts.seed), así que nunca modifica lo que ya existe:
una vez instalado, el contenido se administra desde /admin.
"""
from datetime import UTC, datetime

from sqlalchemy import func, select

from app.database import SessionLocal
from app.models import Project, PublicationStatus, Technology

TECHNOLOGIES = ["Vue 3", "TypeScript", "Python", "AWS", "SAP OData", "Raspberry Pi", "Node.js", "FastAPI", "PostgreSQL", "Docker"]
PROJECTS = [
    {
        "slug": "duit",
        "name": "Duit",
        "tagline": "Cada entrada cuenta.",
        "short_description": "Check-in con QR, membresías, cobranza, caja, compras y reportes en una sola plataforma web para gimnasios, estudios y centros deportivos.",
        "status": "Producto disponible",
        "featured": True,
        "technologies": ["Vue 3", "TypeScript", "FastAPI", "PostgreSQL", "Docker"],
    },
    {
        "slug": "ollin-pulse",
        "name": "Ollin Pulse",
        "tagline": "Concursos interactivos para eventos en vivo",
        "short_description": "Software para producir concursos por equipos con control centralizado, pantalla pública y puntuación automatizada.",
        "status": "Producto disponible",
        "featured": True,
        "technologies": ["Vue 3", "TypeScript", "Node.js"],
    },
    {
        "slug": "ollin-media",
        "name": "Ollin Media",
        "tagline": "Contenido digital administrado desde un solo lugar",
        "short_description": "Plataforma para administrar, programar, distribuir y monitorear contenido en redes de pantallas.",
        "status": "Producto disponible",
        "featured": True,
        "technologies": ["Vue 3", "TypeScript", "AWS"],
    },
]


def slugify(value: str) -> str:
    return value.lower().replace(" ", "-").replace(".", "")


def run() -> None:
    with SessionLocal() as db:
        if db.scalar(select(func.count()).select_from(Project)):
            print("Seed: ya hay productos, no se modifica nada.")
            return

        technology_by_name: dict[str, Technology] = {}
        for name in TECHNOLOGIES:
            technology = db.scalar(select(Technology).where(Technology.name == name))
            if not technology:
                technology = Technology(name=name, slug=slugify(name))
                db.add(technology)
            technology_by_name[name] = technology

        for item in PROJECTS:
            data = item.copy()
            names = data.pop("technologies")
            db.add(Project(
                **data,
                publication_status=PublicationStatus.published,
                published_at=datetime.now(UTC),
                technologies=[technology_by_name[name] for name in names],
            ))
        db.commit()
        print(f"Seed: {len(PROJECTS)} productos iniciales cargados.")


if __name__ == "__main__":
    run()
