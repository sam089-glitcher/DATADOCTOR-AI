"""Add operations."""
from alembic import op
from app.models.operations import OperatorEvent

revision = "0010_operations"
down_revision = "0009_commerce"


def upgrade():
    for model in (OperatorEvent,):
        model.__table__.create(op.get_bind(), checkfirst=True)


def downgrade():
    raise RuntimeError("Restore a verified backup instead of removing stored records.")
