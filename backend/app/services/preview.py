"""Short-lived, actor-bound confirmation for the exact previewed transformation."""
from datetime import timedelta
import hashlib
import json
import jwt
from fastapi import HTTPException
from app.core.config import settings
from app.models.entities import utcnow


def _claims(user, dataset, version, payload):
    config = payload.model_dump(exclude={"preview_token"})
    config["target_column"] = payload.target_column or dataset.default_target_column
    config["source_task"] = dataset.default_task_type
    return {"aud": "optimization-preview", "actor": user.id, "dataset": dataset.id,
            "source": version.id, "active": dataset.active_version_id,
            "config": hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()}


def issue_preview(user, dataset, version, payload):
    return jwt.encode({**_claims(user, dataset, version, payload),
                       "exp": utcnow() + timedelta(minutes=15)}, settings.secret_key, algorithm=settings.jwt_algorithm)


def verify_preview(user, dataset, version, payload):
    try:
        signed = jwt.decode(payload.preview_token or "", settings.secret_key, algorithms=[settings.jwt_algorithm],
                            audience="optimization-preview", options={"require": ["exp"]})
        signed.pop("exp")
        if signed == _claims(user, dataset, version, payload):
            return
    except jwt.InvalidTokenError:
        pass
    raise HTTPException(409, "Preview these changes again before saving. The version or settings may have changed.")
