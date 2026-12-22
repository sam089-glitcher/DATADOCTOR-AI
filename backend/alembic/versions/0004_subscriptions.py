"""Initial 14-day organizational trials and administrative history."""
from datetime import timedelta
from alembic import op
import sqlalchemy as sa
from app.models.entities import utcnow
from app.models.tenancy import Organization
from app.models.billing import Subscription, BillingEvent

revision = "0004_subscriptions"
down_revision = "0003_monitoring"


def upgrade():
    bind = op.get_bind()
    for table in (Subscription.__table__, BillingEvent.__table__):
        table.create(bind, checkfirst=True)
    now = utcnow()
    orgs = sa.select(Organization.id).where(~Organization.id.in_(sa.select(Subscription.organization_id)))
    for ident in bind.scalars(orgs):
        bind.execute(Subscription.__table__.insert().values(organization_id=ident, starts=now,
                                                           ends=now + timedelta(days=14)))


def downgrade():
    raise RuntimeError("Preserve subscription history by restoring from backup.")
