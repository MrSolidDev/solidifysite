def project_payload(publication_status: str = "draft") -> dict:
    return {
        "slug": "duit",
        "name": "DUIT",
        "tagline": "Producto de prueba",
        "short_description": "Descripción corta",
        "status": "Activo",
        "featured": True,
        "publication_status": publication_status,
        "technology_ids": [],
    }


def test_liveness(client):
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_admin_routes_require_authentication(client):
    response = client.get("/api/admin/projects")
    assert response.status_code == 401


def test_admin_mutation_requires_csrf(admin_client):
    client, _headers = admin_client
    response = client.post("/api/admin/projects", json=project_payload())
    assert response.status_code == 403


def test_draft_is_hidden_and_published_project_is_public(admin_client):
    client, headers = admin_client
    draft = client.post("/api/admin/projects", json=project_payload(), headers=headers)
    assert draft.status_code == 201
    assert client.get("/api/projects").json() == []

    project_id = draft.json()["id"]
    published = client.patch(
        f"/api/admin/projects/{project_id}",
        json={"publication_status": "published"},
        headers=headers,
    )
    assert published.status_code == 200

    public = client.get("/api/projects/duit")
    assert public.status_code == 200
    assert public.json()["name"] == "DUIT"


def test_duplicate_slug_returns_conflict(admin_client):
    client, headers = admin_client
    assert client.post("/api/admin/projects", json=project_payload(), headers=headers).status_code == 201
    assert client.post("/api/admin/projects", json=project_payload(), headers=headers).status_code == 409


def test_case_study_endpoints_were_removed(client):
    assert client.get("/api/case-studies").status_code == 404


def test_project_has_no_dossier_until_one_is_published(admin_client):
    client, headers = admin_client
    client.post("/api/admin/projects", json=project_payload("published"), headers=headers)
    assert client.get("/api/projects/duit").json()["dossier"] is None
    assert client.get("/api/projects").json() == []
