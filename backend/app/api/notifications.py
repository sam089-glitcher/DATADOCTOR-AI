from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.notifications import Notice, Preferences
from app.services.notifications import Options, available, options

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("")
def history(offset: int = Query(0, ge=0), user=Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(Notice).filter_by(user_id=user.id, workspace_id=user.workspace_id)
    rows = query.order_by(Notice.created.desc(), Notice.id).offset(offset).limit(51).all()
    return {"items": [{k: getattr(item, k) for k in ("id", "channel", "severity", "created", "message",
                       "attempts", "status", "due", "diagnostic", "seen")} for item in rows[:50]],
            "more": len(rows) > 50, "unread": query.filter_by(seen=False, channel="inbox").count(),
            "preferences": options(db, user.id, user.workspace_id),
            "available": available(db, user.id, user.workspace_id, user.role)}


@router.put("/preferences")
def save(body: Options, user=Depends(get_current_user), db: Session = Depends(get_db)):
    for key, enabled in available(db, user.id, user.workspace_id, user.role).items():
        if getattr(body, key) and not enabled:
            raise HTTPException(422, "Configure this channel and verify access before enabling it.")
    db.merge(Preferences(user_id=user.id, workspace_id=user.workspace_id, choices=body.model_dump()))
    db.commit()
    return body


@router.post("/read")
def read(user=Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(Notice).filter_by(user_id=user.id, workspace_id=user.workspace_id, channel="inbox", seen=False).update({"seen": True})
    db.commit()
    return {"ok": True}
