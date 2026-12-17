"""Contract tests for the documents API (contracts/documents-api.md).

Real HTTP flow through TestClient with get_db overridden to the shared
in-memory SQLite session and the OpenAI client faked. The raw/processed
dirs are redirected to tmp_path via settings monkeypatching.
"""

import shutil

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.session import get_db
from app.models.document import UbvDocument, UbvDocumentChunk
from app.models.project import Project
from app.utils.auth import create_access_token
import app.services.documents as documents_module


class FakeEmbeddingsClient:
    def __init__(self):
        self.calls = 0

    async def generate_embeddings_batch(self, texts):
        self.calls += 1
        return [[0.1] * settings.EMBEDDING_DIMENSIONS for _ in texts]


REGLAMENTO = (
    "REGLAMENTO DE PRUEBA\nCAPÍTULO I\n"
    "Artículo 1\nTexto del artículo uno con contenido suficiente.\n"
    "Artículo 2\nTexto del artículo dos con contenido suficiente.\n"
)


def _token(role: str, sub: int = 1) -> str:
    # Map roles to their permission sets per the authorization matrix
    role_permissions: dict[str, list[str]] = {
        "admin": [
            "users:create", "users:read", "users:update", "users:delete",
            "roles:create", "roles:read", "roles:update", "roles:delete",
            "permissions:create", "permissions:read", "permissions:update", "permissions:delete",
            "documents:create", "documents:read", "documents:update", "documents:delete",
            "chat:create", "chat:read", "chat:update", "chat:delete",
            "admin:all",
        ],
        "student": [
            "users:read",
            "users:update",
            "documents:read",
            "chat:create",
            "chat:read",
        ],
        "reader": [
            "users:read",
            "roles:read",
            "permissions:read",
            "documents:read",
            "chat:read",
        ],
        "guest": [],
        "standard": [],  # fallback; tests should use admin/student/reader
    }
    perms = role_permissions.get(role.lower(), [])
    return create_access_token(
        {
            "sub": sub,
            "role": role.lower(),
            "name": "Test",
            "email": f"{role.lower()}@test.local",
            "project_id": 1,
            "permissions": ",".join(perms) if perms else None,
        }
    )


def _auth(role: str) -> dict:
    return {"Authorization": f"Bearer {_token(role)}"}


@pytest.fixture
def docs_env(test_db_session, tmp_path, monkeypatch):
    """TestClient + tmp raw/processed dirs + fake embeddings provider."""
    raw = tmp_path / "raw"
    processed = tmp_path / "processed"
    raw.mkdir()
    test_db_session.add(Project(id=1, name="Test Project"))
    test_db_session.commit()
    monkeypatch.setattr(settings, "UBV_DOCS_RAW_DIR", str(raw))
    monkeypatch.setattr(settings, "UBV_DOCS_PROCESSED_DIR", str(processed))

    fake = FakeEmbeddingsClient()
    monkeypatch.setattr(documents_module, "OpenAIClient", lambda: fake)

    def override_get_db():
        yield test_db_session

    from app.main import app

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, raw, processed, fake
    app.dependency_overrides.pop(get_db, None)


def _seed_document(client, raw, name="reglamento.txt", content=REGLAMENTO):
    (raw / name).write_text(content, encoding="utf-8")
    response = client.post("/documents/process", headers=_auth("ADMIN"))
    assert response.status_code == 200
    return response


class TestProcessEndpoint:
    def test_admin_processes_new_document(self, docs_env, test_db_session):
        client, raw, processed, fake = docs_env
        (raw / "reglamento.txt").write_text(REGLAMENTO, encoding="utf-8")

        response = client.post("/documents/process", headers=_auth("ADMIN"))

        assert response.status_code == 200
        body = response.json()
        assert (body["total_found"], body["processed"], body["failed"]) == (1, 1, 0)
        detail = body["details"][0]
        assert detail["status"] == "processed"
        assert detail["chunks_created"] >= 2
        assert detail["moved_to"] == str(processed / "reglamento.txt")
        assert detail["error"] is None
        assert (processed / "reglamento.txt").exists()
        assert not (raw / "reglamento.txt").exists()
        assert fake.calls == 1
        assert test_db_session.query(UbvDocument).one().project_id == 1

    def test_admin_without_project_cannot_process_documents(self, docs_env):
        client, _, _, _ = docs_env
        token = create_access_token(
            {"sub": 1, "role": "admin", "name": "Test", "project_id": None}
        )

        response = client.post(
            "/documents/process",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 403
        assert response.json()["detail"] == "El usuario autenticado no tiene un proyecto asignado"

    def test_empty_raw_dir_returns_zero_summary(self, docs_env):
        client, _, _, _ = docs_env
        response = client.post("/documents/process", headers=_auth("ADMIN"))
        assert response.status_code == 200
        body = response.json()
        assert body["total_found"] == 0 and body["details"] == []

    def test_missing_raw_dir_returns_503(self, docs_env, tmp_path, monkeypatch):
        client, _, _, _ = docs_env
        monkeypatch.setattr(settings, "UBV_DOCS_RAW_DIR", str(tmp_path / "no-existe"))
        response = client.post("/documents/process", headers=_auth("ADMIN"))
        assert response.status_code == 503

    def test_batch_in_progress_returns_409(self, docs_env):
        client, _, _, _ = docs_env
        assert documents_module._BATCH_LOCK.acquire(blocking=False)
        try:
            response = client.post("/documents/process", headers=_auth("ADMIN"))
        finally:
            documents_module._BATCH_LOCK.release()
        assert response.status_code == 409

    def test_corrupt_file_fails_but_batch_completes(self, docs_env):
        client, raw, processed, _ = docs_env
        (raw / "roto.pdf").write_bytes(b"nope")
        (raw / "reglamento.txt").write_text(REGLAMENTO, encoding="utf-8")

        response = client.post("/documents/process", headers=_auth("ADMIN"))

        assert response.status_code == 200
        body = response.json()
        assert (body["total_found"], body["processed"], body["failed"]) == (2, 1, 1)
        assert (raw / "roto.pdf").exists()
        assert (processed / "reglamento.txt").exists()

    def test_duplicate_content_is_skipped_without_provider_calls(self, docs_env):
        client, raw, processed, fake = docs_env
        _seed_document(client, raw)
        calls = fake.calls
        shutil.copy(processed / "reglamento.txt", raw / "otra copia.txt")

        response = client.post("/documents/process", headers=_auth("ADMIN"))

        assert response.status_code == 200
        body = response.json()
        assert body["skipped_duplicate"] == 1
        assert body["details"][0]["status"] == "skipped_duplicate"
        assert fake.calls == calls


class TestAuthorizationMatrix:
    @pytest.mark.parametrize("role", ["student", "reader", "guest"])
    def test_non_admin_cannot_process(self, docs_env, test_db_session, role):
        client, raw, _, _ = docs_env
        (raw / "reglamento.txt").write_text(REGLAMENTO, encoding="utf-8")

        response = client.post("/documents/process", headers=_auth(role))

        assert response.status_code == 403
        assert (raw / "reglamento.txt").exists()  # untouched
        assert test_db_session.query(UbvDocument).count() == 0

    def test_invalid_token_returns_401(self, docs_env):
        client, _, _, _ = docs_env
        response = client.post(
            "/documents/process", headers={"Authorization": "Bearer token-invalido"}
        )
        assert response.status_code == 401

    def test_missing_token_is_rejected(self, docs_env):
        # Pre-existing framework behavior: HTTPBearer yields 403 when the
        # header is absent (same as /chat/); invalid tokens yield 401.
        client, _, _, _ = docs_env
        response = client.post("/documents/process")
        assert response.status_code in (401, 403)


class TestListAndDelete:
    def test_list_pagination_and_roles(self, docs_env):
        client, raw, _, _ = docs_env
        _seed_document(client, raw)

        response = client.get("/documents/?limit=1&offset=0", headers=_auth("reader"))
        assert response.status_code == 200
        body = response.json()
        assert body["total"] == 1 and body["page"] == 1 and body["pages"] == 1
        record = body["records"][0]
        assert record["filename"] == "reglamento.txt"
        assert record["doc_type"] == "reglamento"
        assert record["nivel_egreso"] == "General"
        assert record["vigente"] is True
        assert record["total_chunks"] >= 2
        assert record["status"] == "processed"
        assert record["processed_at"]

        assert client.get("/documents/", headers=_auth("student")).status_code == 200
        assert client.get("/documents/", headers=_auth("guest")).status_code == 403
        assert client.get("/documents/", headers=_auth("admin")).status_code == 200

    def test_delete_cascades_and_guards(self, docs_env, test_db_session):
        client, raw, _, _ = docs_env
        _seed_document(client, raw)
        document = test_db_session.query(UbvDocument).one()
        doc_id = str(document.id)
        chunks_before = (
            test_db_session.query(UbvDocumentChunk).filter_by(document_id=document.id).count()
        )
        assert chunks_before >= 2

        assert client.delete(
            f"/documents/{doc_id}", headers=_auth("student")
        ).status_code == 403
        assert client.delete(
            f"/documents/{doc_id}", headers=_auth("reader")
        ).status_code == 403
        assert test_db_session.query(UbvDocument).count() == 1

        response = client.delete(f"/documents/{doc_id}", headers=_auth("ADMIN"))
        assert response.status_code == 204
        assert test_db_session.query(UbvDocument).count() == 0
        assert test_db_session.query(UbvDocumentChunk).count() == 0

        assert client.delete(
            f"/documents/{doc_id}", headers=_auth("ADMIN")
        ).status_code == 404
