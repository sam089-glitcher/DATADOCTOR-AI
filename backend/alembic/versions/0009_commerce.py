"""Add commerce."""
from alembic import op
from app.models.commerce import PlanRequest, GrantReceipt, Invoice

revision = "0009_commerce"
down_revision = "0008_predictions"


def upgrade():
    for model in (PlanRequest, GrantReceipt, Invoice,):
        model.__table__.create(op.get_bind(), checkfirst=True)


def downgrade():
    raise RuntimeError("Restore a verified backup instead of removing stored records.")
