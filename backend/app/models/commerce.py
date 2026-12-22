import sqlalchemy as sa
from app.core.database import Base
from app.models.entities import utcnow, new_id
from app.models import billing


class PlanRequest(Base):
    __tablename__ = "plan_requests"
    id = sa.Column(sa.String(36), primary_key=True, default=new_id)
    organization_id = sa.Column(sa.ForeignKey("organizations.id"), nullable=False, index=True)
    plan = sa.Column(sa.String(20), nullable=False)
    period = sa.Column(sa.String(10), nullable=False)
    created = sa.Column(sa.DateTime(timezone=True), default=utcnow, nullable=False)
    state = sa.Column(sa.String(16), default="pending", nullable=False)


class GrantReceipt(Base):
    __tablename__ = "grant_receipts"
    organization_id = sa.Column(sa.ForeignKey("organizations.id"), primary_key=True)
    event_key = sa.Column(sa.String(100), primary_key=True)
    plan = sa.Column(sa.String(20), nullable=False)
    period = sa.Column(sa.String(10), nullable=False)
    simulated = sa.Column(sa.Boolean, nullable=False)
    recorded = sa.Column(sa.DateTime(timezone=True), default=utcnow, nullable=False)


class Invoice(Base):
    __tablename__ = "invoices"
    id = sa.Column(sa.String(36), primary_key=True, default=new_id)
    organization_id = sa.Column(sa.ForeignKey("organizations.id"), nullable=False, index=True)
    issued = sa.Column(sa.DateTime(timezone=True), default=utcnow, nullable=False)
    amount_minor = sa.Column(sa.BigInteger, nullable=False)
    currency = sa.Column(sa.String(3), nullable=False)
    status = sa.Column(sa.String(16), default="draft", nullable=False)
    reference = sa.Column(sa.String(100), unique=True, nullable=False)
    __table_args__ = (sa.CheckConstraint("amount_minor >= 0"),)
