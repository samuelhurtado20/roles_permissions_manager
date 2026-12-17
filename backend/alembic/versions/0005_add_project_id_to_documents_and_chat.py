"""Add project_id to ubv_documents and chat_records tables

Revision ID: 0005_ubv_project
Revises: 0004_add_project_infrastructure
Create Date: 2026-12-17

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0005_ubv_project'
down_revision = '0004_add_project_infrastructure'
branch_labels = None
depends_on = None


def upgrade():
    # Add project_id to ubv_documents table
    op.add_column('ubv_documents', sa.Column('project_id', sa.Integer(), sa.ForeignKey('projects.id'), nullable=True, index=True))

    # Add project_id to chat_records table
    op.add_column('chat_records', sa.Column('project_id', sa.Integer(), sa.ForeignKey('projects.id'), nullable=True, index=True))


def downgrade():
    # Drop project_id from chat_records table
    op.drop_column('chat_records', 'project_id')

    # Drop project_id from ubv_documents table
    op.drop_column('ubv_documents', 'project_id')
