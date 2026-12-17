"""fix_ubv_document_status_enum_case

Revision ID: 51c089e865ba
Revises: 0003_ubv_documents_rag_schema
Create Date: 2026-12-16 19:47:05.442905

Fix case mismatch in ubv_document_status enum values.
Ensures all enum values and column data are lowercase ('processed', 'failed')
to match Python DocumentStatus enum values.

The error "invalid input value for enum ubv_document_status: 'PROCESSED'"
indicates the database may contain uppercase enum values or the query is
using uppercase. This migration normalizes everything to lowercase.
"""
from alembic import op

# revision identifiers, used by Alembic.
revision = '51c089e865ba'
down_revision = '0003_ubv_documents_rag_schema'
branch_labels = None
depends_on = None


def upgrade():
    # First, update any existing uppercase values to lowercase
    op.execute(
        "UPDATE ubv_documents SET status = 'processed' WHERE status = 'PROCESSED'"
    )
    op.execute(
        "UPDATE ubv_documents SET status = 'failed' WHERE status = 'FAILED'"
    )

    # If the enum type itself has uppercase values, we need to recreate it
    # Check if enum has uppercase values and fix by recreating
    # This is safe because we already normalized data to lowercase above
    conn = op.get_bind()
    result = conn.execute(
        "SELECT enumlabel FROM pg_enum WHERE enumtypid = (SELECT oid FROM pg_type WHERE typname = 'ubv_document_status')"
    ).fetchall()
    enum_values = [row[0] for row in result]

    if any(v != v.lower() for v in enum_values):
        # Enum has uppercase values - recreate with lowercase
        # Step 1: Create new enum with lowercase values
        conn.execute("CREATE TYPE ubv_document_status_new AS ENUM ('processed', 'failed')")

        # Step 2: Alter column to use new enum (text -> new enum)
        conn.execute("ALTER TABLE ubv_documents ALTER COLUMN status TYPE ubv_document_status_new USING status::text::ubv_document_status_new")

        # Step 3: Drop old enum and rename new one
        conn.execute("DROP TYPE ubv_document_status")
        conn.execute("ALTER TYPE ubv_document_status_new RENAME TO ubv_document_status")


def downgrade():
    # Cannot safely revert enum type changes without data loss
    # This migration is one-way for safety
    pass