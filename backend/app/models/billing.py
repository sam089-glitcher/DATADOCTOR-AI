import sqlalchemy as sa
from app.core.database import Base
from app.models.entities import new_id, utcnow
from app.models import tenancy


class Subscription(Base):
    __tablename__ = "subscriptions"
    organization_id = sa.Column(sa.ForeignKey("organizations.id"), primary_key=True)
    plan = sa.Column(sa.String(20), default="trial", nullable=False)
    period = sa.Column(sa.String(10), default="trial", nullable=False)
    starts = sa.Column(sa.DateTime(timezone=True), nullable=False)
    ends = sa.Column(sa.DateTime(timezone=True), nullable=False)
    cancel = sa.Column(sa.Boolean, default=False, nullable=False)


class BillingEvent(Base):
    __tablename__ = "billing_events"
    id = sa.Column(sa.String(36), primary_key=True, default=new_id)
    organization_id = sa.Column(sa.ForeignKey("organizations.id"), nullable=False, index=True)
    at = sa.Column(sa.DateTime(timezone=True), default=utcnow, nullable=False)
    plan = sa.Column(sa.String(20), nullable=False)
    period = sa.Column(sa.String(10), nullable=False)
    action = sa.Column(sa.String(64), nullable=False)
