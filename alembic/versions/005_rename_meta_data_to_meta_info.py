"""rename meta_data to meta_info in payment_transactions

Revision ID: 005
Revises: 004
Create Date: 2026-08-03

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '005'
down_revision = '004'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Rename meta_data to meta_info in payment_transactions
    with op.batch_alter_table('payment_transactions') as batch_op:
        batch_op.alter_column('meta_data', new_column_name='meta_info', existing_type=sa.Text())


def downgrade() -> None:
    # Rename back to meta_data
    with op.batch_alter_table('payment_transactions') as batch_op:
        batch_op.alter_column('meta_info', new_column_name='meta_data', existing_type=sa.Text())