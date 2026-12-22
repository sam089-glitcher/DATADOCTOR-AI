"""Numeric batch summaries only. No individual predictions or ground truth are retained."""
import hashlib
import json
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, ConfigDict, model_validator
from sqlalchemy.orm import Session
from scipy.stats import wasserstein_distance
import numpy as np
from app.core.database import get_db
from app.core.security import get_current_user, get_owned_dataset
from app.models.entities import ModelExperiment, DatasetVersion
from app.models.predictions import PredictionBatch
from app.services.plans import require

router = APIRouter(prefix="/models", tags=["prediction-monitoring"])
Value = Annotated[float, Field(allow_inf_nan=False, ge=-1e15, le=1e15)]
Vector = Annotated[list[Value], Field(min_length=30, max_length=1000)]


class Batch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    batch: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")
    predictions: Vector
    labels: Vector | None = None
    features: dict[str, Vector] = Field(default_factory=dict, max_length=12)

    @model_validator(mode="after")
    def aligned(self):
        for values in [*self.features.values(), self.labels or self.predictions]:
            if len(values) != len(self.predictions):
                raise ValueError("Batch vectors must be aligned.")
        return self


def experiment(db, user, key, lock=False):
    query = db.query(ModelExperiment).filter_by(id=key)
    model = (query.with_for_update() if lock else query).first()
    if not model:
        raise HTTPException(404, "Model unavailable.")
    get_owned_dataset(model.dataset_id, user, db)
    return model


def summarize(body, binary):
    p = np.array(body.predictions)
    q = np.linspace(0, 1, 21)
    stats = {"prediction":np.quantile(p,q).tolist(),
             "features":{k:np.quantile(v,q).tolist() for k,v in body.features.items()},
             "observations":len(p), "performance":None}
    if binary and (p.min() < 0 or p.max() > 1):
        raise HTTPException(422, "Supply probabilities for the positive class.")
    if body.labels is not None:
        y = np.array(body.labels)
        if binary:
            if not np.isin(y,[0,1]).all():
                raise HTTPException(422, "Supply binary ground truth.")
            bins = np.minimum((p*5).astype(int),4)
            stats["performance"] = {"accuracy":float(np.mean((p >= .5) == y)),
                "brier":float(np.mean((p-y)**2)),
                "calibration":[{"count":int(sum(bins==i)), "mean_probability":float(p[bins==i].mean()),
                    "positive_rate":float(y[bins==i].mean())} for i in np.unique(bins)]}
        else:
            stats["performance"] = {"mae":float(np.mean(abs(p-y))),"rmse":float(np.sqrt(np.mean((p-y)**2)))}
    return stats


@router.post("/{key}/predictions")
def ingest(key: str, body: Batch, user=Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role not in {"owner","administrator","data_engineer"}:
        raise HTTPException(403,"Engineer access required.")
    sub = require(db, user.organization_id)
    from app.services.plans import plan
    if not plan(sub.plan)["training_jobs"]:
        raise HTTPException(402, "Model monitoring requires training access.")
    model = experiment(db,user,key,True)
    digest = hashlib.sha256(json.dumps(body.model_dump(),sort_keys=True).encode()).hexdigest()
    old = db.get(PredictionBatch,(key,body.batch))
    if old:
        if old.digest != digest:
            raise HTTPException(409,"Batch name already used for different observations.")
        return {"accepted":old.metrics["observations"],"duplicate":True}
    version = db.get(DatasetVersion,model.version_id)
    if not version or version.dataset_id != model.dataset_id:
        raise HTTPException(409,"Missing dataset dependency.")
    names = {c["name"] for c in version.schema_json} - {model.target_column}
    if not set(body.features) <= names:
        raise HTTPException(422,"Use input columns from this experiment's version.")
    if db.query(PredictionBatch).filter_by(experiment_id=key).count() >= 500:
        raise HTTPException(429,"Experiment history limit reached.")
    if model.task_type == "classification" and len(model.split_info_json.get("class_labels", [])) > 2:
        raise HTTPException(422, "Only binary classification and regression batches are supported.")
    metrics = summarize(body,model.task_type == "classification")
    db.add(PredictionBatch(experiment_id=key,batch=body.batch,digest=digest,metrics=metrics))
    db.commit()
    return {"accepted":len(body.predictions),"duplicate":False}


@router.get("/{key}/predictions")
def history(key: str, user=Depends(get_current_user), db: Session = Depends(get_db)):
    model = experiment(db,user,key)
    query = db.query(PredictionBatch).filter_by(experiment_id=key)
    first = query.order_by(PredictionBatch.created,PredictionBatch.batch).first()
    items = []
    for row in query.order_by(PredictionBatch.created.desc(),PredictionBatch.batch.desc()).limit(50):
        ref, stats = first.metrics, row.metrics
        drift = {col:float(wasserstein_distance(stats["features"][col],ref["features"][col]))
                 for col in stats["features"].keys() & ref["features"].keys()}
        items.append(dict(batch=row.batch,at=row.created,n=stats["observations"],performance=stats["performance"],
                          prediction_distance=float(wasserstein_distance(stats["prediction"],ref["prediction"])),
                          feature_distances=drift))
    return {"baseline":first.batch if first else None,"version":model.version_id,"items":items}
