"""Append-only table definitions for revision 0002. Alter through later migrations."""
import sqlalchemy as sa
from app.core.database import Base
from app.models.entities import new_id, utcnow


class Organization(Base):
    __tablename__ = "organizations"
    id = sa.Column(sa.String(36), primary_key=True, default=new_id)
    name = sa.Column(sa.String(100), nullable=False)
    owner_id = sa.Column(sa.ForeignKey("users.id"), nullable=False, index=True)
    created_at = sa.Column(sa.DateTime(timezone=True), default=utcnow, nullable=False)


class Workspace(Base):
    __tablename__ = "workspaces"
    id = sa.Column(sa.String(36), primary_key=True, default=new_id)
    organization_id = sa.Column(sa.ForeignKey("organizations.id"), nullable=False, index=True)
    name = sa.Column(sa.String(100), nullable=False)
    __table_args__ = (sa.UniqueConstraint("organization_id", "name"),)


class Membership(Base):
    __tablename__ = "memberships"
    user_id = sa.Column(sa.ForeignKey("users.id"), primary_key=True)
    workspace_id = sa.Column(sa.ForeignKey("workspaces.id"), primary_key=True, index=True)
    role = sa.Column(sa.String(24), nullable=False)


class DatasetScope(Base):
    __tablename__ = "dataset_scopes"
    dataset_id = sa.Column(sa.ForeignKey("datasets.id", ondelete="CASCADE"), primary_key=True)
    workspace_id = sa.Column(sa.ForeignKey("workspaces.id"), nullable=False, index=True)


class LoginSession(Base):
    __tablename__ = "login_sessions"
    id = sa.Column(sa.String(36), primary_key=True, default=new_id)
    user_id = sa.Column(sa.ForeignKey("users.id"), nullable=False, index=True)
    expires_at = sa.Column(sa.DateTime(timezone=True), nullable=False, index=True)


class Invitation(Base):
    __tablename__ = "invitations"
    digest = sa.Column(sa.String(64), primary_key=True)
    workspace_id = sa.Column(sa.ForeignKey("workspaces.id"), nullable=False, index=True)
    email = sa.Column(sa.String(255), nullable=False)
    role = sa.Column(sa.String(24), nullable=False)
    expires_at = sa.Column(sa.DateTime(timezone=True), nullable=False)
    issuer_id = sa.Column(sa.ForeignKey("users.id"), nullable=False)


class Audit(Base):
    __tablename__ = "workspace_events"
    id = sa.Column(sa.String(36), primary_key=True, default=new_id)
    workspace_id = sa.Column(sa.ForeignKey("workspaces.id"), nullable=False)
    actor_id = sa.Column(sa.ForeignKey("users.id"), nullable=False)
    action = sa.Column(sa.String(80), nullable=False)
    resource = sa.Column(sa.String(100), nullable=False)
    created_at = sa.Column(sa.DateTime(timezone=True), default=utcnow, nullable=False)
    __table_args__ = (sa.Index("ix_events_recent", "workspace_id", "created_at"),)
