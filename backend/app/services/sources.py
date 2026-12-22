from app.core.config import settings
from app.services import postgres_source, mysql_source, file_source, mongo_source


def endpoints(workspace_id):
    out = {}
    for engine, entries in [("PostgreSQL", settings.postgres_sources), ("MySQL", settings.mysql_sources),
                            ("File", settings.file_sources), ("MongoDB", settings.mongo_sources)]:
        for alias, cfg in entries.items():
            if cfg.get("workspace") == workspace_id or (
                    settings.environment == "development" and cfg.get("workspace") == "local-demo"):
                if alias in out:
                    raise ValueError("Source aliases must be unique.")
                out[alias] = engine
    return out


def catalog(source):
    engine = endpoints(source.workspace_id)[source.endpoint]
    if engine == "MongoDB":
        return mongo_source.read(source)
    if engine == "File":
        return file_source.read(source)
    if engine == "MySQL":
        return mysql_source.read(source)
    return postgres_source.catalog(source)


def snapshot(source, monitor):
    engine = endpoints(source.workspace_id)[source.endpoint]
    if engine == "MongoDB":
        return mongo_source.read(source, monitor)
    if engine == "File":
        return file_source.read(source, monitor)
    if engine == "MySQL":
        return mysql_source.read(source, monitor)
    return postgres_source.snapshot(source, monitor)
