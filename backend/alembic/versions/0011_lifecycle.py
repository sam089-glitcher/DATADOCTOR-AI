"""Track durable object cleanup and owner requests."""
from alembic import op
from app.models.lifecycle import PendingRemoval, ClosureRequest

revision = "0011_lifecycle"
down_revision = "0010_operations"


def upgrade():
    for model in (PendingRemoval, ClosureRequest):
        model.__table__.create(op.get_bind(), checkfirst=True)


def downgrade():
    raise RuntimeError("Use a verified restore. Pending removals must be preserved.")
