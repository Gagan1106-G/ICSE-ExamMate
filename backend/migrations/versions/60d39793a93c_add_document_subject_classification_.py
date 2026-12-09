"""add document subject classification metadata
Revision ID: 60d39793a93c
Revises: c81f2e7a91d4
Create Date: 2026-12-08 13:55:10.806061
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
# revision identifiers, used by Alembic.
revision: str = '60d39793a93c'
down_revision: Union[str, Sequence[str], None] = 'c81f2e7a91d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None
def upgrade() -> None:
    """Add document subject classification metadata."""
    op.add_column(
        'documents',
        sa.Column(
            'subject_classification_status',
            sa.String(length=30),
            server_default='pending_review',
            nullable=False,
        ),
    )
    op.add_column(
        'documents',
        sa.Column('subject_confidence', sa.Float(), nullable=True),
    )
    op.add_column(
        'documents',
        sa.Column('subject_evidence', sa.JSON(), nullable=True),
    )
def downgrade() -> None:
    """Remove document subject classification metadata."""
    op.drop_column('documents', 'subject_evidence')
    op.drop_column('documents', 'subject_confidence')
    op.drop_column('documents', 'subject_classification_status')
