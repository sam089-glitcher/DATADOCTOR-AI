"""No customer payloads in the deletion queue."""
import sqlalchemy as sa
from app.core.database import Base
from app.models.entities import new_id, utcnow


class PendingRemoval(Base):
    __tablename__ = "pending_removals"
    id = sa.Column(sa.String(36), primary_key=True, default=new_id)
    batch = sa.Column(sa.String(36), index=True, nullable=False)
    key = sa.Column(sa.String(550), nullable=False, unique=True)
    due = sa.Column(sa.DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    attempts = sa.Column(sa.Integer, nullable=False, default=0)


class ClosureRequest(Base):
    __tablename__ = "organization_closures"
    organization_id = sa.Column(sa.ForeignKey("organizations.id"), primary_key=True)
    requested_by = sa.Column(sa.ForeignKey("users.id"), nullable=False)
    requested_at = sa.Column(sa.DateTime(timezone=True), default=utcnow, nullable=False)
