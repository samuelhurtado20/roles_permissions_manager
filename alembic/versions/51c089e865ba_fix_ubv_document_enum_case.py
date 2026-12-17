"""fix_ubv_document_enum_case

Revision ID: 51c089e865ba
Revises: 0003_ubv_documents_rag_schema
Create Date: 2026-12-16 19:47:05.442905

Fix case mismatch in all UBV document enum values.
Ensures all enum values and column data are lowercase to match Python enum values.

The errors "invalid input value for enum ubv_document_status: 'PROCESSED'",
"invalid input value for enum ubv_document_doc_type: 'TRAMITE'",
"invalid input value for enum ubv_document_nivel_egreso: 'GENERAL'"
indicate the database contains uppercase enum values. This migration normalizes
all data to lowercase and recreates enum types with lowercase values.
"""
from alembic import op

# revision identifiers, used by Alembic.
revision = '51c089e865ba'
down_revision = '0003_ubv_documents_rag_schema'
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()

    # ========================================================================
    # PHASE 1: Normalize existing data - cast column to text for comparison
    # ========================================================================

    # Fix ubv_document_status: 'PROCESSED' -> 'processed', 'FAILED' -> 'failed'
    conn.execute(
        "UPDATE ubv_documents SET status = 'processed' WHERE status::text = 'PROCESSED'"
    )
    conn.execute(
        "UPDATE ubv_documents SET status = 'failed' WHERE status::text = 'FAILED'"
    )

    # Fix ubv_document_doc_type: 'TRAMITE' -> 'tramite', etc.
    conn.execute(
        "UPDATE ubv_documents SET doc_type = 'tramite' WHERE doc_type::text = 'TRAMITE'"
    )
    conn.execute(
        "UPDATE ubv_documents SET doc_type = 'rubrica' WHERE doc_type::text = 'RUBRICA'"
    )
    conn.execute(
        "UPDATE ubv_documents SET doc_type = 'reglamento' WHERE doc_type::text = 'REGLAMENTO'"
    )
    conn.execute(
        "UPDATE ubv_documents SET doc_type = 'guia_pfg' WHERE doc_type::text = 'GUIA_PFG'"
    )
    conn.execute(
        "UPDATE ubv_documents SET doc_type = 'tesis_referencia' WHERE doc_type::text = 'TESIS_REFERENCIA'"
    )

    # Fix ubv_document_nivel_egreso: 'TSU' -> 'TSU', 'LICENCIADO' -> 'Licenciado', etc.
    conn.execute(
        "UPDATE ubv_documents SET nivel_egreso = 'TSU' WHERE nivel_egreso::text = 'TSU'"
    )
    conn.execute(
        "UPDATE ubv_documents SET nivel_egreso = 'Licenciado' WHERE nivel_egreso::text = 'LICENCIADO'"
    )
    conn.execute(
        "UPDATE ubv_documents SET nivel_egreso = 'Ambos' WHERE nivel_egreso::text = 'AMBOS'"
    )
    conn.execute(
        "UPDATE ubv_documents SET nivel_egreso = 'General' WHERE nivel_egreso::text = 'GENERAL'"
    )

    # ========================================================================
    # PHASE 2: Recreate enum types with correct (lowercase/mixed) values
    # ========================================================================

    # Helper function to recreate enum type
    def recreate_enum(type_name: str, new_values: list[str]):
        """Drop old enum and create new one with correct values."""
        # Step 1: Create new enum with correct values
        values_str = ", ".join(f"'{v}'" for v in new_values)
        conn.execute(f"CREATE TYPE {type_name}_new AS ENUM ({values_str})")

        # Step 2: Find columns using this enum
        result = conn.execute(
            f"SELECT table_name, column_name FROM information_schema.columns "
            f"WHERE udt_name = '{type_name}'"
        ).fetchall()

        # Step 3: Alter each column to use new enum via text cast
        for table, column in result:
            conn.execute(
                f"ALTER TABLE {table} ALTER COLUMN {column} TYPE {type_name}_new "
                f"USING {column}::text::{type_name}_new"
            )

        # Step 4: Drop old enum and rename new one
        conn.execute(f"DROP TYPE {type_name}")
        conn.execute(f"ALTER TYPE {type_name}_new RENAME TO {type_name}")

    # Recreate ubv_document_status with lowercase values
    recreate_enum('ubv_document_status', ['processed', 'failed'])

    # Recreate ubv_document_doc_type with correct values
    recreate_enum('ubv_document_doc_type', [
        'tramite', 'rubrica', 'reglamento', 'guia_pfg', 'tesis_referencia'
    ])

    # Recreate ubv_document_nivel_egreso with correct case
    recreate_enum('ubv_document_nivel_egreso', [
        'TSU', 'Licenciado', 'Ambos', 'General'
    ])


def downgrade():
    # Cannot safely revert enum type changes without data loss
    # This migration is one-way for safety
    pass