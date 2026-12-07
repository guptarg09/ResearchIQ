
import io
import logging
import uuid

import pytest

from app.core.security import AuthenticatedUser


@pytest.fixture
def auth_user_a(monkeypatch):
    """
    Simulates authenticated User A using the new JWT authentication flow.
    """
    from app.api import dependencies

    user_a = AuthenticatedUser(
        id=uuid.UUID("a1111111-1111-4000-8000-111111111111"),
        email="user_a@example.com",
    )

    def mock_verify_access_token(token):
        if token == "token-user-a":
            return user_a
        raise ValueError("Invalid token")

    monkeypatch.setattr(
        dependencies,
        "verify_access_token",
        mock_verify_access_token,
    )

    return {"Authorization": "Bearer token-user-a"}


@pytest.fixture
def auth_user_b(monkeypatch):
    """
    Simulates a distinct authenticated User B.
    """
    from app.api import dependencies

    user_b = AuthenticatedUser(
        id=uuid.UUID("b2222222-2222-4000-8000-222222222222"),
        email="user_b@example.com",
    )

    def mock_verify_access_token(token):
        if token == "token-user-b":
            return user_b
        raise ValueError("Invalid token")

    monkeypatch.setattr(
        dependencies,
        "verify_access_token",
        mock_verify_access_token,
    )

    return {"Authorization": "Bearer token-user-b"}


def test_project_routes_require_authentication(client):
    """
    Verify that all project endpoints reject unauthenticated requests with 401.
    """
    assert client.get("/api/v1/projects/").status_code == 401
    assert client.post(
        "/api/v1/projects/",
        json={"name": "Test"},
    ).status_code == 401
    assert client.get("/api/v1/projects/1").status_code == 401
    assert client.patch(
        "/api/v1/projects/1",
        json={"name": "New"},
    ).status_code == 401
    assert client.delete("/api/v1/projects/1").status_code == 401


def test_create_project_success(client, auth_user_a):
    """
    Verify that an authenticated user can create a project successfully.
    """
    payload = {
        "name": "Machine Learning Research",
        "description": "Explorations in transformer architectures",
    }

    response = client.post(
        "/api/v1/projects/",
        json=payload,
        headers=auth_user_a,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == payload["name"]
    assert data["description"] == payload["description"]
    assert isinstance(data["id"], int)
    assert isinstance(data["owner_id"], int)
    assert "created_at" in data
    assert "updated_at" in data


def test_create_project_validation_failure(client, auth_user_a):
    """
    Verify that creating a project with an invalid/empty name is rejected with 422.
    """
    response = client.post(
        "/api/v1/projects/",
        json={"name": "", "description": "Invalid"},
        headers=auth_user_a,
    )

    assert response.status_code == 422


def test_list_projects(client, auth_user_a):
    """
    Verify that listing projects returns all projects created by the authenticated user.
    """
    client.post(
        "/api/v1/projects/",
        json={"name": "Project Alpha", "description": "First project"},
        headers=auth_user_a,
    )

    client.post(
        "/api/v1/projects/",
        json={"name": "Project Beta", "description": "Second project"},
        headers=auth_user_a,
    )

    response = client.get(
        "/api/v1/projects/",
        headers=auth_user_a,
    )

    assert response.status_code == 200

    projects = response.json()

    assert len(projects) == 2

    names = [project["name"] for project in projects]

    assert "Project Alpha" in names
    assert "Project Beta" in names


def test_get_project_by_id(client, auth_user_a):
    """
    Verify retrieving a specific project by ID.
    """
    create_res = client.post(
        "/api/v1/projects/",
        json={"name": "Deep Learning Notes"},
        headers=auth_user_a,
    )

    project_id = create_res.json()["id"]

    response = client.get(
        f"/api/v1/projects/{project_id}",
        headers=auth_user_a,
    )

    assert response.status_code == 200
    assert response.json()["id"] == project_id
    assert response.json()["name"] == "Deep Learning Notes"


def test_get_nonexistent_project_returns_404(client, auth_user_a):
    """
    Verify that requesting a nonexistent project returns 404.
    """
    response = client.get(
        "/api/v1/projects/99999",
        headers=auth_user_a,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Project not found"


def test_update_project(client, auth_user_a):
    """
    Verify updating project name and description.
    """
    create_res = client.post(
        "/api/v1/projects/",
        json={"name": "Initial Name", "description": "Initial Desc"},
        headers=auth_user_a,
    )

    project_id = create_res.json()["id"]

    update_payload = {
        "name": "Updated Name",
        "description": "Updated Desc",
    }

    update_res = client.patch(
        f"/api/v1/projects/{project_id}",
        json=update_payload,
        headers=auth_user_a,
    )

    assert update_res.status_code == 200

    data = update_res.json()

    assert data["name"] == "Updated Name"
    assert data["description"] == "Updated Desc"


def test_delete_project(client, auth_user_a):
    """
    Verify deleting a project returns 204 and removes it.
    """
    create_res = client.post(
        "/api/v1/projects/",
        json={"name": "To be deleted"},
        headers=auth_user_a,
    )

    project_id = create_res.json()["id"]

    delete_res = client.delete(
        f"/api/v1/projects/{project_id}",
        headers=auth_user_a,
    )

    assert delete_res.status_code == 204

    get_res = client.get(
        f"/api/v1/projects/{project_id}",
        headers=auth_user_a,
    )

    assert get_res.status_code == 404


def test_project_ownership_isolation(client, monkeypatch):
    """
    CRITICAL SECURITY TEST:

    Verify that User B cannot view, list, update, or delete User A's project.
    """
    from app.api import dependencies

    user_a = AuthenticatedUser(
        id=uuid.UUID("a0000000-aaaa-4000-8000-aaaaaaaaaaaa"),
        email="alice@example.com",
    )

    user_b = AuthenticatedUser(
        id=uuid.UUID("b0000000-bbbb-4000-8000-bbbbbbbbbbbb"),
        email="bob@example.com",
    )

    def mock_verify_access_token(token):
        if token == "token-alice":
            return user_a

        if token == "token-bob":
            return user_b

        raise ValueError("Invalid token")

    monkeypatch.setattr(
        dependencies,
        "verify_access_token",
        mock_verify_access_token,
    )

    alice_header = {"Authorization": "Bearer token-alice"}
    bob_header = {"Authorization": "Bearer token-bob"}

    # 1. Alice creates a project.
    create_res = client.post(
        "/api/v1/projects/",
        json={
            "name": "Alice Confidential",
            "description": "Top secret",
        },
        headers=alice_header,
    )

    assert create_res.status_code == 201

    alice_project_id = create_res.json()["id"]

    # 2. Bob lists his projects.
    bob_list_res = client.get(
        "/api/v1/projects/",
        headers=bob_header,
    )

    assert bob_list_res.status_code == 200
    assert len(bob_list_res.json()) == 0

    # 3. Bob attempts to access Alice's project.
    bob_get_res = client.get(
        f"/api/v1/projects/{alice_project_id}",
        headers=bob_header,
    )

    assert bob_get_res.status_code == 404

    # 4. Bob attempts to update Alice's project.
    bob_update_res = client.patch(
        f"/api/v1/projects/{alice_project_id}",
        json={"name": "Bob Hijack"},
        headers=bob_header,
    )

    assert bob_update_res.status_code == 404

    # 5. Bob attempts to delete Alice's project.
    bob_delete_res = client.delete(
        f"/api/v1/projects/{alice_project_id}",
        headers=bob_header,
    )

    assert bob_delete_res.status_code == 404

    # 6. Alice can still access her project untouched.
    alice_check_res = client.get(
        f"/api/v1/projects/{alice_project_id}",
        headers=alice_header,
    )

    assert alice_check_res.status_code == 200
    assert alice_check_res.json()["name"] == "Alice Confidential"


def test_create_project_rejects_whitespace_only_name(client, auth_user_a):
    """
    Verify that a whitespace-only project name is rejected with 422.
    """
    response = client.post(
        "/api/v1/projects/",
        json={"name": "   \t\n   "},
        headers=auth_user_a,
    )

    assert response.status_code == 422

    assert (
        "whitespace" in response.text.lower()
        or "empty" in response.text.lower()
    )


def test_create_project_trims_leading_and_trailing_whitespace(
    client,
    auth_user_a,
):
    """
    Verify that leading and trailing whitespace are trimmed from project names.
    """
    response = client.post(
        "/api/v1/projects/",
        json={"name": "   Clean Trimmed Project   "},
        headers=auth_user_a,
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Clean Trimmed Project"


def test_update_project_rejects_whitespace_only_name(client, auth_user_a):
    """
    Verify that updating a project name with whitespace only is rejected with 422.
    """
    create_res = client.post(
        "/api/v1/projects/",
        json={"name": "Original Name"},
        headers=auth_user_a,
    )

    assert create_res.status_code == 201

    project_id = create_res.json()["id"]

    update_res = client.patch(
        f"/api/v1/projects/{project_id}",
        json={"name": "     "},
        headers=auth_user_a,
    )

    assert update_res.status_code == 422


# ─────────────────────────────────────────────────────────────────────────────
# Phase 3 — New tests: project deletion file cleanup
# ─────────────────────────────────────────────────────────────────────────────

def test_delete_project_removes_physical_document_files(
    client,
    auth_user_a,
):
    """
    Deleting a project must remove all associated physical document files from
    the storage directory, not just the database rows.
    """
    from app.modules.documents.service import DocumentService

    # Create project
    proj_res = client.post(
        "/api/v1/projects/",
        json={"name": "Project with files"},
        headers=auth_user_a,
    )
    assert proj_res.status_code == 201
    project_id = proj_res.json()["id"]

    # Upload two documents
    for i in range(2):
        file = io.BytesIO(f"Document content {i}".encode())
        res = client.post(
            f"/api/v1/projects/{project_id}/documents/upload",
            headers=auth_user_a,
            files={"file": (f"doc_{i}.txt", file, "text/plain")},
        )
        assert res.status_code == 201

    # Confirm files exist in isolated temp storage
    storage_path = DocumentService.get_storage_path(project_id)
    files_before = list(storage_path.glob("*.txt"))
    assert len(files_before) == 2

    # Delete the project
    del_res = client.delete(
        f"/api/v1/projects/{project_id}",
        headers=auth_user_a,
    )
    assert del_res.status_code == 204

    # All physical files must be gone
    files_after = [f for f in files_before if f.exists()]
    assert len(files_after) == 0, (
        f"Expected 0 files after project deletion, found: {files_after}"
    )


def test_delete_project_db_failure_does_not_remove_files(
    client,
    auth_user_a,
    monkeypatch,
):
    """
    If the database deletion fails, physical files must NOT be deleted.
    Files should remain intact so no data is lost.
    """
    import app.modules.projects.service as project_service_module
    from app.modules.documents.service import DocumentService

    # Create project and upload a document
    proj_res = client.post(
        "/api/v1/projects/",
        json={"name": "Project fail-safe"},
        headers=auth_user_a,
    )
    assert proj_res.status_code == 201
    project_id = proj_res.json()["id"]

    file = io.BytesIO(b"Critical research data")
    upload_res = client.post(
        f"/api/v1/projects/{project_id}/documents/upload",
        headers=auth_user_a,
        files={"file": ("critical.txt", file, "text/plain")},
    )
    assert upload_res.status_code == 201

    storage_path = DocumentService.get_storage_path(project_id)
    files_before = list(storage_path.glob("*.txt"))
    assert len(files_before) == 1

    # Patch delete_project to fail BEFORE committing
    original_delete = project_service_module.delete_project

    def failing_delete(db, project):
        raise RuntimeError("Simulated DB failure during project deletion")

    monkeypatch.setattr(project_service_module, "delete_project", failing_delete)

    # Attempt deletion — the unhandled RuntimeError propagates through TestClient
    with pytest.raises(RuntimeError, match="Simulated DB failure"):
        client.delete(
            f"/api/v1/projects/{project_id}",
            headers=auth_user_a,
        )

    # Physical files must still exist
    files_after = list(storage_path.glob("*.txt"))
    assert len(files_after) == 1, (
        "Files must not be deleted when the database operation fails"
    )


def test_delete_project_oserror_is_logged_not_raised(
    client,
    auth_user_a,
    monkeypatch,
    caplog,
):
    """
    If a physical file cannot be removed during project deletion (OSError),
    the error must be logged at WARNING level and the endpoint must still
    return 204 — filesystem errors do not abort the HTTP response.
    """
    import app.modules.projects.service as projects_service_module

    # Create project and upload a document
    proj_res = client.post(
        "/api/v1/projects/",
        json={"name": "OSError test project"},
        headers=auth_user_a,
    )
    assert proj_res.status_code == 201
    project_id = proj_res.json()["id"]

    file = io.BytesIO(b"Some content")
    client.post(
        f"/api/v1/projects/{project_id}/documents/upload",
        headers=auth_user_a,
        files={"file": ("oserror_test.txt", file, "text/plain")},
    )

    # Patch os.remove inside the service module to raise OSError
    def mock_remove(path):
        raise OSError(f"Simulated permission error for {path}")

    monkeypatch.setattr(projects_service_module.os, "remove", mock_remove)

    with caplog.at_level(logging.WARNING, logger="app.modules.projects.service"):
        del_res = client.delete(
            f"/api/v1/projects/{project_id}",
            headers=auth_user_a,
        )

    # Endpoint must succeed despite the filesystem error
    assert del_res.status_code == 204

    # Warning must have been emitted
    assert any(
        "Failed to delete document file" in record.message
        for record in caplog.records
    ), f"Expected a WARNING log. Got: {[r.message for r in caplog.records]}"
