"""Optional verification, recovery and account deletion requests."""
from alembic import op
from app.models.accounts import AccountControl, EmailCode

revision = "0005_account_controls"
down_revision = "0004_subscriptions"


def upgrade():
    for table in (AccountControl.__table__, EmailCode.__table__):
        table.create(op.get_bind(), checkfirst=True)


def downgrade():
    raise RuntimeError("Restore a verified backup to preserve account requests.")
