"""Hybrid retrieval and context formatting for project documents."""

from collections import defaultdict
from xml.sax.saxutils import escape

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.document import DocumentStatus, UbvDocument, UbvDocumentChunk

_CANDIDATE_LIMIT = 20
_RERANK_LIMIT = 12
_CONTEXT_LIMIT = 5
_MAX_CHUNK_CHARS = 3000
_RRF_K = 60


def retrieve_candidates(
    db: Session, question: str, embedding: list[float], project_id: int
) -> list[tuple[UbvDocumentChunk, UbvDocument]]:
    """Combine independent semantic and Spanish full-text rankings using RRF."""
    base = (
        db.query(UbvDocumentChunk, UbvDocument)
        .join(UbvDocument, UbvDocumentChunk.document_id == UbvDocument.id)
        .filter(
            UbvDocument.project_id == project_id,
            UbvDocument.status == DocumentStatus.PROCESSED,
        )
    )
    semantic = (
        base.order_by(UbvDocumentChunk.embedding.cosine_distance(embedding))
        .limit(_CANDIDATE_LIMIT)
        .all()
    )
    text_vector = func.to_tsvector("spanish", UbvDocumentChunk.content)
    text_query = func.websearch_to_tsquery("spanish", question)
    lexical = (
        base.filter(text_vector.op("@@")(text_query))
        .order_by(func.ts_rank_cd(text_vector, text_query).desc())
        .limit(_CANDIDATE_LIMIT)
        .all()
    )
    scores: dict[str, float] = defaultdict(float)
    candidates: dict[str, tuple[UbvDocumentChunk, UbvDocument]] = {}
    for ranking in (semantic, lexical):
        for rank, (chunk, document) in enumerate(ranking, start=1):
            key = str(chunk.id)
            candidates[key] = (chunk, document)
            scores[key] += 1.0 / (_RRF_K + rank)
    keys = sorted(candidates, key=lambda key: (-scores[key], key))
    return [candidates[key] for key in keys[:_RERANK_LIMIT]]


def format_context(
    candidates: list[tuple[UbvDocumentChunk, UbvDocument]],
    ranked_indices: list[int],
) -> str:
    """Include source metadata alongside the highest-ranked excerpts."""
    parts = []
    for index in ranked_indices[:_CONTEXT_LIMIT]:
        chunk, document = candidates[index]
        metadata = chunk.metadata_json or {}
        filename = escape(str(document.filename), {'"': "&quot;"})
        page = escape(str(metadata.get("page") or "desconocida"), {'"': "&quot;"})
        article = escape(str(metadata.get("articulo") or "no indicado"), {'"': "&quot;"})
        vigente = "true" if document.vigente else "false"
        content = escape(chunk.content[:_MAX_CHUNK_CHARS])
        parts.append(
            f'<fragmento documento="{filename}" pagina="{page}" '
            f'articulo="{article}" vigente="{vigente}">\n{content}\n</fragmento>'
        )
    return "\n\n".join(parts)
