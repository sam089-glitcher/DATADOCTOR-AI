"""Pair a SQL dump with private files. Stop writers for backup and restore."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from app.core.database import SessionLocal
from app.core.storage import get_storage
from app.models.entities import DatasetVersion, Report


def referenced(db):
    for key,original in db.query(DatasetVersion.storage_key, DatasetVersion.is_original).yield_per(100):
        yield key
        if not original:
            yield key + ".meta.json"
    for key, in db.query(Report.storage_key).yield_per(100):
        yield key


def archive(db, storage, path: Path, action):
    keys = sorted(set(referenced(db)))
    if action == "backup":
        manifest = {}
        with ZipFile(path,"x") as output:
            for i,key in enumerate(keys):
                data=storage.get_bytes(key)
                output.writestr(str(i), data)
                manifest[key]={"sha256":sha256(data).hexdigest(),"index":i}
            output.writestr("manifest.json",json.dumps(manifest))
    else:
        with ZipFile(path,"r") as source:
            manifest=json.loads(source.read("manifest.json"))
            if sorted(manifest) != keys:
                raise ValueError("The selected SQL database does not match this archive.")
            missing=[]
            for key in keys:
                meta=manifest[key]
                content=source.read(str(meta["index"]))
                if sha256(content).hexdigest() != meta["sha256"]:
                    raise ValueError("Archive content check failed.")
                if storage.exists(key):
                    if sha256(storage.get_bytes(key)).hexdigest() != meta["sha256"]:
                        raise ValueError("Conflicting stored object. Use an isolated destination.")
                else:
                    missing.append(key)
            if missing and action != "restore":
                raise ValueError("One or more SQL references are missing in storage.")
            for key in missing:
                data=source.read(str(manifest[key]["index"]))
                if storage.exists(key):
                    raise ValueError("Destination changed during restore.")
                storage.put_bytes(key,data)
                if storage.get_bytes(key) != data:
                    raise ValueError("Restored object failed verification.")
    print(f"{action} verified {len(keys)} referenced objects")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["backup","verify","restore"])
    parser.add_argument("path",type=Path)
    opts=parser.parse_args()
    with SessionLocal() as db:
        archive(db,get_storage(),opts.path,opts.action)
