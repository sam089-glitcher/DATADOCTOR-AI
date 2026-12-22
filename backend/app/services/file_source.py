"""Read a single operator-pinned CSV or Excel drop. Persist measurements only."""
from pathlib import Path
import pandas as pd

from app.core.config import settings
from app.services.loader import parse_tabular_bytes
from app.services.observations import summarize


def read(source, monitor=None):
    cfg = settings.file_sources[source.endpoint]
    path = Path(cfg["path"])
    if (not path.is_absolute() or path.suffix.lower() not in {".csv", ".xlsx"} or
            path.is_symlink() or not path.is_file()):
        raise ValueError("Invalid file endpoint.")
    before = path.stat()
    with path.open("rb") as stream:
        content = stream.read(settings.max_upload_mb * 1024**2 + 1)
    after = path.stat()
    if (before.st_ino, before.st_mtime_ns, before.st_size) != (after.st_ino, after.st_mtime_ns, len(content)):
        raise ValueError("Incomplete file drop.")
    df = parse_tabular_bytes(content, path.name)[0]
    fields = [c for c in df if c not in cfg.get("exclude", [])]
    if not 1 <= len(fields) <= 80:
        raise ValueError("Invalid number of scan fields.")
    schema = {c: {"type": "numeric" if pd.api.types.is_numeric_dtype(df[c]) else "text", "nullable": True}
              for c in fields}
    if monitor is None:
        return {"import": {"estimate":len(df), "columns":schema}}
    if monitor.relation != "import":
        raise ValueError("Unknown file relation.")
    rows = [tuple(None if pd.isna(v) else str(v)[:256] for v in row)
            for row in df[fields].head(monitor.row_limit).itertuples(index=False, name=None)]
    return summarize(schema, fields, rows, len(df), monitor.rules)
