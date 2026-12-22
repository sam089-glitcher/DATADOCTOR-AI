"""Read-only sources and durable monitor state."""
from alembic import op
from app.models.monitoring import Source, Monitor, Scan, Incident

revision = "0003_monitoring"
down_revision = "0002_workspaces"


def upgrade():
    for model in (Source, Monitor, Scan, Incident):
        model.__table__.create(op.get_bind(), checkfirst=True)


def downgrade():
    raise RuntimeError("Restore a verified backup to preserve monitoring history.")
