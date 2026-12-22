import sqlalchemy as sa
from app.core.database import Base
from app.models.entities import utcnow
from app.models import monitoring


class RuleVersion(Base):
    __tablename__ = "rule_versions"
    monitor_id = sa.Column(sa.ForeignKey("monitors.id", ondelete="CASCADE"), primary_key=True)
    revision = sa.Column(sa.Integer, primary_key=True)
    at = sa.Column(sa.DateTime(timezone=True), default=utcnow, nullable=False)
    actor_id = sa.Column(sa.ForeignKey("users.id"))
    rules = sa.Column(sa.JSON, nullable=False)
