"""Add project infrastructure: projects table + project_id on roles and permissions

Revision ID: 0004_add_project_infrastructure
Revises: 0003_ubv_documents_rag_schema
Create Date: 2026-12-16

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0004_add_project_infrastructure'
down_revision = '0003_ubv_documents_rag_schema'
branch_labels = None
depends_on = None


def upgrade():
    # Create projects table
    op.create_table(
        'projects',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('name', name='uq_projects_name'),
    )
    op.create_index('ix_projects_name', 'projects', ['name'], unique=True)

    # Add project_id to roles table
    op.add_column('roles', sa.Column('project_id', sa.Integer(), sa.ForeignKey('projects.id'), nullable=True, index=True))

    # Add project_id to permissions table
    op.add_column('permissions', sa.Column('project_id', sa.Integer(), sa.ForeignKey('projects.id'), nullable=True, index=True))

    # Add project_id to ubv_documents table
    op.add_column('ubv_documents', sa.Column('project_id', sa.Integer(), sa.ForeignKey('projects.id'), nullable=True, index=True))

    # Add project_id to chat_records table
    op.add_column('chat_records', sa.Column('project_id', sa.Integer(), sa.ForeignKey('projects.id'), nullable=True, index=True))

    # Note: users table already has project_id from initial migration (0001)


def downgrade():
    # Drop project_id from chat_records table
    op.drop_column('chat_records', 'project_id')

    # Drop project_id from ubv_documents table
    op.drop_column('ubv_documents', 'project_id')

    # Drop project_id from permissions table
    op.drop_column('permissions', 'project_id')

    # Drop project_id from roles table
    op.drop_column('roles', 'project_id')

    # Drop projects table
    op.drop_index('ix_projects_name', table_name='projects')
    op.drop_table('projects')
