import sqlalchemy as sa
from app.core.database import Base
from app.models.entities import new_id, utcnow
from app.models import tenancy


class Preferences(Base):
    __tablename__ = "notification_preferences"
    user_id = sa.Column(sa.ForeignKey("users.id"), primary_key=True)
    workspace_id = sa.Column(sa.ForeignKey("workspaces.id"), primary_key=True)
    choices = sa.Column(sa.JSON, nullable=False)


class Notice(Base):
    __tablename__ = "notifications"
    id = sa.Column(sa.String(36), primary_key=True, default=new_id)
    user_id = sa.Column(sa.ForeignKey("users.id"), nullable=False)
    workspace_id = sa.Column(sa.ForeignKey("workspaces.id"), nullable=False)
    channel = sa.Column(sa.String(12), nullable=False)
    event = sa.Column(sa.String(180), nullable=False)
    severity = sa.Column(sa.String(12), nullable=False)
    message = sa.Column(sa.String(512), nullable=False)
    created = sa.Column(sa.DateTime(timezone=True), nullable=False, default=utcnow)
    due = sa.Column(sa.DateTime(timezone=True))
    seen = sa.Column(sa.Boolean, default=False, nullable=False)
    status = sa.Column(sa.String(16), nullable=False)
    attempts = sa.Column(sa.Integer, nullable=False, default=0)
    diagnostic = sa.Column(sa.String(100))
    __table_args__ = (
        sa.UniqueConstraint("user_id", "workspace_id", "channel", "event"),
        sa.Index("ix_notify_due", "due"),
        sa.Index("ix_notify_history", "workspace_id", "user_id", "created"),
    )
