"""Add contracts."""
from alembic import op
from app.models.contracts import RuleVersion

revision = "0007_contracts"
down_revision = "0006_notifications"


def upgrade():
    for model in (RuleVersion,):
        model.__table__.create(op.get_bind(), checkfirst=True)


def downgrade():
    raise RuntimeError("Restore a verified backup instead of removing stored records.")
