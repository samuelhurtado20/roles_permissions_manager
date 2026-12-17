"""Tests for ranking and formatting retrieved documents."""

from unittest.mock import Mock
from uuid import uuid4

from app.services.retrieval import format_context, retrieve_candidates


def _candidate(content, name="documento.pdf", page=2):
    chunk = Mock(id=uuid4(), content=content, metadata_json={"page": page, "articulo": "Artículo 3"})
    document = Mock(filename=name, vigente=True)
    return chunk, document


def test_hybrid_fusion_combines_rankings_and_removes_duplicates():
    semantic_only = _candidate("semántica")
    both = _candidate("ambas")
    lexical_only = _candidate("léxica")
    db = Mock()
    base = db.query.return_value.join.return_value.filter.return_value
    base.order_by.return_value.limit.return_value.all.return_value = [semantic_only, both]
    base.filter.return_value.order_by.return_value.limit.return_value.all.return_value = [lexical_only, both]

    results = retrieve_candidates(db, "consulta", [1.0, 0.0], 7)

    assert results[0] == both
    assert set(chunk.id for chunk, _ in results) == {
        semantic_only[0].id, both[0].id, lexical_only[0].id
    }


def test_context_preserves_sources_order_and_escapes_markup():
    candidates = [
        _candidate("Texto <no confiable>", 'archivo".pdf'),
        _candidate("Segundo", "otro.pdf", 4),
    ]

    context = format_context(candidates, [1, 0])

    assert context.index("Segundo") < context.index("Texto")
    assert 'documento="archivo&quot;.pdf"' in context
    assert 'pagina="2"' in context
    assert 'articulo="Artículo 3"' in context
    assert 'vigente="true"' in context
    assert "&lt;no confiable&gt;" in context
