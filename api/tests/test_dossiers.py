import hashlib
import io
import json
import zipfile
from pathlib import Path

import pytest

from app.config import get_settings

INDEX = """<!doctype html>
<html lang="es-MX">
<head>
<meta charset="utf-8" />
<title>Demo by Solidify</title>
<meta name="description" content="Producto de prueba." />
<meta name="solidify:format" content="1" />
<meta name="solidify:slug" content="{slug}" />
<meta name="solidify:kind" content="producto" />
<meta name="solidify:name" content="Demo" />
<meta name="solidify:tagline" content="Una frase." />
<meta name="solidify:accent" content="#7c3aed" />
<link rel="stylesheet" href="dossier.css" />
{head}
</head>
<body>
<section class="slide" data-title="Portada"><h1>Demo {body}</h1><img src="img/a.png" alt="" /></section>
</body>
</html>
"""


def webp() -> bytes:
    # El servidor solo revisa la firma del archivo; no necesita una imagen decodificable.
    return b"RIFF" + bytes(4) + b"WEBPVP8L" + bytes(16)


def png() -> bytes:
    return bytes([0x89]) + b"PNG" + bytes([13, 10, 26, 10]) + bytes(16)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def make_package(slug: str = "demo", head: str = "", body: str = "", extra: dict[str, bytes] | None = None,
                 tamper: dict[str, bytes] | None = None, raw_entries: list[tuple[str, bytes]] | None = None) -> bytes:
    """Arma un ZIP como el de `npm run dossier:pack`. `extra` entra al manifiesto; `tamper` no."""
    sources = {
        "index.html": INDEX.format(slug=slug, head=head, body=body).encode(),
        "dossier.css": b".slide { width: 1280px; }",
        "img/a.png": png(),
        **(extra or {}),
    }
    files = [{"path": path, "size": len(data), "sha256": sha(data)} for path, data in sorted(sources.items())]
    manifest = {
        "format": 1, "generator": "solidify-dossier-pack/1", "generated_at": "2026-12-15T00:00:00Z",
        "slug": slug, "kind": "producto", "name": "Demo", "tagline": "Una frase.", "accent": "#7c3aed",
        "status": "Disponible", "audience": None, "stack": ["Vue 3"], "tags": ["Pruebas"],
        "title": "Demo by Solidify", "description": "Producto de prueba.",
        "entry": "index.html", "pdf": "dossier.pdf", "cover": "cover.webp",
        "slides": [{"index": 1, "title": "Portada", "thumb": "thumbs/slide-01.webp"}],
        "css_version": "abc", "source_hash": sha("\n".join(f"{f['path']}:{f['sha256']}" for f in files).encode()),
        "source_bytes": sum(f["size"] for f in files), "files": files, "warnings": ["Aviso del empaquetado"],
    }
    entries = {
        "manifest.json": json.dumps(manifest).encode(),
        **sources,
        "dossier.pdf": b"%PDF-1.4\n%%EOF\n",
        "cover.webp": webp(),
        "thumbs/slide-01.webp": webp(),
        **(tamper or {}),
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
        for name, data in raw_entries or []:
            archive.writestr(zipfile.ZipInfo(name), data)
    return buffer.getvalue()


@pytest.fixture(autouse=True)
def upload_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(get_settings(), "upload_directory", str(tmp_path))
    return tmp_path


def upload(client, headers, data: bytes, **form):
    return client.post(
        "/api/admin/dossiers/upload",
        headers=headers,
        files={"file": ("demo.zip", data, "application/zip")},
        data={key: str(value).lower() if isinstance(value, bool) else value for key, value in form.items()},
    )


def disk_path(root: Path, url: str) -> Path:
    return root / url.removeprefix("/uploads/")


def test_upload_requires_admin_and_csrf(admin_client, client):
    admin, _headers = admin_client
    assert upload(admin, {}, make_package()).status_code == 403
    admin.cookies.clear()
    assert client.post("/api/admin/dossiers/upload", files={"file": ("a.zip", b"x")}).status_code == 401


def test_upload_creates_draft_version_with_files(admin_client, upload_dir):
    client, headers = admin_client
    response = upload(client, headers, make_package(), note="Primera versión")
    assert response.status_code == 201, response.text
    result = response.json()
    assert result["created"] is True and result["published"] is False
    version = result["version"]
    assert version["number"] == 1
    assert version["note"] == "Primera versión"
    assert version["uploaded_by"] == "admin@test.local"
    assert version["warnings"] == ["Aviso del empaquetado"]
    assert version["slides"][0]["title"] == "Portada"
    assert disk_path(upload_dir, version["entry_url"]).read_text(encoding="utf-8").startswith("<!doctype html>")
    assert disk_path(upload_dir, version["slides"][0]["thumb_url"]).exists()
    assert not list(upload_dir.rglob("*.staging"))
    # Un borrador no aparece en la galería.
    assert client.get("/api/dossiers").json() == []
    assert client.get("/api/dossiers/demo").status_code == 404


def test_publish_restore_and_unpublish(admin_client):
    client, headers = admin_client
    first = upload(client, headers, make_package(), publish=True).json()
    dossier_id = first["dossier"]["id"]
    public = client.get("/api/dossiers/demo").json()
    assert public["version"] == 1 and public["name"] == "Demo" and public["stack"] == ["Vue 3"]
    assert public["entry_url"] == first["version"]["entry_url"]

    second = upload(client, headers, make_package(body="v2"), note="Cambios").json()
    assert second["created"] is False and second["version"]["number"] == 2
    assert client.get("/api/dossiers/demo").json()["version"] == 1  # sigue publicada la anterior

    client.post(f"/api/admin/dossiers/{dossier_id}/publish", headers=headers, json={"version_id": second["version"]["id"]})
    assert client.get("/api/dossiers/demo").json()["version"] == 2

    restored = client.post(f"/api/admin/dossiers/{dossier_id}/publish", headers=headers, json={"version_id": first["version"]["id"]})
    assert restored.json()["published_version_number"] == 1
    assert client.get("/api/dossiers?kind=producto").json()[0]["version"] == 1
    assert client.get("/api/dossiers?kind=caso").json() == []

    client.post(f"/api/admin/dossiers/{dossier_id}/unpublish", headers=headers)
    assert client.get("/api/dossiers").json() == []


def test_duplicate_content_is_rejected(admin_client):
    client, headers = admin_client
    assert upload(client, headers, make_package()).status_code == 201
    duplicate = upload(client, headers, make_package())
    assert duplicate.status_code == 409
    assert "versión 1" in duplicate.json()["detail"]


def test_links_project_with_same_slug(admin_client):
    client, headers = admin_client
    project = client.post("/api/admin/projects", headers=headers, json={"slug": "demo", "name": "Demo", "publication_status": "published"}).json()
    dossier = upload(client, headers, make_package(), publish=True).json()["dossier"]
    assert dossier["project_id"] == project["id"]
    assert client.get("/api/dossiers/demo").json()["project_slug"] == "demo"
    linked = client.get("/api/projects/demo").json()["dossier"]
    assert linked["slug"] == "demo" and linked["slide_count"] == 1
    assert linked["entry_url"].endswith("/index.html") and linked["cover_url"].endswith("/cover.webp")
    assert [item["slug"] for item in client.get("/api/projects").json()] == ["demo"]
    client.post(f"/api/admin/dossiers/{dossier['id']}/unpublish", headers=headers)
    assert client.get("/api/projects/demo").json()["dossier"] is None
    assert client.get("/api/projects").json() == []


def test_cannot_delete_published_version_but_can_delete_dossier(admin_client, upload_dir):
    client, headers = admin_client
    first = upload(client, headers, make_package(), publish=True).json()
    dossier_id, version_id = first["dossier"]["id"], first["version"]["id"]
    assert client.delete(f"/api/admin/dossiers/{dossier_id}/versions/{version_id}", headers=headers).status_code == 409

    second = upload(client, headers, make_package(body="v2")).json()["version"]
    entry = disk_path(upload_dir, second["entry_url"])
    assert entry.exists()
    assert client.delete(f"/api/admin/dossiers/{dossier_id}/versions/{second['id']}", headers=headers).status_code == 204
    assert not entry.parent.exists()

    assert client.delete(f"/api/admin/dossiers/{dossier_id}", headers=headers).status_code == 204
    assert not (upload_dir / "dossiers" / dossier_id).exists()
    assert client.get("/api/admin/dossiers").json() == []


def test_update_dossier_settings(admin_client):
    client, headers = admin_client
    dossier_id = upload(client, headers, make_package()).json()["dossier"]["id"]
    response = client.patch(f"/api/admin/dossiers/{dossier_id}", headers=headers, json={"featured": True, "sort_order": 3})
    assert response.status_code == 200
    assert response.json()["featured"] is True and response.json()["sort_order"] == 3
    missing = client.patch(f"/api/admin/dossiers/{dossier_id}", headers=headers, json={"project_id": "00000000-0000-0000-0000-000000000000"})
    assert missing.status_code == 422


@pytest.mark.parametrize(
    ("package", "expected"),
    [
        (lambda: make_package(head="<script>alert(1)</script>"), "<script>"),
        (lambda: make_package(body='<span onclick="x()">a</span>'), "onclick="),
        (lambda: make_package(head='<link rel="stylesheet" href="https://fonts.googleapis.com/css2">'), "recurso externo"),
        (lambda: make_package(head='<style>@font-face { src: url(https://evil.test/f.woff2) }</style>'), "recurso externo"),
        (lambda: make_package(body='<iframe src="x.html"></iframe>'), "<iframe>"),
        (lambda: make_package(body='<a href="javascript:alert(1)">a</a>'), "javascript:"),
        (lambda: make_package(body='<img src="img/A.png" alt="" />'), "img/A.png"),
        (lambda: make_package(extra={"notas.txt": b"hola"}), "no permitido"),
        (lambda: make_package(extra={"img/falsa.png": b"<svg onload=alert(1)>"}), "no corresponde"),
        (lambda: make_package(tamper={"dossier.css": b"body{}"}), "cambió después de empaquetar"),
        (lambda: make_package(raw_entries=[("../evil.html", b"x")]), "ruta no permitida"),
        (lambda: make_package(raw_entries=[("C:/evil.html", b"x")]), "ruta no permitida"),
        (lambda: make_package(raw_entries=[("extra.css", b"x")]), "no viene del empaquetado"),
        (lambda: b"esto no es un zip", "ZIP válido"),
    ],
)
def test_invalid_packages_are_rejected(admin_client, upload_dir, package, expected):
    client, headers = admin_client
    response = upload(client, headers, package())
    assert response.status_code == 422, response.text
    errors = response.json()["detail"]["errors"]
    assert any(expected in error for error in errors), errors
    assert not (upload_dir / "dossiers").exists() or not any((upload_dir / "dossiers").rglob("index.html"))


def test_symlink_entries_are_rejected(admin_client):
    client, headers = admin_client
    info = zipfile.ZipInfo("img/link.png")
    info.external_attr = (0o120777 << 16)
    buffer = io.BytesIO(make_package())
    with zipfile.ZipFile(buffer, "a") as archive:
        archive.writestr(info, "/etc/passwd")
    response = upload(client, headers, buffer.getvalue())
    assert response.status_code == 422
    assert any("enlaces simbólicos" in e for e in response.json()["detail"]["errors"])


def test_oversized_zip_is_rejected(admin_client, monkeypatch):
    client, headers = admin_client
    monkeypatch.setattr(get_settings(), "dossier_max_zip_bytes", 1000)
    assert upload(client, headers, make_package()).status_code == 413


def test_real_duit_package_if_built(admin_client):
    """Si existe dist-dossiers/duit.zip (npm run dossier:pack -- dossiers/duit), el servidor lo acepta."""
    package = Path(__file__).resolve().parents[2] / "dist-dossiers" / "duit.zip"
    if not package.exists():
        pytest.skip("Corre npm run dossier:pack -- dossiers/duit para probar con el paquete real")
    client, headers = admin_client
    response = upload(client, headers, package.read_bytes(), publish=True)
    assert response.status_code == 201, response.text
    public = client.get("/api/dossiers/duit").json()
    assert public["slide_count"] == 15 and public["name"] == "Duit"
