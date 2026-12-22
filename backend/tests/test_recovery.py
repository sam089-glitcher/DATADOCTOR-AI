from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from types import SimpleNamespace
from app.core import tasks
from app.core.config import settings
from app.core.database import SessionLocal
from app.models.entities import AnalysisJob, AnalysisResult, utcnow
from app.models.monitoring import Source, Monitor, Scan
from app.monitor_worker import claim, finish
from tests.conftest import register_and_login
from tests.test_observations import measurement


def test_interrupted_and_competing_workers(client,monkeypatch):
    h=register_and_login(client,"restart@example.com")
    uid=client.get("/api/v1/workspaces",headers=h).json()["active"]
    ds=client.post("/api/v1/datasets/upload",headers=h,files={"file":("x.csv",b"x,y\n1,2\n2,4\n")}).json()
    old=utcnow()-timedelta(hours=1)
    with SessionLocal() as db:
        job=AnalysisJob(user_id=uid,dataset_id=ds["id"],version_id=ds["active_version_id"],job_type="quality",
                        status="running",started_at=old,created_at=old)
        db.add(job)
        db.commit()
        ident=job.id
    queue=[]
    monkeypatch.setattr(settings,"use_celery",True)
    monkeypatch.setattr(tasks.run_celery_job,"delay",lambda key:queue.append(key) or SimpleNamespace(id="replacement"))
    tasks.recover_jobs()
    tasks.recover_jobs()
    assert queue==[ident]
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(tasks.execute_job_by_id,[ident,ident]))
    with SessionLocal() as db:
        assert db.get(AnalysisJob,ident).status=="completed"
        assert db.query(AnalysisResult).filter_by(dataset_id=ds["id"],analysis_type="quality").count()==1
        s=Source(workspace_id=uid,name="Restart",endpoint="fixture",credential="unused")
        db.add(s)
        db.flush()
        m=Monitor(workspace_id=uid,source_id=s.id,relation="x",interval=15,row_limit=50,mode="fixed",threshold=.2,
                  due=old,lease_until=old,claim="lost")
        db.add(m)
        db.commit()
        key=m.id
    with SessionLocal() as db:
        ticket=claim(db,key)
        assert ticket
        finish(db,key,"lost",measurement(-2))
        finish(db,*ticket,measurement())
        assert db.query(Scan).filter_by(monitor_id=key).one().changes==[]
