import sqlalchemy as sa
from app.core.database import Base


class AccountControl(Base):
    __tablename__ = "account_controls"
    user_id = sa.Column(sa.ForeignKey("users.id"), primary_key=True)
    verified_at = sa.Column(sa.DateTime(timezone=True))
    deletion_requested_at = sa.Column(sa.DateTime(timezone=True), index=True)


class EmailCode(Base):
    __tablename__ = "email_codes"
    user_id = sa.Column(sa.ForeignKey("users.id"), primary_key=True)
    purpose = sa.Column(sa.String(12), primary_key=True)
    digest = sa.Column(sa.String(64), nullable=False, unique=True)
    expires_at = sa.Column(sa.DateTime(timezone=True), nullable=False)
