"""Copy a quiescent DataDoctor SQLite file to an empty, migrated PostgreSQL database."""
import argparse
import os
import sqlite3
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timezone
import sqlalchemy as sa
from app.core.database import Base, engine
from app.models import entities, tenancy, monitoring, billing, accounts, notifications, operations, commerce, predictions, contracts
from app.core.storage import get_storage


def copy_database(path: Path):
    if engine.dialect.name != "postgresql":
        raise ValueError("DATABASE_URL must select an empty PostgreSQL target.")
    with TemporaryDirectory(prefix="dd-copy-") as root:
        clone = Path(root) / "snapshot.db"
        src = sqlite3.connect(path.resolve(strict=True).as_uri() + "?mode=ro", uri=True)
        dst = sqlite3.connect(clone)
        try:
            src.backup(dst)
            if dst.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("Source foreign keys failed validation.")
            tables = {t[0] for t in dst.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        finally:
            src.close()
            dst.close()
        env = {**os.environ, "ENVIRONMENT": "development", "DATABASE_URL": "sqlite:///" + clone.as_posix()}
        def migrate(*args):
            subprocess.run([sys.executable, "-m", "alembic", *args], env=env, check=True)
        if "alembic_version" not in tables:
            if not {"users", "datasets", "dataset_versions", "model_metrics", "reports"} <= tables:
                raise ValueError("Source is not a recognizable DataDoctor database.")
            migrate("stamp", "0001_initial_schema")
        migrate("upgrade", "head")
        source = sa.create_engine(env["DATABASE_URL"])
        try:
            with source.connect() as read, engine.begin() as write:
                if read.scalar(sa.text("SELECT version_num FROM alembic_version")) != write.scalar(sa.text("SELECT version_num FROM alembic_version")):
                    raise ValueError("Migrate the PostgreSQL target first.")
                tables = Base.metadata.sorted_tables
                for table in tables:
                    write.execute(sa.text(f'LOCK TABLE "{table.name}" IN EXCLUSIVE MODE'))
                    if write.execute(sa.select(table).limit(1)).first():
                        raise ValueError("Destination is not empty. No records copied.")
                for table in tables:
                    if table.name in {"login_sessions", "email_codes"}:
                        continue
                    count = 0
                    for rows in read.execute(sa.select(table)).mappings().partitions(200):
                        batch = []
                        for row in rows:
                            record = {k: v.replace(tzinfo=timezone.utc) if isinstance(v, datetime) and not v.tzinfo else v
                                      for k, v in row.items()}
                            if record.get("storage_key") and not get_storage().exists(record["storage_key"]):
                                raise ValueError("Missing stored file in configured destination storage.")
                            batch.append(record)
                        write.execute(table.insert(), batch)
                        count += len(batch)
                    if write.scalar(sa.select(sa.func.count()).select_from(table)) != count:
                        raise ValueError("Destination count mismatch.")
                    print(table.name, count)
        finally:
            source.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    try:
        copy_database(parser.parse_args().source)
    except (sa.exc.SQLAlchemyError, sqlite3.Error) as error:
        sys.exit(f"Copy failed ({type(error).__name__}). Check schema, storage and database access.")
