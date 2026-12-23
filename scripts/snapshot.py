"""Quiesced Compose backup and isolated restore. Never replace database or bucket."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time
from uuid import uuid4

FILES = ("database.dump", "objects.zip")


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def verify(root):
    manifest = json.loads((root / "manifest.json").read_text())
    for name in FILES:
        if not (root / name).is_file() or digest(root / name) != manifest["sha256"][name]:
            raise ValueError("Backup file missing or damaged. Restore aborted.")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["backup", "check", "restore-copy"])
    parser.add_argument("directory", type=Path)
    parser.add_argument("--project")
    parser.add_argument("--env-file")
    parser.add_argument("-f", action="append", default=[])
    args = parser.parse_args()
    root = args.directory.resolve()
    start = time.monotonic()
    if args.action != "backup":
        saved = verify(root)
        print("Matched both archive checksums for", saved["revision"])
        if args.action == "check":
            return
    if not args.project or not re.fullmatch(r"dd[a-z0-9-]+", args.project) or not args.env_file:
        parser.error("Use an explicit dd project and configuration file.")
    dc = ["docker", "compose", "-p", args.project, "--env-file", args.env_file]
    for name in (args.f or ["docker-compose.yml", "compose.seaweed.yml"]):
        dc.extend(["-f", name])

    def call(*cmd, **kwargs):
        return subprocess.run([*dc, *cmd], check=True, **kwargs)

    def sql(command, **kwargs):
        return call("exec", "-T", "postgres", "sh", "-ec", command, **kwargs)

    def objects(action, target=""):
        script = """
import os, runpy, sys
target = sys.argv.pop()
if target:
    os.environ["DATABASE_URL"] = os.environ["DATABASE_URL"].rsplit("/",1)[0]+"/"+target
    os.environ["S3_BUCKET_NAME"] = target.replace("_","-")
    from app.core.storage import get_storage
    store = get_storage()
    if sys.argv[1]=="restore" and store.client.list_objects_v2(Bucket=store.bucket,MaxKeys=1)["KeyCount"]:
        raise RuntimeError("Destination not empty")
runpy.run_module("app.object_archive", run_name="__main__")
"""
        call("run", "--rm", "-T", "--no-deps", "-v", str(root)+":/snapshot"+("" if action=="backup" else ":ro"),
             "api", "python", "-c", script, action, "/snapshot/objects.zip", target)

    if args.action == "backup":
        active = call("ps","--services","--status","running",stdout=subprocess.PIPE,text=True).stdout.split()
        if set(active).intersection({"api","worker","monitor","notifications"}):
            raise RuntimeError("Stop writers after draining jobs. Keep storage and SQL running.")
        root.mkdir(mode=0o700, parents=True, exist_ok=False)
        rev = sql('psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "SELECT version_num FROM alembic_version"',
                  stdout=subprocess.PIPE,text=True).stdout.strip()
        with (root / FILES[0]).open("xb") as stream:
            sql('pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB"',stdout=stream)
        objects("backup")
        with (root / "manifest.json").open("x") as stream:
            json.dump({"revision":rev,"created_unix":int(time.time()),"sha256":{n:digest(root/n) for n in FILES}},stream)
        verify(root)
    else:
        # Use fresh names only. No flags that could replace, drop or truncate a destination.
        target = "ddcopy_" + uuid4().hex[:16]
        print("Recovery database",target,"and bucket",target.replace("_","-"),flush=True)
        sql('createdb -U "$POSTGRES_USER" '+target)
        with (root / FILES[0]).open("rb") as stream:
            sql('pg_restore --single-transaction --no-owner --no-acl -U "$POSTGRES_USER" -d '+target,stdin=stream)
        actual = sql('psql -U "$POSTGRES_USER" -d '+target+' -tAc "SELECT version_num FROM alembic_version"',
                     stdout=subprocess.PIPE,text=True).stdout.strip()
        if actual != saved["revision"]:
            raise ValueError("Schema revision mismatch")
        objects("restore",target)
        objects("verify",target)
    print(args.action, "completed in", round(time.monotonic()-start,2), "seconds")


if __name__ == "__main__":
    main()
