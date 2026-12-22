"""Durable workspace notification outbox."""
from alembic import op
from app.models.notifications import Notice, Preferences

revision = "0006_notifications"
down_revision = "0005_account_controls"


def upgrade():
    for model in (Preferences, Notice):
        model.__table__.create(op.get_bind(), checkfirst=True)


def downgrade():
    raise RuntimeError("Restore a verified backup to retain notification history.")
