import hashlib
from io import BytesIO
import json
from pathlib import Path
from typing import Any
import zipfile
from charset_normalizer import from_bytes
from fastapi import HTTPException, UploadFile
import numpy as np
import pandas as pd
from app.core.config import settings
from app.core.storage import StorageBackend

ALLOWED_MIME_PREFIXES = (
    "text/csv",
    "text/plain",
    "application/csv",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/json",
    "text/json",
    "application/octet-stream",
)

BLOCKED_MIMES = {
    "application/x-msdownload",
    "application/x-executable",
    "application/javascript",
    "text/javascript",
    "text/x-python",
    "application/x-sh",
    "application/vnd.ms-excel.sheet.macroenabled.12",
}


def compute_file_hash(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _detect_csv_encoding(content: bytes) -> str:
    sample = content[:262144]
    if sample.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"
    try:
        sample.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError:
        pass
    match = from_bytes(sample).best()
    if match and match.encoding:
        return match.encoding
    return "latin-1"


def _validate_bytes_security(ext: str, content: bytes, content_type: str | None) -> None:
    if content_type:
        ct = content_type.split(";")[0].strip().lower()
        if ct in BLOCKED_MIMES or (ct and not any(ct.startswith(prefix) for prefix in ALLOWED_MIME_PREFIXES)):
            raise HTTPException(415, f"Unsupported or unsafe MIME type: {ct}")

    if ext in {".csv", ".json"}:
        if content.startswith((b"MZ", b"\x7fELF", b"#!")):
            raise HTTPException(400, "Executable or script content is not allowed.")
        if b"\x00" in content[:8192]:
            raise HTTPException(400, "Binary null bytes detected in text dataset.")

    if ext == ".xlsx":
        if not content.startswith(b"PK\x03\x04"):
            raise HTTPException(400, "Invalid XLSX archive signature.")
        try:
            with zipfile.ZipFile(BytesIO(content), "r") as zf:
                names = [n.lower() for n in zf.namelist()]
                if any("vbaproject.bin" in n or n.endswith(".bin") and "vba" in n for n in names):
                    raise HTTPException(400, "Macro-enabled workbooks are rejected for security.")
                total_uncompressed = sum(info.file_size for info in zf.infolist())
                if total_uncompressed > settings.max_upload_mb * 1024 * 1024 * 8:
                    raise HTTPException(400, "Expanded XLSX archive exceeds safe memory bounds.")
        except HTTPException:
            raise
        except zipfile.BadZipFile as exc:
            raise HTTPException(400, "Malformed XLSX file.") from exc


def parse_tabular_bytes(content: bytes, filename: str, content_type: str | None = None) -> tuple[pd.DataFrame, str, str]:
    ext = Path(filename or "").suffix.lower()
    if ext not in settings.allowed_extensions:
        raise HTTPException(415, f"Unsupported file type. Allowed: {', '.join(settings.allowed_extensions)}")
    if not content:
        raise HTTPException(400, "The uploaded file is empty.")
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"File exceeds {settings.max_upload_mb} MB limit.")

    _validate_bytes_security(ext, content, content_type)
    encoding = "binary"

    try:
        if ext == ".csv":
            encoding = _detect_csv_encoding(content)
            buf = BytesIO(content)
            if len(content) > 5 * 1024 * 1024:
                chunks = list(
                    pd.read_csv(
                        buf,
                        encoding=encoding,
                        chunksize=settings.csv_chunk_size,
                        low_memory=False,
                    )
                )
                df = pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame()
            else:
                df = pd.read_csv(buf, encoding=encoding, low_memory=False)
        elif ext == ".xlsx":
            df = pd.read_excel(BytesIO(content), engine="openpyxl")
        else:
            encoding = _detect_csv_encoding(content)
            parsed = json.loads(content.decode(encoding))
            if isinstance(parsed, dict):
                if "data" in parsed and isinstance(parsed["data"], list):
                    parsed = parsed["data"]
                elif "records" in parsed and isinstance(parsed["records"], list):
                    parsed = parsed["records"]
                elif all(isinstance(v, list) for v in parsed.values()):
                    pass
                else:
                    raise ValueError("JSON object must contain a 'data' or 'records' array, or equal-length column arrays.")
            if not isinstance(parsed, (list, dict)):
                raise ValueError("JSON root must be an array of records or a structured data object.")
            df = pd.DataFrame(parsed)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(400, f"Could not parse dataset safely: {type(exc).__name__}: {str(exc)[:200]}") from exc

    if df.empty or len(df.columns) == 0:
        raise HTTPException(400, "Dataset has no rows or columns.")
    if len(df.columns) > settings.max_columns:
        raise HTTPException(400, f"Dataset exceeds the {settings.max_columns}-column limit.")

    # Normalize column names cleanly while preserving uniqueness
    raw_cols = [str(c).strip() if str(c).strip() else f"column_{i}" for i, c in enumerate(df.columns)]
    seen: dict[str, int] = {}
    unique_cols: list[str] = []
    for col in raw_cols:
        if col in seen:
            seen[col] += 1
            unique_cols.append(f"{col}_{seen[col]}")
        else:
            seen[col] = 0
            unique_cols.append(col)
    df.columns = unique_cols

    return df, ext.lstrip("."), encoding


async def read_and_validate_upload(file: UploadFile) -> tuple[bytes, pd.DataFrame, str, str, str, str]:
    filename = file.filename or "dataset.csv"
    content = await file.read()
    df, fmt, encoding = parse_tabular_bytes(content, filename, file.content_type)
    file_hash = compute_file_hash(content)
    return content, df, filename, fmt, encoding, file_hash


def _safe_json_scalar(val: Any) -> Any:
    if val is None:
        return None
    if isinstance(val, (float, np.floating)):
        if np.isnan(val) or np.isinf(val):
            return None
        return round(float(val), 6)
    if isinstance(val, (int, np.integer)):
        return int(val)
    if isinstance(val, (bool, np.bool_)):
        return bool(val)
    if pd.isna(val):
        return None
    if isinstance(val, pd.Timestamp):
        return val.isoformat()
    return str(val)


def infer_column_type(series: pd.Series) -> str:
    non_null = series.dropna()
    if non_null.empty:
        return "empty"
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"
    if pd.api.types.is_numeric_dtype(series):
        nunique = non_null.nunique()
        if nunique == 2 and set(non_null.unique()).issubset({0, 1, 0.0, 1.0}):
            return "boolean"
        if pd.api.types.is_integer_dtype(series) and nunique <= min(20, max(5, int(len(non_null) * 0.1))):
            return "numeric_discrete"
        return "numeric_continuous"

    # Attempt datetime detection on sample of string columns
    as_str = non_null.astype(str).str.strip()
    if len(as_str) > 0:
        sample = as_str.head(50)
        try:
            parsed_dt = pd.to_datetime(sample, errors="coerce", format="mixed")
            if parsed_dt.notna().mean() >= 0.85 and sample.str.contains(r"[-/:T]", regex=True).mean() >= 0.7:
                return "datetime"
        except Exception:
            pass

    nunique = non_null.nunique()
    avg_len = float(as_str.str.len().mean()) if len(as_str) else 0.0
    if nunique == len(non_null) and len(non_null) >= 20 and avg_len <= 40:
        return "identifier_like"
    if avg_len > 60 and nunique > max(10, len(non_null) * 0.5):
        return "text"
    return "categorical"


def infer_schema(df: pd.DataFrame) -> list[dict[str, Any]]:
    schema = []
    for col in df.columns:
        s = df[col]
        non_null = s.dropna()
        samples = [_safe_json_scalar(v) for v in non_null.head(5).tolist()]
        schema.append(
            {
                "name": str(col),
                "inferred_type": infer_column_type(s),
                "pandas_dtype": str(s.dtype),
                "nullable": bool(s.isna().any()),
                "non_null_count": int(non_null.shape[0]),
                "null_count": int(s.isna().sum()),
                "unique_count": int(non_null.nunique()),
                "sample_values": samples,
            }
        )
    return schema


def preview_dataframe(
    df: pd.DataFrame,
    page: int = 1,
    page_size: int = 25,
    search: str | None = None,
    sort_by: str | None = None,
    sort_dir: str = "asc",
) -> dict[str, Any]:
    filtered = df
    if search and search.strip():
        q = search.strip().lower()
        mask = filtered.astype(str).apply(lambda col: col.str.lower().str.contains(q, regex=False, na=False)).any(axis=1)
        filtered = filtered[mask]

    if sort_by and sort_by in filtered.columns:
        ascending = sort_dir.lower() != "desc"
        try:
            filtered = filtered.sort_values(by=sort_by, ascending=ascending, kind="mergesort", na_position="last")
        except TypeError:
            filtered = filtered.assign(_sort_key=filtered[sort_by].astype(str)).sort_values(
                by="_sort_key", ascending=ascending, kind="mergesort"
            ).drop(columns=["_sort_key"])

    total_rows = int(len(filtered))
    page_size = max(1, min(200, page_size))
    total_pages = max(1, (total_rows + page_size - 1) // page_size)
    page = max(1, min(page, total_pages))
    start = (page - 1) * page_size
    end = start + page_size
    page_df = filtered.iloc[start:end]

    rows = []
    for _, row in page_df.iterrows():
        rows.append({str(col): _safe_json_scalar(row[col]) for col in page_df.columns})

    return {
        "page": page,
        "page_size": page_size,
        "total_rows": total_rows,
        "total_pages": total_pages,
        "columns": infer_schema(df),
        "rows": rows,
    }


def save_version_dataframe(df: pd.DataFrame, storage_key: str, storage: StorageBackend) -> str:
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    storage.put_bytes(storage_key, csv_bytes, content_type="text/csv")
    meta = {
        "dtypes": {str(c): str(df[c].dtype) for c in df.columns},
        "columns": [str(c) for c in df.columns],
    }
    storage.put_bytes(f"{storage_key}.meta.json", json.dumps(meta).encode("utf-8"), content_type="application/json")
    return storage_key


def load_dataframe_from_storage(
    storage_key: str,
    file_format: str,
    storage: StorageBackend,
    encoding: str | None = None,
) -> pd.DataFrame:
    raw = storage.get_bytes(storage_key)
    meta_key = f"{storage_key}.meta.json"
    if storage.exists(meta_key):
        meta = json.loads(storage.get_bytes(meta_key).decode("utf-8"))
        dtypes = meta.get("dtypes", {})
        parse_dates = [col for col, dt in dtypes.items() if "datetime" in dt]
        non_date_dtypes = {col: dt for col, dt in dtypes.items() if "datetime" not in dt and dt != "object"}
        df = pd.read_csv(BytesIO(raw), encoding="utf-8", low_memory=False)
        for col in parse_dates:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors="coerce")
        for col, dt in non_date_dtypes.items():
            if col in df.columns:
                try:
                    df[col] = df[col].astype(dt)
                except Exception:
                    pass
        return df

    if file_format == "csv":
        enc = encoding or _detect_csv_encoding(raw)
        if len(raw) > 5 * 1024 * 1024:
            chunks = list(pd.read_csv(BytesIO(raw), encoding=enc, chunksize=settings.csv_chunk_size, low_memory=False))
            return pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame()
        return pd.read_csv(BytesIO(raw), encoding=enc, low_memory=False)
    if file_format == "xlsx":
        return pd.read_excel(BytesIO(raw), engine="openpyxl")
    if file_format == "json":
        enc = encoding or _detect_csv_encoding(raw)
        parsed = json.loads(raw.decode(enc))
        if isinstance(parsed, dict):
            parsed = parsed.get("data", parsed.get("records", parsed))
        return pd.DataFrame(parsed)
    raise ValueError(f"Unsupported stored format: {file_format}")
