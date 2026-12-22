"""Add workspaces and map legacy users and files without rewriting existing tables."""
from alembic import op
import sqlalchemy as sa
from app.models.tenancy import Organization, Workspace, Membership, DatasetScope, LoginSession, Invitation, Audit

revision = "0002_workspaces"
down_revision = "0001_initial_schema"


def upgrade():
    conn = op.get_bind()
    for model in (Organization, Workspace, Membership, DatasetScope, LoginSession, Invitation, Audit):
        model.__table__.create(bind=conn, checkfirst=True)
    for statement in [
        "INSERT INTO organizations (id,name,owner_id,created_at) SELECT id,'Personal',id,created_at FROM users u WHERE NOT EXISTS (SELECT 1 FROM organizations o WHERE o.id=u.id)",
        "INSERT INTO workspaces (id,name,organization_id) SELECT id,'Main',id FROM users u WHERE NOT EXISTS (SELECT 1 FROM workspaces w WHERE w.id=u.id)",
        "INSERT INTO memberships (workspace_id,user_id,role) SELECT id,id,'owner' FROM users u WHERE NOT EXISTS (SELECT 1 FROM memberships m WHERE m.workspace_id=u.id AND m.user_id=u.id)",
        "INSERT INTO dataset_scopes (dataset_id,workspace_id) SELECT id,user_id FROM datasets d WHERE NOT EXISTS (SELECT 1 FROM dataset_scopes s WHERE s.dataset_id=d.id)",
    ]:
        conn.execute(sa.text(statement))


def downgrade():
    raise RuntimeError("Restore a verified backup instead of dropping tenant ownership.")
