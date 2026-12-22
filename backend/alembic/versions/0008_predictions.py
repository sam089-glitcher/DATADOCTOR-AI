"""Add predictions."""
from alembic import op
from app.models.predictions import PredictionBatch

revision = "0008_predictions"
down_revision = "0007_contracts"


def upgrade():
    for model in (PredictionBatch,):
        model.__table__.create(op.get_bind(), checkfirst=True)


def downgrade():
    raise RuntimeError("Restore a verified backup instead of removing stored records.")
