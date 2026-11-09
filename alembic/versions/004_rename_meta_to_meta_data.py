"""rename meta to meta_data in payment_transactions

Revision ID: 004
Revises: 003
Create Date: 2026-08-03

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '004'
down_revision = '003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Rename meta to meta_data in payment_transactions (MySQL requires existing_type)
    with op.batch_alter_table('payment_transactions') as batch_op:
        batch_op.alter_column('meta', new_column_name='meta_data', existing_type=sa.Text())


def downgrade() -> None:
    # Rename back to meta
    with op.batch_alter_table('payment_transactions') as batch_op:
        batch_op.alter_column('meta_data', new_column_name='meta', existing_type=sa.Text())