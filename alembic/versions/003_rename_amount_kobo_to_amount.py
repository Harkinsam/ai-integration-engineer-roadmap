"""rename amount_kobo to amount in payment_transactions, update order amounts to naira

Revision ID: 003
Revises: 002
Create Date: 2026-08-03

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '003'
down_revision = '002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Rename amount_kobo to amount in payment_transactions (MySQL requires existing_type)
    with op.batch_alter_table('payment_transactions') as batch_op:
        batch_op.alter_column('amount_kobo', new_column_name='amount', existing_type=sa.Integer())


def downgrade() -> None:
    # Rename back to amount_kobo
    with op.batch_alter_table('payment_transactions') as batch_op:
        batch_op.alter_column('amount', new_column_name='amount_kobo', existing_type=sa.Integer())