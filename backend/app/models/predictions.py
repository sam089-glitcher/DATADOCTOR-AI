import sqlalchemy as sa
from app.core.database import Base
from app.models.entities import utcnow


class PredictionBatch(Base):
    __tablename__ = "prediction_batches"
    experiment_id = sa.Column(sa.ForeignKey("model_experiments.id", ondelete="CASCADE"), primary_key=True)
    batch = sa.Column(sa.String(64), primary_key=True)
    created = sa.Column(sa.DateTime(timezone=True), default=utcnow, nullable=False)
    metrics = sa.Column(sa.JSON, nullable=False)
    digest = sa.Column(sa.String(64), nullable=False)
