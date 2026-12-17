"""Document ingestion service for the UBV RAG feature.

Pipeline per file in ``UBV_DOCS_RAW_DIR`` (research.md Decisions 1–7):
hash (SHA-256) -> dedup short-circuit -> text extraction -> semantic
chunking -> metadata inference -> batched embeddings -> ONE
transactional insert -> move to ``UBV_DOCS_PROCESSED_DIR`` only after
commit (with a compensating delete if the move itself fails). Every
file is isolated: a failure never stops the batch, never leaves
partial chunks behind, and never moves the source file.
"""

import hashlib
import logging
import re
import shutil
import threading
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Protocol

from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.document import (
    DocType,
    DocumentStatus,
    NivelEgreso,
    UbvDocument,
    UbvDocumentChunk,
)
from app.schemas.document import (
    BatchDetailStatus,
    BatchProcessDetail,
    BatchProcessResponse,
    DocumentListResponse,
    DocumentOut,
)
from app.services.openai_client import OpenAIClient

logger = logging.getLogger("document_service")

SUPPORTED_EXTENSIONS = {".pdf", ".md", ".txt"}


class EmbeddingsClient(Protocol):
    async def generate_embeddings_batch(self, texts: list[str]) -> list[list[float]]:
        ...


# Module-level singleton lock serializing whole batches (same pattern as
# the rate limiter in app/utils/rate_limit.py). Route handlers build a
# fresh service per request, so the lock cannot live on the instance.
_BATCH_LOCK = threading.Lock()


class BatchInProgressError(Exception):
    """Raised when a batch is already running in this process (HTTP 409)."""


class RawDirUnavailableError(Exception):
    """Raised when the raw documents directory is missing/unreadable (HTTP 503)."""


# ---------------------------------------------------------------------------
# Pure helpers (independently unit-testable)
# ---------------------------------------------------------------------------

def compute_content_hash(path: Path) -> str:
    """SHA-256 hex digest of a file, read streaming in 1 MiB blocks."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def normalize_text(text: str) -> str:
    """Lowercase + strip accents, for keyword metadata inference."""
    decomposed = unicodedata.normalize("NFKD", text)
    without_accents = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return without_accents.lower()


def _classify_doc_type(normalized: str) -> DocType | None:
    """Keyword precedence from research Decision 10 (first match wins)."""
    if "reglamento" in normalized or "reforma" in normalized:
        return DocType.REGLAMENTO
    if "rubrica" in normalized or ("formato" in normalized and "evaluacion" in normalized):
        return DocType.RUBRICA
    if "guia" in normalized and "pfg" in normalized:
        return DocType.GUIA_PFG
    if "tesis" in normalized or "anteproyecto" in normalized or re.search(r"(?<![a-z])teg(?![a-z])", normalized):
        return DocType.TESIS_REFERENCIA
    if "tramite" in normalized or "arancel" in normalized or "administrativo" in normalized:
        return DocType.TRAMITE
    return None


def _classify_nivel(normalized: str) -> NivelEgreso | None:
    # Lookarounds instead of \b: filenames glue words with "_" or camelCase
    # ("rubrica_tsu", "FormatoEvaluacionTEGLic2011"), where \b never fires.
    has_tsu = re.search(r"(?<![a-z])tsu(?![a-z])", normalized) is not None
    has_lic = (
        "licenciado" in normalized
        or "licenciatura" in normalized
        or re.search(r"lic\d", normalized) is not None
    )
    if has_tsu and has_lic:
        return NivelEgreso.AMBOS
    if has_tsu:
        return NivelEgreso.TSU
    if has_lic:
        return NivelEgreso.LICENCIADO
    return None


def infer_metadata(filename: str, text_preview: str) -> tuple[DocType, NivelEgreso, bool]:
    """Infer (doc_type, nivel_egreso, vigente) automatically (Q1 = option A).

    Filename keywords take precedence; the (preview of the) content is
    only consulted when the filename is inconclusive. Defaults:
    ``tramite`` (generic, least authoritative), ``General``, ``vigente``
    true unless explicit derogation markers appear in the content.
    """
    name_norm = normalize_text(filename)
    content_norm = normalize_text(text_preview[:3000])

    doc_type = _classify_doc_type(name_norm) or _classify_doc_type(content_norm) or DocType.TRAMITE
    nivel = _classify_nivel(name_norm) or _classify_nivel(content_norm) or NivelEgreso.GENERAL
    vigente = not any(
        marker in content_norm
        for marker in ("derogado", "sin vigencia", "obsoleto", "reemplazado por")
    )
    return doc_type, nivel, vigente


def decode_document_text(data: bytes) -> str:
    """Decode .md/.txt bytes: UTF-8 strict, Latin-1 fallback (legacy UBV docs)."""
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def extract_pages(path: Path) -> list[tuple[int, str]]:
    """Extract 1-based (page, text) pairs from a supported document file."""
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        import pymupdf

        pages: list[tuple[int, str]] = []
        with pymupdf.open(path) as document:
            for page_number, page in enumerate(document, start=1):
                pages.append((page_number, page.get_text()))
        return pages
    return [(1, decode_document_text(Path(path).read_bytes()))]


class _WordFallbackEncoder:
    """Minimal whitespace tokenizer used only if tiktoken is unavailable."""

    def __init__(self) -> None:
        self._token_to_id: dict[str, int] = {}
        self._id_to_token: dict[int, str] = {}

    def encode(self, text: str) -> list[int]:
        ids = []
        for token in re.findall(r"\S+\s*", text):
            if token not in self._token_to_id:
                new_id = len(self._token_to_id) + 1
                self._token_to_id[token] = new_id
                self._id_to_token[new_id] = token
            ids.append(self._token_to_id[token])
        return ids

    def decode(self, token_ids: list[int]) -> str:
        return "".join(self._id_to_token[token_id] for token_id in token_ids)


def get_encoder():
    """tiktoken ``cl100k_base`` encoder (the embedding model's tokenizer)."""
    try:
        import tiktoken

        return tiktoken.get_encoding("cl100k_base")
    except Exception:  # pragma: no cover - offline/dependency fallback
        return _WordFallbackEncoder()


_ARTICLE_RE = re.compile(r"^\s*(art[ií]culo\s+(\d+))", re.IGNORECASE)
_CHAPTER_RE = re.compile(r"^\s*((?:cap[ií]tulo|t[ií]tulo)\b[^\n]{0,80})", re.IGNORECASE)
_MD_HEADING_RE = re.compile(r"^\s*(#{1,6})\s+(.+)$")


@dataclass
class _Segment:
    page: int
    lines: list[str] = field(default_factory=list)
    section: str | None = None
    articulo: str | None = None
    starts_boundary: bool = False

    @property
    def text(self) -> str:
        return "\n".join(self.lines).strip()


def split_into_segments(pages: list[tuple[int, str]]) -> list[_Segment]:
    """Split extracted pages into segments at article/chapter/heading starts."""
    segments: list[_Segment] = []
    current_section: str | None = None
    current: _Segment | None = None

    def flush() -> None:
        nonlocal current
        if current is not None and current.text:
            segments.append(current)
        current = None

    for page_number, page_text in pages:
        for line in page_text.splitlines():
            articulo: str | None = None
            new_section: str | None = None
            is_boundary = False

            article_match = _ARTICLE_RE.match(line)
            chapter_match = _CHAPTER_RE.match(line)
            md_match = _MD_HEADING_RE.match(line)
            if article_match:
                is_boundary = True
                articulo = f"Artículo {article_match.group(2)}"
            elif chapter_match:
                is_boundary = True
                new_section = chapter_match.group(1).strip()
            elif md_match:
                is_boundary = True
                new_section = md_match.group(2).strip()

            if is_boundary:
                # A short preamble with no article yet (document title,
                # chapter heading) is carried into the boundary segment
                # instead of becoming a heading-only chunk of its own.
                prefix_lines: list[str] = []
                if (
                    current is not None
                    and current.articulo is None
                    and len(current.lines) <= 2
                    and len(current.text.split()) <= 12
                ):
                    prefix_lines = list(current.lines)
                    current = None
                else:
                    flush()
                if new_section is not None:
                    current_section = new_section
                current = _Segment(
                    page=page_number,
                    lines=prefix_lines + [line],
                    section=current_section,
                    articulo=articulo,
                    starts_boundary=True,
                )
            else:
                if current is None:
                    current = _Segment(page=page_number, section=current_section)
                current.lines.append(line)
    flush()
    return segments


def _split_segment_by_tokens(segment: _Segment, encoder, size: int, overlap: int) -> list[tuple[str, _Segment]]:
    """Split an oversized segment into <=size-token windows with overlap."""
    tokens = encoder.encode(segment.text)
    windows: list[tuple[str, _Segment]] = []
    start = 0
    while start < len(tokens):
        end = min(start + size, len(tokens))
        window_text = encoder.decode(tokens[start:end])
        if end < len(tokens):
            # Prefer cutting at the last paragraph/sentence boundary in the
            # second half of the window instead of mid-sentence.
            half = len(window_text) // 2
            cut = window_text.rfind("\n\n", half)
            sep_len = 2
            if cut == -1:
                cut = window_text.rfind(". ", half)
                sep_len = 1
            if cut > half:
                cut_tokens = len(encoder.encode(window_text[:cut + sep_len]))
                if overlap < cut_tokens < size:
                    end = start + cut_tokens
                    window_text = encoder.decode(tokens[start:end])
        # Re-encoding a decoded slice can drift (BPE merges across the
        # slice boundary); trim until the emitted text really fits.
        while end > start + 1 and len(encoder.encode(window_text.strip())) > size:
            end -= 1
            window_text = encoder.decode(tokens[start:end])
        stripped = window_text.strip()
        if stripped:
            windows.append((stripped, segment))
        if end >= len(tokens):
            break
        start = max(end - overlap, start + 1)
    return windows


def build_chunks(
    pages: list[tuple[int, str]],
    filename: str,
    vigente: bool,
    nivel_egreso: NivelEgreso,
    encoder=None,
) -> list[dict]:
    """Build ordered chunk dicts (content + metadata_json) from extracted pages.

    Segments merge up to CHUNK_SIZE_TOKENS but never across a new
    article/chapter/heading boundary; oversized segments are windowed
    with CHUNK_OVERLAP_TOKENS overlap (research Decision 2).
    """
    encoder = encoder or get_encoder()
    size = settings.CHUNK_SIZE_TOKENS
    overlap = settings.CHUNK_OVERLAP_TOKENS
    segments = [s for s in split_into_segments(pages) if s.text]

    raw_chunks: list[tuple[str, _Segment]] = []
    buffer: list[_Segment] = []
    buffer_tokens = 0

    def flush_buffer() -> None:
        nonlocal buffer, buffer_tokens
        if not buffer:
            return
        text = "\n\n".join(s.text for s in buffer)
        raw_chunks.append((text, buffer[0]))
        buffer = []
        buffer_tokens = 0

    for segment in segments:
        seg_tokens = len(encoder.encode(segment.text))
        if segment.starts_boundary and buffer:
            flush_buffer()
        if buffer and buffer_tokens + seg_tokens > size:
            flush_buffer()
        if seg_tokens > size and not buffer:
            raw_chunks.extend(_split_segment_by_tokens(segment, encoder, size, overlap))
            continue
        buffer.append(segment)
        buffer_tokens += seg_tokens
    flush_buffer()

    chunks: list[dict] = []
    for index, (text, segment) in enumerate(raw_chunks):
        chunks.append(
            {
                "chunk_index": index,
                "content": text,
                "metadata_json": {
                    "page": segment.page,
                    "section": segment.section,
                    "articulo": segment.articulo,
                    "filename": filename,
                    "vigente": vigente,
                    "nivel_egreso": nivel_egreso.value,
                },
            }
        )
    return chunks


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------

class DocumentIngestionService:
    """Business logic for UBV document ingestion and corpus management.

    Route handlers delegate here (Constitution I). The DB session is
    managed internally like in UserService.
    """

    def __init__(
        self,
        db: Session | None = None,
        openai_client: EmbeddingsClient | None = None,
        project_id: int | None = None,
    ):
        self._owns_db = db is None
        self.db: Session = db if db is not None else SessionLocal()
        self._openai_client = openai_client
        self.project_id = project_id

    def __del__(self):
        if self._owns_db and hasattr(self, "db"):
            self.db.close()

    @property
    def openai_client(self):
        if self._openai_client is None:
            self._openai_client = OpenAIClient()
        return self._openai_client

    # -- batch processing -------------------------------------------------

    async def process_batch(self) -> BatchProcessResponse:
        """Process every file in the raw dir; 409 if a batch is running."""
        if not _BATCH_LOCK.acquire(blocking=False):
            raise BatchInProgressError("Ya hay un procesamiento de documentos en curso")
        try:
            return await self._process_batch_locked()
        finally:
            _BATCH_LOCK.release()

    async def _process_batch_locked(self) -> BatchProcessResponse:
        raw_dir = Path(settings.UBV_DOCS_RAW_DIR)
        if not raw_dir.is_dir():
            raise RawDirUnavailableError(f"Raw documents directory unavailable: {raw_dir}")

        files = sorted((p for p in raw_dir.iterdir() if p.is_file()), key=lambda p: p.name)
        details = [await self._process_one(path) for path in files]

        return BatchProcessResponse(
            total_found=len(details),
            processed=sum(1 for d in details if d.status == BatchDetailStatus.PROCESSED),
            skipped_duplicate=sum(1 for d in details if d.status == BatchDetailStatus.SKIPPED_DUPLICATE),
            failed=sum(1 for d in details if d.status == BatchDetailStatus.FAILED),
            details=details,
        )

    async def _process_one(self, path: Path) -> BatchProcessDetail:
        """Process one file with full isolation; never raises."""
        processed_dir = Path(settings.UBV_DOCS_PROCESSED_DIR)
        doc_type, nivel, vigente = infer_metadata(path.name, "")
        content_hash: str | None = None
        registered_name = path.name

        try:
            if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                error = f"Tipo de archivo no soportado: {path.suffix.lower() or '(sin extensión)'}"
                logger.info("document skipped unsupported", extra={"doc_name": path.name, "outcome": "failed"})
                return BatchProcessDetail(
                    filename=path.name,
                    status=BatchDetailStatus.FAILED,
                    chunks_created=0,
                    moved_to=None,
                    error=error,
                )

            content_hash = compute_content_hash(path)

            # Dedup short-circuit BEFORE extraction/embeddings (Decision 4).
            existing = (
                self.db.query(UbvDocument)
                .filter(
                    UbvDocument.content_hash == content_hash,
                    UbvDocument.status == DocumentStatus.PROCESSED,
                )
                .first()
            )
            if existing is not None:
                moved_to = self._move_to_processed(path, path.name, processed_dir)
                logger.info("document duplicate", extra={"doc_name": path.name, "outcome": "skipped_duplicate"})
                return BatchProcessDetail(
                    filename=path.name,
                    status=BatchDetailStatus.SKIPPED_DUPLICATE,
                    chunks_created=0,
                    moved_to=str(moved_to),
                    error=None,
                )

            registered_name = self._unique_registered_name(path.name)

            pages = extract_pages(path)
            full_text = "\n".join(text for _, text in pages)
            if not full_text.strip():
                raise ValueError("No se pudo extraer texto del documento (archivo vacío o sin texto extraíble)")

            doc_type, nivel, vigente = infer_metadata(path.name, full_text)
            chunks = build_chunks(pages, registered_name, vigente, nivel)
            if not chunks:
                raise ValueError("No se generó ningún fragmento del documento")

            embeddings = await self.openai_client.generate_embeddings_batch(
                [chunk["content"] for chunk in chunks]
            )
            if len(embeddings) != len(chunks) or any(
                len(vector) != settings.EMBEDDING_DIMENSIONS for vector in embeddings
            ):
                raise RuntimeError("El proveedor de embeddings devolvió vectores con dimensión inesperada")

            document = UbvDocument(
                filename=registered_name,
                content_hash=content_hash,
                doc_type=doc_type.value,
                nivel_egreso=nivel.value,
                vigente=vigente,
                total_chunks=len(chunks),
                status=DocumentStatus.PROCESSED.value,
                error_message=None,
                project_id=self.project_id,
            )
            self.db.add(document)
            self.db.flush()
            for chunk, embedding in zip(chunks, embeddings):
                self.db.add(
                    UbvDocumentChunk(
                        document_id=document.id,
                        chunk_index=chunk["chunk_index"],
                        content=chunk["content"],
                        metadata_json=chunk["metadata_json"],
                        embedding=embedding,
                    )
                )
            self.db.commit()

            try:
                moved_to = self._move_to_processed(path, registered_name, processed_dir)
            except Exception as move_exc:
                # Compensating transaction: a processed document must
                # never be reported without its real final location.
                self.db.rollback()
                persisted = self.db.query(UbvDocument).filter(UbvDocument.id == document.id).first()
                if persisted is not None:
                    self.db.delete(persisted)
                    self.db.commit()
                raise RuntimeError(f"Documento persistido pero no se pudo mover el archivo: {move_exc}") from move_exc

            logger.info(
                "document processed",
                extra={"doc_name": path.name, "outcome": "processed", "chunks_created": len(chunks)},
            )
            return BatchProcessDetail(
                filename=path.name,
                status=BatchDetailStatus.PROCESSED,
                chunks_created=len(chunks),
                moved_to=str(moved_to),
                error=None,
            )
        except Exception as exc:
            self.db.rollback()
            error_message = (str(exc).strip() or exc.__class__.__name__)[:500]
            logger.warning(
                "document failed",
                extra={"doc_name": path.name, "outcome": "failed", "error_category": exc.__class__.__name__},
            )
            if path.suffix.lower() in SUPPORTED_EXTENSIONS:
                self._persist_failed_row(
                    registered_name, content_hash, doc_type, nivel, vigente, error_message
                )
            return BatchProcessDetail(
                filename=path.name,
                status=BatchDetailStatus.FAILED,
                chunks_created=0,
                moved_to=None,
                error=error_message,
            )

    # -- persistence helpers ----------------------------------------------

    def _persist_failed_row(self, filename, content_hash, doc_type, nivel, vigente, error_message) -> None:
        """Best-effort failed-attempt audit row in its own transaction."""
        try:
            self.db.add(
                UbvDocument(
                    filename=filename,
                    content_hash=content_hash or hashlib.sha256(filename.encode()).hexdigest(),
                    doc_type=doc_type.value,
                    nivel_egreso=nivel.value,
                    vigente=vigente,
                    total_chunks=0,
                    status=DocumentStatus.FAILED.value,
                    error_message=error_message,
                    project_id=self.project_id,
                )
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            logger.warning("failed-row persist failed", extra={"doc_name": filename})

    def _unique_registered_name(self, original_name: str) -> str:
        """Registered name unique among processed rows (Q2=C suffix rule)."""
        existing_names = {
            row.filename
            for row in self.db.query(UbvDocument.filename)
            .filter(UbvDocument.status == DocumentStatus.PROCESSED)
            .all()
        }
        if original_name not in existing_names:
            return original_name
        path = Path(original_name)
        counter = 0
        while True:
            stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
            suffix = f"_{stamp}" if counter == 0 else f"_{stamp}_{counter}"
            candidate = f"{path.stem}{suffix}{path.suffix}"
            if candidate not in existing_names:
                return candidate
            counter += 1

    @staticmethod
    def _move_to_processed(source: Path, dest_name: str, processed_dir: Path) -> Path:
        """Move a file into the processed dir, suffixing on name collision."""
        processed_dir.mkdir(parents=True, exist_ok=True)
        destination = processed_dir / dest_name
        if destination.exists():
            path = Path(dest_name)
            stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
            destination = processed_dir / f"{path.stem}_{stamp}{path.suffix}"
            counter = 0
            while destination.exists():
                counter += 1
                destination = processed_dir / f"{path.stem}_{stamp}_{counter}{path.suffix}"
        shutil.move(str(source), str(destination))
        return destination

    # -- corpus management (US5) -------------------------------------------

    def list_documents(self, limit: int = 20, offset: int = 0) -> DocumentListResponse:
        """Paginated document listing, most recently processed first."""
        total = self.db.query(UbvDocument).count()
        rows = (
            self.db.query(UbvDocument)
            .order_by(UbvDocument.processed_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        return DocumentListResponse(
            records=[DocumentOut.model_validate(row) for row in rows],
            total=total,
            page=(offset // limit) + 1 if limit else 1,
            pages=(total + limit - 1) // limit if total > 0 and limit else 1,
        )

    def delete_document(self, document_id) -> bool:
        """Delete a document; chunks follow via ON DELETE CASCADE."""
        document = self.db.query(UbvDocument).filter(UbvDocument.id == document_id).first()
        if document is None:
            return False
        self.db.delete(document)
        self.db.commit()
        return True
