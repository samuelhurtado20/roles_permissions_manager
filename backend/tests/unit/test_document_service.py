"""Unit tests for DocumentIngestionService and its pure helpers.

The embedding provider is faked (no real OpenAI calls). The DB is the
shared in-memory SQLite session from conftest.py.
"""

import shutil

import pytest

from app.core.config import settings
from app.models.document import DocType, DocumentStatus, NivelEgreso, UbvDocument, UbvDocumentChunk
from app.models.project import Project
from app.services.documents import (
    BatchInProgressError,
    DocumentIngestionService,
    build_chunks,
    compute_content_hash,
    decode_document_text,
    get_encoder,
    infer_metadata,
    normalize_text,
)
import app.services.documents as documents_module


class FakeEmbeddingsClient:
    """Fake OpenAI client: counts batch calls, can be switched to failing."""

    def __init__(self):
        self.calls = 0
        self.fail = False

    async def generate_embeddings_batch(self, texts):
        self.calls += 1
        if self.fail:
            raise RuntimeError("OpenAI API circuit breaker is open")
        return [[0.1] * settings.EMBEDDING_DIMENSIONS for _ in texts]


@pytest.mark.parametrize(
    "column_name,enum_class",
    [
        ("doc_type", DocType),
        ("nivel_egreso", NivelEgreso),
        ("status", DocumentStatus),
    ],
)
def test_document_enum_labels_match_migration(column_name, enum_class):
    column_enum = getattr(UbvDocument.__table__.c, column_name).type

    assert column_enum.enums == [member.value for member in enum_class]


@pytest.fixture
def docs_dirs(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    processed = tmp_path / "processed"
    raw.mkdir()
    monkeypatch.setattr(settings, "UBV_DOCS_RAW_DIR", str(raw))
    monkeypatch.setattr(settings, "UBV_DOCS_PROCESSED_DIR", str(processed))
    return raw, processed


def _write(path, content: str):
    path.write_text(content, encoding="utf-8")
    return path


def _reglamento_text(marker: str) -> str:
    return (
        "REGLAMENTO DE PRUEBA\n"
        "CAPÍTULO I\n"
        f"Artículo 1\nTexto del artículo uno {marker}, con contenido suficiente para un fragmento.\n"
        f"Artículo 2\nTexto del artículo dos {marker}, también con contenido suficiente para un fragmento.\n"
    )


class TestHashAndDecode:
    def test_hash_is_stable_and_content_sensitive(self, tmp_path):
        a = _write(tmp_path / "a.txt", "contenido")
        b = _write(tmp_path / "b.txt", "contenido")
        c = _write(tmp_path / "c.txt", "contenido distinto")
        assert compute_content_hash(a) == compute_content_hash(b)
        assert compute_content_hash(a) != compute_content_hash(c)
        assert len(compute_content_hash(a)) == 64

    def test_decode_latin1_fallback(self):
        assert decode_document_text("Informática".encode("latin-1")) == "Informática"
        assert decode_document_text("Informática".encode("utf-8")) == "Informática"

    def test_normalize_strips_accents_and_case(self):
        assert normalize_text("RÚBRICA Artículo") == "rubrica articulo"


class TestInferMetadata:
    @pytest.mark.parametrize(
        "filename,text,expected",
        [
            ("REGLAMENTO DISCIPLINARIO.pdf", "", (DocType.REGLAMENTO, NivelEgreso.GENERAL, True)),
            ("CU_2020_REFORMA REGLAMENTO INGRESO.pdf", "", (DocType.REGLAMENTO, NivelEgreso.GENERAL, True)),
            ("FormatoEvaluacionTEGLic2011.pdf", "", (DocType.RUBRICA, NivelEgreso.LICENCIADO, True)),
            ("rubrica_tsu.pdf", "", (DocType.RUBRICA, NivelEgreso.TSU, True)),
            ("Guia_PFG_2024.pdf", "", (DocType.GUIA_PFG, NivelEgreso.GENERAL, True)),
            ("tesis_referencia.pdf", "", (DocType.TESIS_REFERENCIA, NivelEgreso.GENERAL, True)),
            ("Aranceles_UBV.pdf", "", (DocType.TRAMITE, NivelEgreso.GENERAL, True)),
            ("documento_sin_pistas.pdf", "contenido generico", (DocType.TRAMITE, NivelEgreso.GENERAL, True)),
            ("ambos_niveles.pdf", "Aplica para TSU y Licenciado", (DocType.TRAMITE, NivelEgreso.AMBOS, True)),
            ("reglamento_viejo.pdf", "Este reglamento queda derogado", (DocType.REGLAMENTO, NivelEgreso.GENERAL, False)),
        ],
    )
    def test_inference_table(self, filename, text, expected):
        assert infer_metadata(filename, text) == expected

    def test_filename_precedence_over_content(self):
        doc_type, _, _ = infer_metadata("REGLAMENTO X.pdf", "rubrica de evaluacion")
        assert doc_type == DocType.REGLAMENTO


class TestChunking:
    def test_articles_are_never_merged(self):
        pages = [(1, _reglamento_text("único"))]
        chunks = build_chunks(pages, "reglamento.txt", True, NivelEgreso.GENERAL)
        assert len(chunks) == 2
        assert chunks[0]["metadata_json"]["articulo"] == "Artículo 1"
        assert chunks[1]["metadata_json"]["articulo"] == "Artículo 2"
        assert "uno único" in chunks[0]["content"]
        assert "dos único" not in chunks[0]["content"]
        assert chunks[0]["metadata_json"]["section"] == "CAPÍTULO I"
        assert chunks[0]["metadata_json"]["filename"] == "reglamento.txt"
        assert chunks[0]["metadata_json"]["vigente"] is True
        assert chunks[0]["metadata_json"]["nivel_egreso"] == "General"

    def test_page_attribution_across_pages(self):
        pages = [(1, "Artículo 1\nTexto pagina uno."), (2, "Artículo 2\nTexto pagina dos.")]
        chunks = build_chunks(pages, "doc.txt", True, NivelEgreso.GENERAL)
        assert [c["metadata_json"]["page"] for c in chunks] == [1, 2]

    def test_oversized_segment_windows_with_overlap(self):
        encoder = get_encoder()
        text = "Artículo 9\n" + ("palabra " * 2500)
        chunks = build_chunks([(1, text)], "doc.txt", True, NivelEgreso.GENERAL, encoder=encoder)
        assert len(chunks) >= 3
        tokenized = [encoder.encode(c["content"]) for c in chunks]
        assert all(len(tokens) <= settings.CHUNK_SIZE_TOKENS for tokens in tokenized)
        # Consecutive windows overlap substantially (exact token identity
        # can drift where BPE merges across a slice boundary, so assert a
        # generous suffix/prefix match instead of exact equality).
        shared = 0
        for k in range(1, min(len(tokenized[0]), len(tokenized[1])) + 1):
            if tokenized[0][-k:] == tokenized[1][:k]:
                shared = k
        assert shared >= 50


class TestProcessBatchHappyPath:
    @pytest.mark.asyncio
    async def test_new_txt_is_ingested_and_moved(self, test_db_session, docs_dirs):
        raw, processed = docs_dirs
        _write(raw / "REGLAMENTO PRUEBA.txt", _reglamento_text("versión uno"))
        project = Project(name="Test Project")
        test_db_session.add(project)
        test_db_session.commit()
        fake = FakeEmbeddingsClient()
        service = DocumentIngestionService(
            test_db_session,
            openai_client=fake,
            project_id=project.id,
        )

        summary = await service.process_batch()

        assert (summary.total_found, summary.processed, summary.failed) == (1, 1, 0)
        detail = summary.details[0]
        assert detail.status.value == "processed"
        assert detail.chunks_created >= 2
        assert detail.moved_to == str(processed / "REGLAMENTO PRUEBA.txt")
        assert not (raw / "REGLAMENTO PRUEBA.txt").exists()
        assert (processed / "REGLAMENTO PRUEBA.txt").exists()

        document = test_db_session.query(UbvDocument).one()
        assert document.status == DocumentStatus.PROCESSED
        assert document.project_id == project.id
        assert document.doc_type == DocType.REGLAMENTO
        assert document.total_chunks == detail.chunks_created
        chunks = test_db_session.query(UbvDocumentChunk).filter_by(document_id=document.id).all()
        assert len(chunks) == detail.chunks_created
        assert all(len(chunk.embedding) == settings.EMBEDDING_DIMENSIONS for chunk in chunks)
        assert chunks[0].metadata_json["articulo"] == "Artículo 1"

    @pytest.mark.asyncio
    async def test_empty_raw_dir_yields_zero_summary(self, test_db_session, docs_dirs):
        service = DocumentIngestionService(test_db_session, openai_client=FakeEmbeddingsClient())
        summary = await service.process_batch()
        assert (summary.total_found, summary.processed, summary.skipped_duplicate, summary.failed) == (0, 0, 0, 0)

    @pytest.mark.asyncio
    async def test_missing_raw_dir_raises(self, test_db_session, docs_dirs, monkeypatch, tmp_path):
        monkeypatch.setattr(settings, "UBV_DOCS_RAW_DIR", str(tmp_path / "no-existe"))
        service = DocumentIngestionService(test_db_session, openai_client=FakeEmbeddingsClient())
        with pytest.raises(documents_module.RawDirUnavailableError):
            await service.process_batch()


class TestDeduplication:
    @pytest.mark.asyncio
    async def test_same_content_different_name_is_skipped(self, test_db_session, docs_dirs):
        raw, processed = docs_dirs
        _write(raw / "reglamento.txt", _reglamento_text("dup"))
        fake = FakeEmbeddingsClient()
        service = DocumentIngestionService(test_db_session, openai_client=fake)
        await service.process_batch()
        calls_after_first = fake.calls

        shutil.copy(processed / "reglamento.txt", raw / "copia distinta.txt")
        summary = await service.process_batch()

        assert summary.skipped_duplicate == 1
        assert summary.details[0].filename == "copia distinta.txt"
        assert fake.calls == calls_after_first  # zero provider calls for duplicates
        assert test_db_session.query(UbvDocument).count() == 1
        assert (processed / "copia distinta.txt").exists()

    @pytest.mark.asyncio
    async def test_same_name_different_content_coexists(self, test_db_session, docs_dirs):
        raw, processed = docs_dirs
        _write(raw / "reglamento.txt", _reglamento_text("versión uno"))
        service = DocumentIngestionService(test_db_session, openai_client=FakeEmbeddingsClient())
        await service.process_batch()
        chunks_v1 = test_db_session.query(UbvDocumentChunk).count()

        _write(raw / "reglamento.txt", _reglamento_text("versión dos"))
        summary = await service.process_batch()

        assert summary.processed == 1
        documents = test_db_session.query(UbvDocument).order_by(UbvDocument.filename).all()
        assert len(documents) == 2
        names = [d.filename for d in documents]
        assert "reglamento.txt" in names
        assert any(name.startswith("reglamento_") and name.endswith(".txt") for name in names)
        assert test_db_session.query(UbvDocumentChunk).count() > chunks_v1


class TestFailureIsolation:
    @pytest.mark.asyncio
    async def test_corrupt_pdf_fails_and_batch_continues(self, test_db_session, docs_dirs):
        raw, processed = docs_dirs
        (raw / "roto.pdf").write_bytes(b"esto no es un pdf")
        _write(raw / "reglamento.txt", _reglamento_text("sobrevive"))
        service = DocumentIngestionService(test_db_session, openai_client=FakeEmbeddingsClient())

        summary = await service.process_batch()

        assert (summary.total_found, summary.processed, summary.failed) == (2, 1, 1)
        assert (raw / "roto.pdf").exists()  # stays for retry
        assert (processed / "reglamento.txt").exists()
        failed_rows = test_db_session.query(UbvDocument).filter_by(status=DocumentStatus.FAILED).all()
        assert len(failed_rows) == 1
        assert failed_rows[0].filename == "roto.pdf"
        assert failed_rows[0].error_message
        assert test_db_session.query(UbvDocumentChunk).filter_by(document_id=failed_rows[0].id).count() == 0

    @pytest.mark.asyncio
    async def test_empty_and_unsupported_files_fail_without_row_for_unsupported(self, test_db_session, docs_dirs):
        raw, _ = docs_dirs
        _write(raw / "vacio.txt", "   ")
        _write(raw / "formato.docx", "contenido")
        service = DocumentIngestionService(test_db_session, openai_client=FakeEmbeddingsClient())

        summary = await service.process_batch()

        assert summary.failed == 2
        assert (raw / "vacio.txt").exists() and (raw / "formato.docx").exists()
        assert test_db_session.query(UbvDocument).filter_by(filename="formato.docx").count() == 0

    @pytest.mark.asyncio
    async def test_provider_failure_leaves_no_partial_chunks_and_retry_succeeds(self, test_db_session, docs_dirs):
        raw, processed = docs_dirs
        _write(raw / "reglamento.txt", _reglamento_text("proveedor"))
        fake = FakeEmbeddingsClient()
        fake.fail = True
        service = DocumentIngestionService(test_db_session, openai_client=fake)

        summary = await service.process_batch()

        assert summary.failed == 1
        assert (raw / "reglamento.txt").exists()
        assert test_db_session.query(UbvDocumentChunk).count() == 0
        assert test_db_session.query(UbvDocument).filter_by(status=DocumentStatus.PROCESSED).count() == 0

        fake.fail = False  # a prior FAILED attempt must not dedup (FR-009)
        summary = await service.process_batch()
        assert summary.processed == 1
        assert (processed / "reglamento.txt").exists()

    @pytest.mark.asyncio
    async def test_move_failure_compensates_persisted_document(self, test_db_session, docs_dirs, monkeypatch):
        raw, _ = docs_dirs
        _write(raw / "reglamento.txt", _reglamento_text("movimiento"))
        monkeypatch.setattr(documents_module.shutil, "move", lambda *a, **k: (_ for _ in ()).throw(OSError("disk full")))
        service = DocumentIngestionService(test_db_session, openai_client=FakeEmbeddingsClient())

        summary = await service.process_batch()

        assert summary.failed == 1
        assert "mover" in summary.details[0].error
        assert (raw / "reglamento.txt").exists()
        assert test_db_session.query(UbvDocument).filter_by(status=DocumentStatus.PROCESSED).count() == 0
        assert test_db_session.query(UbvDocumentChunk).count() == 0

    @pytest.mark.asyncio
    async def test_concurrent_batch_is_rejected(self, test_db_session, docs_dirs):
        service = DocumentIngestionService(test_db_session, openai_client=FakeEmbeddingsClient())
        assert documents_module._BATCH_LOCK.acquire(blocking=False)
        try:
            with pytest.raises(BatchInProgressError):
                await service.process_batch()
        finally:
            documents_module._BATCH_LOCK.release()
