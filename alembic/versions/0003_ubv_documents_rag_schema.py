"""UBV documents RAG schema: ubv_documents + ubv_document_chunks with pgvector.

Revision ID: 0003_ubv_documents_rag_schema
Revises: 0002_semantic_cache_chat_schema
Create Date: 2026-12-11

Additive only: creates the two new tables and their enum types.
Does not touch `chat_records` and does not create/drop the `vector`
extension (owned by migration 0002).
"""
from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, ENUM as PG_ENUM, JSONB as PG_JSONB

# revision identifiers, used by Alembic.
revision = '0003_ubv_documents_rag_schema'
down_revision = '0002_semantic_cache_chat_schema'
branch_labels = None
depends_on = None


def upgrade():
    doc_type_enum = PG_ENUM(
        'reglamento', 'rubrica', 'tramite', 'guia_pfg', 'tesis_referencia',
        name='ubv_document_doc_type',
    )
    nivel_egreso_enum = PG_ENUM(
        'TSU', 'Licenciado', 'Ambos', 'General',
        name='ubv_document_nivel_egreso',
    )
    status_enum = PG_ENUM(
        'processed', 'failed',
        name='ubv_document_status',
    )
    # Enum types are created implicitly by create_table (same pattern
    # as migration 0002); do not pre-create them or PG errors on the
    # duplicate CREATE TYPE.
    op.create_table(
        'ubv_documents',
        sa.Column('id', PG_UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('filename', sa.String(512), nullable=False),
        sa.Column('content_hash', sa.String(64), nullable=False),
        sa.Column('doc_type', doc_type_enum, nullable=False, server_default='tramite'),
        sa.Column('nivel_egreso', nivel_egreso_enum, nullable=False, server_default='General'),
        sa.Column('vigente', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('total_chunks', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('status', status_enum, nullable=False, server_default='processed'),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('processed_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index('idx_ubv_documents_filename', 'ubv_documents', ['filename'])
    op.create_index('idx_ubv_documents_content_hash', 'ubv_documents', ['content_hash'])
    op.create_index('idx_ubv_documents_status_processed_at', 'ubv_documents', ['status', sa.text('processed_at DESC')])
    # Partial uniques: uniqueness is enforced among processed rows only,
    # so failed attempts never block a retry and a same-name different-
    # content document can coexist under a suffixed registered name.
    op.execute(
        "CREATE UNIQUE INDEX uq_ubv_documents_processed_content_hash "
        "ON ubv_documents (content_hash) WHERE status = 'processed'"
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_ubv_documents_processed_filename "
        "ON ubv_documents (filename) WHERE status = 'processed'"
    )

    op.create_table(
        'ubv_document_chunks',
        sa.Column('id', PG_UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column(
            'document_id',
            PG_UUID(as_uuid=True),
            sa.ForeignKey('ubv_documents.id', ondelete='CASCADE'),
            nullable=False,
        ),
        sa.Column('chunk_index', sa.Integer(), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('metadata_json', PG_JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column('embedding', Vector(1536), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
        sa.UniqueConstraint('document_id', 'chunk_index', name='uq_ubv_document_chunks_document_index'),
    )
    op.create_index('idx_ubv_document_chunks_document_id', 'ubv_document_chunks', ['document_id'])
    op.execute(
        "CREATE INDEX idx_ubv_document_chunks_embedding_hnsw "
        "ON ubv_document_chunks USING hnsw (embedding vector_cosine_ops)"
    )
    op.execute(
        "CREATE INDEX idx_ubv_document_chunks_metadata_gin "
        "ON ubv_document_chunks USING gin (metadata_json jsonb_path_ops)"
    )


def downgrade():
    # Drop indices
    op.drop_index('idx_ubv_document_chunks_metadata_gin', table_name='ubv_document_chunks')
    op.drop_index('idx_ubv_document_chunks_embedding_hnsw', table_name='ubv_document_chunks')
    op.drop_index('idx_ubv_document_chunks_document_id', table_name='ubv_document_chunks')

    # Drop ubv_document_chunks table
    op.drop_table('ubv_document_chunks')

    # Drop partial unique indices on ubv_documents
    op.execute("DROP INDEX IF EXISTS uq_ubv_documents_processed_content_hash")
    op.execute("DROP INDEX IF EXISTS uq_ubv_documents_processed_filename")

    # Drop other indices on ubv_documents
    op.drop_index('idx_ubv_documents_status_processed_at', table_name='ubv_documents')
    op.drop_index('idx_ubv_documents_content_hash', table_name='ubv_documents')
    op.drop_index('idx_ubv_documents_filename', table_name='ubv_documents')

    # Drop ubv_documents table
    op.drop_table('ubv_documents')

    # Drop enum types
    op.execute("DROP TYPE IF EXISTS ubv_document_status")
    op.execute("DROP TYPE IF EXISTS ubv_document_nivel_egreso")
    op.execute("DROP TYPE IF EXISTS ubv_document_doc_type")