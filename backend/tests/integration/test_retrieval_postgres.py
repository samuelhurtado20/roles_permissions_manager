"""PostgreSQL hybrid retrieval tests using connection-local temporary tables."""

import os

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.chat import ChatRecord, SourceType
from app.models.document import DocumentStatus, UbvDocument, UbvDocumentChunk
from app.services.chat import ChatService
from app.services.retrieval import retrieve_candidates


@pytest.mark.skipif(
    os.environ.get("RAG_TEST_POSTGRES") != "1",
    reason="Requires PostgreSQL with pgvector",
)
def test_postgres_hybrid_search_filters_project_and_failed_documents():
    engine = create_engine(settings.DATABASE_URL)
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            connection.execute(text(
                "CREATE TEMP TABLE ubv_documents "
                "(LIKE public.ubv_documents INCLUDING DEFAULTS) ON COMMIT DROP"
            ))
            connection.execute(text(
                "CREATE TEMP TABLE ubv_document_chunks "
                "(LIKE public.ubv_document_chunks INCLUDING DEFAULTS) ON COMMIT DROP"
            ))
            connection.execute(text(
                "CREATE TEMP TABLE chat_records "
                "(LIKE public.chat_records INCLUDING DEFAULTS) ON COMMIT DROP"
            ))
            with Session(bind=connection) as db:
                docs = [
                    UbvDocument(filename="semantic.txt", content_hash="a" * 64, project_id=1),
                    UbvDocument(filename="lexical.txt", content_hash="b" * 64, project_id=1),
                    UbvDocument(filename="other.txt", content_hash="c" * 64, project_id=2),
                    UbvDocument(
                        filename="failed.txt", content_hash="d" * 64, project_id=1,
                        status=DocumentStatus.FAILED,
                    ),
                ]
                db.add_all(docs)
                db.flush()
                for doc, content, vector in [
                    (docs[0], "Contenido diferente", [1.0, 0.0]),
                    (docs[1], "requisitos de graduación", [0.0, 1.0]),
                    (docs[2], "requisitos de graduación", [1.0, 0.0]),
                    (docs[3], "requisitos de graduación", [1.0, 0.0]),
                ]:
                    db.add(UbvDocumentChunk(
                        document_id=doc.id,
                        chunk_index=0,
                        content=content,
                        metadata_json={"page": 1},
                        embedding=vector + [0.0] * 1534,
                    ))
                db.flush()

                results = retrieve_candidates(
                    db, "requisitos graduación", [1.0, 0.0] + [0.0] * 1534, 1
                )

                assert {document.filename for _, document in results} == {
                    "semantic.txt", "lexical.txt"
                }
                assert results[0][1].filename == "lexical.txt"
                db.add_all([
                    ChatRecord(
                        user_id=1, project_id=1, question="project one",
                        answer="one", source_type=SourceType.OPENAI_API,
                        embedding=[1.0, 0.0] + [0.0] * 1534,
                    ),
                    ChatRecord(
                        user_id=1, project_id=2, question="project two",
                        answer="two", source_type=SourceType.OPENAI_API,
                        embedding=[1.0, 0.0] + [0.0] * 1534,
                    ),
                ])
                db.flush()
                cached = ChatService(db).check_cache(
                    1, [1.0, 0.0] + [0.0] * 1534, project_id=1
                )
                assert cached is not None
                assert cached.answer == "one"
                assert ChatService(db).check_cache(
                    1, [1.0, 0.0] + [0.0] * 1534, project_id=3
                ) is None
        finally:
            transaction.rollback()
    engine.dispose()
