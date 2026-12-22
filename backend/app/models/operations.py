import sqlalchemy as sa
from app.core.database import Base
from app.models.entities import new_id, utcnow


class OperatorEvent(Base):
    __tablename__ = "operator_events"
    id = sa.Column(sa.String(36), primary_key=True, default=new_id)
    actor_id = sa.Column(sa.ForeignKey("users.id"), nullable=False)
    action = sa.Column(sa.String(48), nullable=False)
    reference = sa.Column(sa.String(36))
    created = sa.Column(sa.DateTime(timezone=True), default=utcnow, nullable=False)
