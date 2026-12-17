"""Add project_id to ubv_documents and chat_records tables

Revision ID: 0005_ubv_project
Revises: 0004_add_project_infrastructure
Create Date: 2026-12-17

"""
# revision identifiers, used by Alembic.
revision = '0005_ubv_project'
down_revision = '0004_add_project_infrastructure'
branch_labels = None
depends_on = None


def upgrade():
    # These columns were already added by revision 0004.
    pass


def downgrade():
    pass
