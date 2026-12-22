"""Tables introduced by 0003. Keep these definitions stable for migration replay."""
import sqlalchemy as sa
from app.core.database import Base
from app.models.entities import new_id, utcnow
from app.models import tenancy  # register workspace foreign keys


class Source(Base):
    __tablename__ = "sources"
    id = sa.Column(sa.String(36), primary_key=True, default=new_id)
    workspace_id = sa.Column(sa.ForeignKey("workspaces.id"), nullable=False, index=True)
    name = sa.Column(sa.String(100), nullable=False)
    endpoint = sa.Column(sa.String(80), nullable=False)
    credential = sa.Column(sa.Text, nullable=False)
    checked_at = sa.Column(sa.DateTime(timezone=True), nullable=False, default=utcnow)
    healthy = sa.Column(sa.Boolean, nullable=False, default=True)
    __table_args__ = (sa.UniqueConstraint("workspace_id", "name"),)


class Monitor(Base):
    __tablename__ = "monitors"
    id = sa.Column(sa.String(36), primary_key=True, default=new_id)
    workspace_id = sa.Column(sa.ForeignKey("workspaces.id"), nullable=False, index=True)
    source_id = sa.Column(sa.ForeignKey("sources.id"), nullable=False, index=True)
    relation = sa.Column(sa.String(128), nullable=False)
    interval = sa.Column(sa.Integer, nullable=False)
    row_limit = sa.Column(sa.Integer, nullable=False)
    mode = sa.Column(sa.String(16), nullable=False)
    threshold = sa.Column(sa.Float, nullable=False)
    rules = sa.Column(sa.JSON, nullable=False, default=list)
    paused = sa.Column(sa.Boolean, default=False, nullable=False)
    due = sa.Column(sa.DateTime(timezone=True))
    claim = sa.Column(sa.String(36))
    lease_until = sa.Column(sa.DateTime(timezone=True))
    attempts = sa.Column(sa.Integer, default=0, nullable=False)
    __table_args__ = (sa.Index("ix_monitor_due", "paused", "due"), sa.UniqueConstraint("source_id", "relation"))


class Scan(Base):
    __tablename__ = "scans"
    id = sa.Column(sa.String(36), primary_key=True, default=new_id)
    monitor_id = sa.Column(sa.ForeignKey("monitors.id", ondelete="CASCADE"), nullable=False)
    created_at = sa.Column(sa.DateTime(timezone=True), nullable=False, default=utcnow)
    status = sa.Column(sa.String(20), nullable=False)
    reference_id = sa.Column(sa.String(36))
    summary = sa.Column(sa.JSON, nullable=False, default=dict)
    changes = sa.Column(sa.JSON, nullable=False, default=list)
    rules = sa.Column(sa.JSON, nullable=False, default=list)
    __table_args__ = (sa.Index("ix_scan_history", "monitor_id", "created_at"),)


class Incident(Base):
    __tablename__ = "incidents"
    id = sa.Column(sa.String(36), primary_key=True, default=new_id)
    monitor_id = sa.Column(sa.ForeignKey("monitors.id", ondelete="CASCADE"), nullable=False, index=True)
    first_seen = sa.Column(sa.DateTime(timezone=True), nullable=False, default=utcnow)
    last_seen = sa.Column(sa.DateTime(timezone=True), nullable=False, default=utcnow)
    acknowledged_by = sa.Column(sa.ForeignKey("users.id"))
    resolved_at = sa.Column(sa.DateTime(timezone=True))
    evidence = sa.Column(sa.JSON, nullable=False)
    occurrences = sa.Column(sa.Integer, default=1, nullable=False)
